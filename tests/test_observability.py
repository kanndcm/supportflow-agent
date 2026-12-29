import logging

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

import app.main as main_module
from app.main import app


@pytest.fixture
def observability_client():
    with TestClient(app) as test_client:
        yield test_client


def test_health_endpoint(observability_client):
    response = observability_client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_request_id_is_generated(observability_client):
    response = observability_client.get("/health")

    assert response.status_code == 200
    assert response.headers.get("X-Request-ID")


def test_valid_request_id_is_preserved(observability_client):
    request_id = "supportflow-test-001"

    response = observability_client.get(
        "/health",
        headers={"X-Request-ID": request_id},
    )

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == request_id


def test_invalid_request_id_is_replaced(observability_client):
    response = observability_client.get(
        "/health",
        headers={"X-Request-ID": "invalid request id"},
    )

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] != "invalid request id"


def test_readiness_check_success(monkeypatch, observability_client):
    class FakeConnection:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def execute(self, statement):
            assert str(statement) == "SELECT 1"

    class FakeEngine:
        def connect(self):
            return FakeConnection()

    monkeypatch.setattr(main_module, "engine", FakeEngine())

    response = observability_client.get("/health/ready")

    assert response.status_code == 200
    assert response.json()["status"] == "ready"
    assert response.json()["database"] == "connected"


def test_readiness_check_database_failure(monkeypatch, observability_client):
    class FakeEngine:
        def connect(self):
            raise OperationalError(
                "SELECT 1",
                {},
                RuntimeError("database unavailable"),
            )

    monkeypatch.setattr(main_module, "engine", FakeEngine())

    response = observability_client.get("/health/ready")

    assert response.status_code == 503
    assert response.json()["detail"] == "Database is not ready"


def test_workflow_node_logs_execution(caplog):
    from app.services.agent_workflow import instrument_workflow_node

    def sample_node(state):
        return {"answer": "ok"}

    wrapped = instrument_workflow_node(
        "sample_node",
        sample_node,
    )

    with caplog.at_level(logging.INFO):
        result = wrapped({})

    assert result == {"answer": "ok"}
    assert any(
        record.getMessage() == "Agent workflow node completed"
        and getattr(record, "workflow_node", None) == "sample_node"
        and getattr(record, "outcome", None) == "success"
        for record in caplog.records
    )
