import json
import runpy
import sys
from types import SimpleNamespace
from unittest.mock import Mock

import health.deployment_inspector as inspector
import pytest
from health.deployment_inspector import evaluate_deployment, inspect_deployments, main
from kubernetes import client, config
from kubernetes.client.exceptions import ApiException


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

def test_inspect_deployments_success(monkeypatch):
    test_success = make_deployment("backend", "default", 3, 3)
    test_failure = make_deployment("mongo", "default", 1, 0)
    items = [test_success, test_failure]
    sim_deploy = SimpleNamespace(items=items)
    mock_api = Mock()
    mock_api.list_deployment_for_all_namespaces.return_value = sim_deploy
    monkeypatch.setattr(config, "load_kube_config", lambda context: None)
    monkeypatch.setattr(client, "AppsV1Api", lambda: mock_api)
    results = inspect_deployments()
    mock_api.list_deployment_for_all_namespaces.assert_called_once_with(
        _request_timeout=15
    )

    assert results[0]["name"] == "backend"
    assert results[0]["namespace"] == "default"
    assert results[0]["desired"] == 3
    assert results[0]["ready"] == 3
    assert results[0]["healthy"] is True

    assert results[1]["name"] == "mongo"
    assert results[1]["namespace"] == "default"
    assert results[1]["desired"] == 1
    assert results[1]["ready"] == 0
    assert results[1]["healthy"] is False


def test_main_json_output(monkeypatch, capsys):
    json_dict = make_deployment("backend", "default", 3, 3)
    deployment = evaluate_deployment(json_dict)
    json_list = [deployment]
    

    monkeypatch.setattr(inspector, "inspect_deployments", lambda: json_list)
    monkeypatch.setattr(sys, "argv", ["deployment_inspector.py", "--format", "json"])

    main_value = main()
    captured = capsys.readouterr()
    json_capture = captured.out
    json_object = json.loads(json_capture)

    assert main_value == 0
    assert len(json_object) == 1
    assert json_object[0]["name"] == "backend"
    assert json_object[0]["namespace"] == "default"
    assert json_object[0]["desired"] == 3
    assert json_object[0]["ready"] == 3
    assert json_object[0]["healthy"] is True

def test_cli_entry_point_success(monkeypatch, capsys):

    monkeypatch.setattr(sys, "argv", ["deployment_inspector.py"])

    healthy_deployment = make_deployment("backend", "default", 3, 3)
    items = [healthy_deployment]
    sim_deploy = SimpleNamespace(items=items)
    mock_api = Mock()
    mock_api.list_deployment_for_all_namespaces.return_value = sim_deploy

    monkeypatch.setattr(config, "load_kube_config", lambda context: None)
    monkeypatch.setattr(client, "AppsV1Api", lambda: mock_api)


    with pytest.raises(SystemExit) as exc_info:
        runpy.run_module(
            "health.deployment_inspector",
            run_name="__main__"
        )
        captured = capsys.readouterr()
        
        assert exc_info.value.code == 0
        assert captured.out in "Kubernetes Deployment Health Report"
        assert captured.out in "default/backend"
        assert captured.out in "HEALTHY"
        assert captured.err == ""
        mock_api.list_deployment_for_all_namespaces.assert_called_once_with(
        _request_timeout=15
    )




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

