"""Статическая проверка playbook развёртывания (практика 14).

Ansible в тестах не запускается: проверяется, что playbook описывает
желаемое состояние без параметров, ломающих идемпотентность, и что
порты, путь тома и адрес соседа согласованы с кодом и Dockerfile.
"""
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
ANSIBLE = ROOT / "deploy" / "ansible"


@pytest.fixture(scope="module")
def play():
    plays = yaml.safe_load((ANSIBLE / "site.yml").read_text(encoding="utf-8"))
    assert len(plays) == 1
    return plays[0]


def tasks_by_module(play, module):
    return [task[module] for task in play["tasks"] if module in task]


def render(value, variables):
    for name, var in variables.items():
        value = value.replace("{{ %s }}" % name, str(var))
    return value


def test_inventory_has_only_local_connection():
    lines = [line.strip() for line in (ANSIBLE / "inventory.ini").read_text(encoding="utf-8").splitlines()
             if line.strip() and not line.startswith("#")]
    assert lines[0] == "[local]"
    hosts = lines[1:]
    assert len(hosts) == 1
    assert hosts[0].startswith("localhost ") and "ansible_connection=local" in hosts[0]


def test_play_targets_local_group(play):
    assert play["hosts"] == "local"
    assert play["gather_facts"] is False


def test_resources_have_separate_lab_names(play):
    v = play["vars"]
    for key in ("app_network", "data_volume", "notify_container", "predict_container"):
        assert v[key].startswith("ri-") and v[key].endswith("p14"), key
    assert v["notify_image"] == "ri-notify:p14"
    assert v["predict_image"] == "ri-predict:p14"


def test_containers_do_not_force_recreate_or_restart(play):
    containers = tasks_by_module(play, "community.docker.docker_container")
    assert len(containers) == 2
    for container in containers:
        assert container["state"] == "started"
        assert not container.get("recreate")
        assert not container.get("restart")


def test_network_task_keeps_attached_containers(play):
    (network,) = tasks_by_module(play, "community.docker.docker_network")
    assert network["appends"] is True


def test_ports_match_dockerfile_and_do_not_clash(play):
    v = play["vars"]
    containers = {render(c["name"], v): c for c in tasks_by_module(play, "community.docker.docker_container")}
    predict_ports = [render(p, v) for p in containers[v["predict_container"]]["ports"]]
    notify_ports = [render(p, v) for p in containers[v["notify_container"]]["ports"]]
    # внутренний порт сервиса предсказаний — EXPOSE из Dockerfile
    assert "EXPOSE 8000" in (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert predict_ports == [f"{v['predict_port']}:8000"]
    assert notify_ports == [f"{v['notify_port']}:8001"]
    assert v["predict_port"] != v["notify_port"]


def test_notification_state_is_in_named_volume(play):
    v = play["vars"]
    containers = {render(c["name"], v): c for c in tasks_by_module(play, "community.docker.docker_container")}
    volumes = [render(x, v) for x in containers[v["notify_container"]]["volumes"]]
    # /app/var — DATA_DIR сервиса уведомлений: messages/ и processed_ids.json
    assert volumes == [f"{v['data_volume']}:/app/var"]


def test_prediction_calls_notifier_by_container_name(play):
    v = play["vars"]
    containers = {render(c["name"], v): c for c in tasks_by_module(play, "community.docker.docker_container")}
    predict = containers[v["predict_container"]]
    assert render(predict["env"]["NOTIFICATION_URL"], v) == f"http://{v['notify_container']}:8001"
    assert [render(n["name"], v) for n in predict["networks"]] == [v["app_network"]]
