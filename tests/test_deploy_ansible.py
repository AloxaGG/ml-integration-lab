"""Статическая проверка Ansible-развёртывания (практики 14–15).

Ansible в тестах не запускается: проверяется, что playbook собран из ролей,
параметры среды вынесены в group_vars, шаблон настроек совпадает с
переменными окружения сервиса уведомлений, а задачи не содержат параметров,
ломающих идемпотентность. Порты и путь тома сверяются с Dockerfile.
"""
import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
ANSIBLE = ROOT / "deploy" / "ansible"
ROLES = ("runtime", "notify", "predict")


def load(path):
    return yaml.safe_load((ANSIBLE / path).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def play():
    plays = load("site.yml")
    assert len(plays) == 1
    return plays[0]


@pytest.fixture(scope="module")
def variables():
    return load("group_vars/local.yml")


@pytest.fixture(scope="module")
def tasks():
    return {role: load(f"roles/{role}/tasks/main.yml") for role in ROLES}


def render(value, variables):
    """Подстановка {{ var }} из group_vars — достаточно для простых выражений."""
    def replace(match):
        return str(variables[match.group(1)])
    return re.sub(r"\{\{\s*(\w+)\s*\}\}", replace, str(value))


def module_args(task_list, module):
    return [task[module] for task in task_list if module in task]


def container(tasks, role):
    (args,) = module_args(tasks[role], "community.docker.docker_container")
    return args


# --- структура ----------------------------------------------------------------


def test_inventory_has_only_local_connection():
    lines = [line.strip() for line in (ANSIBLE / "inventory.ini").read_text(encoding="utf-8").splitlines()
             if line.strip() and not line.startswith("#")]
    assert lines[0] == "[local]"
    hosts = lines[1:]
    assert len(hosts) == 1
    assert hosts[0].startswith("localhost ") and "ansible_connection=local" in hosts[0]


def test_playbook_is_built_from_three_roles(play):
    assert play["hosts"] == "local"
    assert play["gather_facts"] is False
    assert play["roles"] == list(ROLES)
    assert "tasks" not in play and "vars" not in play


def test_template_result_is_not_tracked():
    ignore = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "deploy/ansible/generated/" in ignore
    assert not (ANSIBLE / "generated" / ".gitkeep").exists()


# --- параметры среды -----------------------------------------------------------


def test_lab_resources_have_p15_names_and_free_ports(variables):
    for key in ("app_network", "data_volume", "notify_name", "predict_name"):
        assert variables[key].startswith("ri-") and variables[key].endswith("p15"), key
    assert variables["notify_image"] == "ri-notify:p15"
    assert variables["predict_image"] == "ri-predict:p15"
    # порты не пересекаются со средой p14 (18180/18181)
    assert {variables["predict_host_port"], variables["notify_host_port"]} == {28080, 28081}


def test_internal_ports_match_dockerfiles(variables):
    assert f"EXPOSE {variables['predict_port']}" in (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert variables["notify_port"] == 8001


def test_role_tasks_use_only_group_vars(tasks, variables):
    """Все {{ переменные }} в задачах объявлены в group_vars (кроме встроенных)."""
    builtin = {"playbook_dir"}
    text = "\n".join((ANSIBLE / f"roles/{role}/tasks/main.yml").read_text(encoding="utf-8") for role in ROLES)
    used = set(re.findall(r"\{\{\s*(\w+)\s*\}\}", text))
    assert used - builtin <= set(variables)


# --- роли ---------------------------------------------------------------------


def test_runtime_creates_network_and_volume(tasks):
    (network,) = module_args(tasks["runtime"], "community.docker.docker_network")
    (volume,) = module_args(tasks["runtime"], "community.docker.docker_volume")
    assert network["appends"] is True
    assert network["state"] == volume["state"] == "present"


def test_containers_do_not_force_recreate_or_restart(tasks):
    for role in ("notify", "predict"):
        args = container(tasks, role)
        assert args["state"] == "started"
        assert not args.get("recreate")
        assert not args.get("restart")


def test_notify_renders_settings_before_container(tasks):
    names = [next(key for key in task if key != "name") for task in tasks["notify"]]
    assert names == ["ansible.builtin.file", "ansible.builtin.template",
                     "community.docker.docker_container"]
    (template,) = module_args(tasks["notify"], "ansible.builtin.template")
    assert template["src"] == "notify.env.j2"
    assert container(tasks, "notify")["env_file"] == template["dest"]


def test_notify_state_is_in_volume(tasks, variables):
    args = container(tasks, "notify")
    volumes = [render(v, variables) for v in args["volumes"]]
    assert volumes == [f"{variables['data_volume']}:{variables['data_dir']}"]
    ports = [render(p, variables) for p in args["ports"]]
    assert ports == [f"{variables['notify_host_port']}:8001"]


def test_template_keeps_both_paths_inside_data_dir(variables):
    template = (ANSIBLE / "roles/notify/templates/notify.env.j2").read_text(encoding="utf-8")
    env = dict(line.split("=", 1) for line in render(template, variables).splitlines()
               if line and not line.startswith("#"))
    # имена переменных совпадают с Settings.from_env() сервиса уведомлений
    assert set(env) == {"MESSAGE_DIR", "PROCESSED_IDS_PATH", "LOG_LEVEL"}
    assert env["MESSAGE_DIR"] == f"{variables['data_dir']}/messages"
    assert env["PROCESSED_IDS_PATH"] == f"{variables['data_dir']}/processed_ids.json"
    assert env["LOG_LEVEL"] == variables["log_level"]


def test_prediction_calls_notifier_by_container_name(tasks, variables):
    args = container(tasks, "predict")
    url = render(args["env"]["NOTIFICATION_URL"], variables)
    assert url == f"http://{variables['notify_name']}:8001"
    assert [render(n["name"], variables) for n in args["networks"]] == [variables["app_network"]]
    ports = [render(p, variables) for p in args["ports"]]
    assert ports == [f"{variables['predict_host_port']}:8000"]
