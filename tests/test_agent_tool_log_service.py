
from app.models.agent_tool_log import AgentToolLog
from app.services.agent_tool_log_service import AgentToolLogService


def test_record_successful_tool_call(db_session, user_factory):
    user = user_factory()

    service = AgentToolLogService(db_session)

    log = service.record(
        user_id=user.id,
        tool_name="get_ticket",
        arguments={"ticket_id": 1},
        response={
            "success": True,
            "data": {
                "id": 1,
                "status": "open",
            },
        },
        duration_ms=15,
    )

    assert log.id is not None
    assert log.user_id == user.id
    assert log.tool_name == "get_ticket"
    assert log.success is True
    assert log.arguments == {"ticket_id": 1}
    assert log.result == {
        "id": 1,
        "status": "open",
    }
    assert log.duration_ms == 15


def test_record_failed_tool_call(db_session, user_factory):
    user = user_factory()

    service = AgentToolLogService(db_session)

    log = service.record(
        user_id=user.id,
        tool_name="unknown_tool",
        arguments={},
        response={
            "success": False,
            "error": "不支持的工具",
        },
        duration_ms=2,
    )

    assert log.success is False
    assert log.error_message == "不支持的工具"
    assert log.result is None


def test_sensitive_arguments_are_redacted(db_session, user_factory):
    user = user_factory()

    service = AgentToolLogService(db_session)

    log = service.record(
        user_id=user.id,
        tool_name="test_tool",
        arguments={
            "ticket_id": 1,
            "password": "secret-password",
            "access_token": "secret-token",
            "description": "private description",
        },
        response={
            "success": True,
            "data": {
                "id": 1,
                "content": "private comment",
            },
        },
        duration_ms=1,
    )

    assert log.arguments["ticket_id"] == 1
    assert log.arguments["password"] == "[REDACTED]"
    assert log.arguments["access_token"] == "[REDACTED]"
    assert log.arguments["description"] == "[REDACTED]"
    assert log.result["content"] == "[REDACTED]"


def test_list_logs_with_filters(db_session, user_factory):
    user = user_factory()

    service = AgentToolLogService(db_session)

    service.record(
        user_id=user.id,
        tool_name="get_ticket",
        arguments={"ticket_id": 1},
        response={"success": True, "data": {"id": 1}},
        duration_ms=10,
    )

    service.record(
        user_id=user.id,
        tool_name="get_ticket_comments",
        arguments={"ticket_id": 1},
        response={"success": False, "error": "无权访问"},
        duration_ms=5,
    )

    all_logs = service.get_logs(user_id=user.id)
    assert len(all_logs) == 2

    successful_logs = service.get_logs(
        user_id=user.id,
        success=True,
    )
    assert len(successful_logs) == 1
    assert successful_logs[0].tool_name == "get_ticket"

    comment_logs = service.get_logs(
        user_id=user.id,
        tool_name="get_ticket_comments",
    )
    assert len(comment_logs) == 1
    assert comment_logs[0].success is False


def test_get_logs_rejects_invalid_limit(db_session):
    service = AgentToolLogService(db_session)

    try:
        service.get_logs(limit=201)
        assert False, "应当拒绝超过 200 的 limit"
    except ValueError:
        pass
