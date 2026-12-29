import pytest

from app.core.security import create_access_token
from app.models.agent_tool_log import AgentToolLog
from app.services.agent_tool_log_service import AgentToolLogService


def get_auth_headers(user):
    token = create_access_token(
        data={"sub": str(user.id)}
    )

    return {
        "Authorization": f"Bearer {token}"
    }


def create_log(
    db_session,
    user_id,
    tool_name="get_ticket",
    success=True,
):
    log = AgentToolLog(
        user_id=user_id,
        tool_name=tool_name,
        arguments={"ticket_id": 15},
        success=success,
        result={"ticket_id": 15} if success else None,
        error_message=None if success else "Tool execution failed",
        duration_ms=25,
    )

    db_session.add(log)
    db_session.commit()
    db_session.refresh(log)

    return log


def test_admin_can_get_tool_logs(
    client,
    user_factory,
    db_session,
):
    admin = user_factory(role="admin")

    create_log(
        db_session,
        user_id=admin.id,
    )

    response = client.get(
        "/api/v1/agent/tool-logs",
        headers=get_auth_headers(admin),
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["tool_name"] == "get_ticket"
    assert data[0]["success"] is True
    assert data[0]["arguments"] == {"ticket_id": 15}


@pytest.mark.parametrize(
    "role",
    ["agent", "customer"],
)
def test_non_admin_cannot_get_tool_logs(
    client,
    user_factory,
    role,
):
    user = user_factory(role=role)

    response = client.get(
        "/api/v1/agent/tool-logs",
        headers=get_auth_headers(user),
    )

    assert response.status_code == 403


def test_unauthenticated_user_cannot_get_tool_logs(client):
    response = client.get(
        "/api/v1/agent/tool-logs",
    )

    assert response.status_code == 401


def test_tool_log_filters_work(
    client,
    user_factory,
    db_session,
):
    admin = user_factory(role="admin")

    create_log(
        db_session,
        user_id=admin.id,
        tool_name="get_ticket",
        success=True,
    )

    create_log(
        db_session,
        user_id=admin.id,
        tool_name="get_ticket_comments",
        success=False,
    )

    response = client.get(
        "/api/v1/agent/tool-logs",
        params={
            "tool_name": "get_ticket",
            "success": "true",
            "limit": 1,
        },
        headers=get_auth_headers(admin),
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["tool_name"] == "get_ticket"
    assert data[0]["success"] is True


def test_tool_log_limit_cannot_exceed_200(
    client,
    user_factory,
):
    admin = user_factory(role="admin")

    response = client.get(
        "/api/v1/agent/tool-logs",
        params={"limit": 201},
        headers=get_auth_headers(admin),
    )

    assert response.status_code == 422


def test_tool_log_api_returns_sanitized_data(
    client,
    user_factory,
    db_session,
):
    admin = user_factory(role="admin")

    log_service = AgentToolLogService(db_session)

    log_service.record(
        user_id=admin.id,
        tool_name="get_ticket",
        arguments={
            "ticket_id": 15,
            "api_key": "secret-api-key",
        },
        response={
            "success": True,
            "data": {
                "ticket_id": 15,
                "content": "This content should be redacted",
            },
        },
        duration_ms=30,
        commit=True,
    )

    response = client.get(
        "/api/v1/agent/tool-logs",
        headers=get_auth_headers(admin),
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1

    assert data[0]["arguments"]["ticket_id"] == 15
    assert data[0]["arguments"]["api_key"] == "[REDACTED]"

    assert data[0]["result"]["ticket_id"] == 15
    assert data[0]["result"]["content"] == "[REDACTED]"