from pytest import MonkeyPatch
import pytest
import sys
from types import SimpleNamespace
from health.deployment_inspector import evaluate_deployment
from unittest.mock import Mock
from kubernetes.client.exceptions import ApiException
from health.deployment_inspector import inspect_deployments, main
from kubernetes import client, config
import health.deployment_inspector as inspector

def make_deployment(name, namespace, desired, ready):
    metadata = SimpleNamespace(name=name, namespace=namespace)
    spec = SimpleNamespace(replicas=desired)
    status = SimpleNamespace(ready_replicas=ready)

    deployment = SimpleNamespace(metadata=metadata, spec=spec, status=status)

    return deployment


def test_main_healthy_code(monkeypatch):

    health = {
        "namespace": "default",
        "name": "backend",
        "desired": 3,
        "ready": 3,
        "healthy": True
    }

    healthy_list = [health]
    monkeypatch.setattr(inspector, "inspect_deployments", lambda: healthy_list)
    monkeypatch.setattr(sys, "argv", ["deployment_inspector.py"])

    assert main() == 0
    
def test_main_unhealthy_code(monkeypatch):

    unhealthy = {
        "namespace": "default",
        "name": "backend",
        "desired": 3,
        "ready": 1,
        "healthy": False
    }

    unhealthy_list = [unhealthy]
    monkeypatch.setattr(inspector, "inspect_deployments", lambda: unhealthy_list)
    monkeypatch.setattr(sys, "argv", ["deployment_inspector.py"])

    assert main() == 1


def test_main_api_error_code(monkeypatch):

    mock_main = Mock(side_effect=ApiException(status=403, reason="Forbidden"))
    monkeypatch.setattr(inspector, "main", mock_main)
    assert inspector.run() == 2

def test_main_unexpected_error_code(monkeypatch):
    error_code = Mock(side_effect=ValueError("Invalid deployment data"))
    monkeypatch.setattr(inspector, "main", error_code)
    value_n = inspector.run()
    assert value_n == 2

def test_kubernetes_api_failure(monkeypatch):

    mock_api = Mock()
    mock_api.list_deployment_for_all_namespaces.side_effect = ApiException(
        status=403,
        reason="Forbidden"
        )
    monkeypatch.setattr(config, "load_kube_config", lambda context: None)
    monkeypatch.setattr(client, "AppsV1Api", lambda: mock_api)
    with pytest.raises(ApiException):
        inspect_deployments()



def test_healthy_deployment():

    healthy_test = make_deployment("backend", "default", 3, 3)

    result = evaluate_deployment(healthy_test)

    assert result["healthy"] is True
    assert result["desired"] == 3
    assert result["ready"] == 3  

def test_unhealthy_deployment():
    unhealthy_test = make_deployment('backend', 'default', 3, 1)

    result = evaluate_deployment(unhealthy_test)

    assert result["healthy"] is False
    assert result["desired"] == 3
    assert result["ready"] == 1

def test_missing_ready_replicas():
    
    missing_test = make_deployment('backend', 'default', 2, None)

    result = evaluate_deployment(missing_test)

    assert result["healthy"] is False
    assert result["ready"] == 0
    assert result["desired"] == 2

def test_zero_replicas():
    zero_test = make_deployment('backend', 'default', 0, 0)

    result = evaluate_deployment(zero_test)

    assert result["healthy"] is True
    assert result["ready"] == 0
    assert result["desired"] == 0

