"""Статическая проверка манифестов Kubernetes (практика 16).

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


def test_prediction_uses_notify_service_name(objects):
    (container,) = deployment(objects, "ri-predict")["spec"]["template"]["spec"]["containers"]
    notify_port = service(objects, "ri-notify")["spec"]["ports"][0]["port"]
    assert env_of(container)["NOTIFICATION_URL"] == f"http://ri-notify:{notify_port}"


def test_notification_paths_stay_inside_data_dir(objects):
    (container,) = deployment(objects, "ri-notify")["spec"]["template"]["spec"]["containers"]
    env = env_of(container)
    assert env["MESSAGE_DIR"] == "/app/var/messages"
    assert env["PROCESSED_IDS_PATH"] == "/app/var/processed_ids.json"
