"""Статическая проверка манифестов Kubernetes (практики 16–17).

Кластер в тестах не нужен: проверяется согласованность меток, портов,
образов и адреса сервиса уведомлений с кодом и Dockerfile.
"""
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
K8S = ROOT / "k8s"
NAMESPACE = "ri-p16"


def load(name):
    return yaml.safe_load((K8S / name).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def kustomization():
    return load("kustomization.yaml")


@pytest.fixture(scope="module")
def objects(kustomization):
    return {name: load(name) for name in kustomization["resources"]}


def deployment(objects, app):
    (obj,) = [o for o in objects.values() if o["kind"] == "Deployment" and o["metadata"]["name"] == app]
    return obj


def service(objects, app):
    (obj,) = [o for o in objects.values() if o["kind"] == "Service" and o["metadata"]["name"] == app]
    return obj


def env_of(container):
    return {item["name"]: item.get("value") for item in container.get("env", [])}


def test_kustomization_lists_all_manifests_and_namespace(kustomization):
    assert kustomization["namespace"] == NAMESPACE
    files = sorted(p.name for p in K8S.glob("*.yaml") if p.name != "kustomization.yaml")
    assert sorted(kustomization["resources"]) == files


def test_namespace_object(objects):
    ns = objects["namespace.yaml"]
    assert ns["kind"] == "Namespace" and ns["metadata"]["name"] == NAMESPACE


@pytest.mark.parametrize("app,image,port", [("ri-predict", "ri-predict:p16", 8000),
                                            ("ri-notify", "ri-notify:p16", 8001)])
def test_deployment_and_service_match(objects, app, image, port):
    dep = deployment(objects, app)
    svc = service(objects, app)
    spec = dep["spec"]
    pod_labels = spec["template"]["metadata"]["labels"]

    assert spec["replicas"] == 1
    assert spec["selector"]["matchLabels"] == {"app": app}
    assert pod_labels["app"] == app
    # Service выбирает Pod по той же метке
    assert svc["spec"]["type"] == "ClusterIP"
    assert svc["spec"]["selector"] == {"app": app}

    (container,) = spec["template"]["spec"]["containers"]
    assert container["image"] == image            # без latest
    assert container["imagePullPolicy"] == "IfNotPresent"
    assert [p["containerPort"] for p in container["ports"]] == [port]
    assert [(p["port"], p["targetPort"]) for p in svc["spec"]["ports"]] == [(port, port)]


def test_internal_ports_match_dockerfile():
    assert "EXPOSE 8000" in (ROOT / "Dockerfile").read_text(encoding="utf-8")


def configmap(objects, name):
    (obj,) = [o for o in objects.values() if o["kind"] == "ConfigMap" and o["metadata"]["name"] == name]
    return obj


def test_prediction_settings_come_from_configmap(objects):
    (container,) = deployment(objects, "ri-predict")["spec"]["template"]["spec"]["containers"]
    # адрес соседа не записан прямо в Deployment
    assert "NOTIFICATION_URL" not in env_of(container)
    assert container["envFrom"] == [{"configMapRef": {"name": "ri-predict-config"}}]
    data = configmap(objects, "ri-predict-config")["data"]
    notify_port = service(objects, "ri-notify")["spec"]["ports"][0]["port"]
    # имена совпадают с src/config.py
    config_py = (ROOT / "src" / "config.py").read_text(encoding="utf-8")
    for key in data:
        assert f'"{key}"' in config_py
    assert data["NOTIFICATION_URL"] == f"http://ri-notify:{notify_port}"
    assert data["LOG_LEVEL"] == "INFO"


def test_pvc_is_mounted_to_notification_data_dir(objects):
    pvc = objects["pvc.yaml"]
    assert pvc["kind"] == "PersistentVolumeClaim"
    assert pvc["spec"]["accessModes"] == ["ReadWriteOnce"]
    assert pvc["spec"]["resources"]["requests"]["storage"] == "1Gi"

    dep = deployment(objects, "ri-notify")
    pod = dep["spec"]["template"]["spec"]
    (volume,) = pod["volumes"]
    assert volume["persistentVolumeClaim"]["claimName"] == pvc["metadata"]["name"]
    (container,) = pod["containers"]
    (mount,) = container["volumeMounts"]
    assert (mount["name"], mount["mountPath"]) == (volume["name"], "/app/var")
    # файловый реестр — одна реплика; Recreate не запускает два Pod на одном томе
    assert dep["spec"]["replicas"] == 1
    assert dep["spec"]["strategy"]["type"] == "Recreate"


@pytest.mark.parametrize("app", ["ri-predict", "ri-notify"])
def test_probes_use_ready_and_health(objects, app):
    (container,) = deployment(objects, app)["spec"]["template"]["spec"]["containers"]
    port_names = {p["name"] for p in container["ports"]}
    ready, live = container["readinessProbe"], container["livenessProbe"]
    assert ready["httpGet"]["path"] == "/ready"
    assert live["httpGet"]["path"] == "/health"
    assert {ready["httpGet"]["port"], live["httpGet"]["port"]} <= port_names
    # умеренные интервалы, liveness стартует не раньше readiness
    assert 1 <= ready["periodSeconds"] <= 10 and 5 <= live["periodSeconds"] <= 30
    assert live["initialDelaySeconds"] >= ready.get("initialDelaySeconds", 0)


def test_notification_paths_stay_inside_data_dir(objects):
    (container,) = deployment(objects, "ri-notify")["spec"]["template"]["spec"]["containers"]
    env = env_of(container)
    assert env["MESSAGE_DIR"] == "/app/var/messages"
    assert env["PROCESSED_IDS_PATH"] == "/app/var/processed_ids.json"
