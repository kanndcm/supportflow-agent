
from app.core.security import create_access_token
from app.models.agent_tool_log import AgentToolLog
from app.services.agent_tool_service import AgentToolService


def create_ticket(client, user):
    """通过工单 API 创建测试工单。"""

    token = create_access_token(
        data={"sub": str(user.id)}
    )

    response = client.post(
        "/api/v1/tickets/",
        headers={
            "Authorization": f"Bearer {token}",
        },
        json={
            "title": "Agent 日志集成测试工单",
            "description": "这段描述不应完整保存在工具日志中",
            "priority": "normal",
        },
    )

    assert response.status_code == 201, response.text

    return response.json()


def get_latest_log(db_session, user_id, tool_name):
    """获取指定用户最近一次工具调用日志。"""

    return (
        db_session.query(AgentToolLog)
        .filter(
            AgentToolLog.user_id == user_id,
            AgentToolLog.tool_name == tool_name,
        )
        .order_by(AgentToolLog.id.desc())
        .first()
    )


def test_successful_tool_call_creates_log(
    client,
    db_session,
    user_factory,
):
    """成功查询工单后，应保存成功日志。"""

    customer = user_factory(role="customer")

    ticket_data = create_ticket(client, customer)

    service = AgentToolService(
        db=db_session,
        current_user=customer,
    )

    result = service.execute(
        tool_name="get_ticket",
        arguments={
            "ticket_id": ticket_data["id"],
        },
    )

    assert result["success"] is True

    log = get_latest_log(
        db_session,
        customer.id,
        "get_ticket",
    )

    assert log is not None
    assert log.success is True
    assert log.user_id == customer.id
    assert log.arguments == {
        "ticket_id": ticket_data["id"],
    }
    assert log.duration_ms >= 0

    # 工单描述不应以原文形式进入日志。
    assert log.result["description"] == "[REDACTED]"


def test_forbidden_ticket_access_creates_failed_log(
    client,
    db_session,
    user_factory,
):
    """越权查询其他客户工单后，应保存失败日志。"""

    customer_a = user_factory(role="customer")
    customer_b = user_factory(role="customer")

    ticket_data = create_ticket(client, customer_a)

    service = AgentToolService(
        db=db_session,
        current_user=customer_b,
    )

    result = service.execute(
        tool_name="get_ticket",
        arguments={
            "ticket_id": ticket_data["id"],
        },
    )

    assert result["success"] is False

    log = get_latest_log(
        db_session,
        customer_b.id,
        "get_ticket",
    )

    assert log is not None
    assert log.success is False
    assert log.user_id == customer_b.id
    assert log.error_message == "工单不存在或无权访问"


def test_unknown_tool_call_creates_failed_log(
    db_session,
    user_factory,
):
    """调用未注册工具后，也应保存失败日志。"""

    agent = user_factory(role="agent")

    service = AgentToolService(
        db=db_session,
        current_user=agent,
    )

    result = service.execute(
        tool_name="delete_ticket",
        arguments={
            "ticket_id": 1,
        },
    )

    assert result["success"] is False

    log = get_latest_log(
        db_session,
        agent.id,
        "delete_ticket",
    )

    assert log is not None
    assert log.success is False
    assert log.user_id == agent.id
    assert log.error_message == "不支持的工具"
