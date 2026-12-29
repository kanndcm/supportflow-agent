
from app.core.security import create_access_token
from app.models.ticket import Ticket
from app.services.agent_tool_registry import (
    AgentToolRegistry,
    ToolDefinition,
)
from app.services.agent_tool_service import AgentToolService


def create_ticket(client, user, title="测试工单"):
    """通过真实工单 API 创建测试工单。"""

    token = create_access_token(
        data={"sub": str(user.id)}
    )

    response = client.post(
        "/api/v1/tickets/",
        headers={
            "Authorization": f"Bearer {token}",
        },
        json={
            "title": title,
            "description": "用于 Agent 工具权限测试",
            "priority": "normal",
        },
    )

    assert response.status_code == 201, response.text

    return response.json()


def assign_ticket(db_session, ticket_id, agent_id):
    """将工单分配给指定 Agent。"""

    ticket = db_session.get(Ticket, ticket_id)

    assert ticket is not None

    ticket.assigned_to_id = agent_id
    db_session.commit()

    return ticket


def test_customer_can_get_own_ticket(
    client,
    db_session,
    user_factory,
):
    """客户可以查询自己的工单。"""

    customer = user_factory(role="customer")

    ticket_data = create_ticket(
        client,
        customer,
        "客户自己的工单",
    )

    tool_service = AgentToolService(
        db=db_session,
        current_user=customer,
    )

    result = tool_service.execute(
        tool_name="get_ticket",
        arguments={"ticket_id": ticket_data["id"]},
    )

    assert result["success"] is True
    assert result["data"]["id"] == ticket_data["id"]
    assert result["data"]["title"] == "客户自己的工单"


def test_customer_cannot_get_other_customer_ticket(
    client,
    db_session,
    user_factory,
):
    """客户不能查询其他客户的工单。"""

    customer_a = user_factory(role="customer")
    customer_b = user_factory(role="customer")

    ticket_data = create_ticket(
        client,
        customer_a,
        "其他客户的工单",
    )

    tool_service = AgentToolService(
        db=db_session,
        current_user=customer_b,
    )

    result = tool_service.execute(
        tool_name="get_ticket",
        arguments={"ticket_id": ticket_data["id"]},
    )

    assert result["success"] is False
    assert result["error"] == "工单不存在或无权访问"


def test_agent_can_get_assigned_ticket(
    client,
    db_session,
    user_factory,
):
    """Agent 可以查询分配给自己的工单。"""

    customer = user_factory(role="customer")
    agent = user_factory(role="agent")

    ticket_data = create_ticket(
        client,
        customer,
        "分配给当前 Agent 的工单",
    )

    assign_ticket(
        db_session,
        ticket_data["id"],
        agent.id,
    )

    tool_service = AgentToolService(
        db=db_session,
        current_user=agent,
    )

    result = tool_service.execute(
        tool_name="get_ticket",
        arguments={"ticket_id": ticket_data["id"]},
    )

    assert result["success"] is True
    assert result["data"]["id"] == ticket_data["id"]
    assert result["data"]["assigned_to_id"] == agent.id


def test_agent_cannot_get_ticket_assigned_to_another_agent(
    client,
    db_session,
    user_factory,
):
    """Agent 不能查询分配给其他 Agent 的工单。"""

    customer = user_factory(role="customer")
    agent_a = user_factory(role="agent")
    agent_b = user_factory(role="agent")

    ticket_data = create_ticket(
        client,
        customer,
        "分配给其他 Agent 的工单",
    )

    assign_ticket(
        db_session,
        ticket_data["id"],
        agent_a.id,
    )

    tool_service = AgentToolService(
        db=db_session,
        current_user=agent_b,
    )

    result = tool_service.execute(
        tool_name="get_ticket",
        arguments={"ticket_id": ticket_data["id"]},
    )

    assert result["success"] is False
    assert result["error"] == "工单不存在或无权访问"


def test_admin_can_get_any_customer_ticket(
    client,
    db_session,
    user_factory,
):
    """管理员可以查询其他客户的工单。"""

    customer = user_factory(role="customer")
    admin = user_factory(role="admin")

    ticket_data = create_ticket(
        client,
        customer,
        "客户创建的工单",
    )

    tool_service = AgentToolService(
        db=db_session,
        current_user=admin,
    )

    result = tool_service.execute(
        tool_name="get_ticket",
        arguments={"ticket_id": ticket_data["id"]},
    )

    assert result["success"] is True
    assert result["data"]["id"] == ticket_data["id"]
    assert result["data"]["customer_id"] == customer.id


def test_agent_rejects_invalid_ticket_id(
    db_session,
    user_factory,
):
    """工单 ID 不合法时拒绝执行。"""

    agent = user_factory(role="agent")

    tool_service = AgentToolService(
        db=db_session,
        current_user=agent,
    )

    result = tool_service.execute(
        tool_name="get_ticket",
        arguments={"ticket_id": 0},
    )

    assert result["success"] is False
    assert result["error"] == "工具参数不合法"


def test_agent_rejects_extra_arguments(
    db_session,
    user_factory,
):
    """拒绝工具参数中未定义的额外字段。"""

    agent = user_factory(role="agent")

    tool_service = AgentToolService(
        db=db_session,
        current_user=agent,
    )

    result = tool_service.execute(
        tool_name="get_ticket",
        arguments={
            "ticket_id": 1,
            "user_id": 999,
        },
    )

    assert result["success"] is False
    assert result["error"] == "工具参数不合法"


def test_agent_rejects_unknown_tool(
    db_session,
    user_factory,
):
    """拒绝执行未注册的工具。"""

    agent = user_factory(role="agent")

    tool_service = AgentToolService(
        db=db_session,
        current_user=agent,
    )

    result = tool_service.execute(
        tool_name="delete_ticket",
        arguments={"ticket_id": 1},
    )

    assert result["success"] is False
    assert result["error"] == "不支持的工具"


def test_agent_only_exposes_read_only_tools(
    db_session,
    user_factory,
):
    """只向模型开放两个只读工具。"""

    customer = user_factory(role="customer")

    tool_service = AgentToolService(
        db=db_session,
        current_user=customer,
    )

    names = {
        item["function"]["name"]
        for item in tool_service.get_tool_definitions()
    }

    assert names == {
        "get_ticket",
        "get_ticket_comments",
    }

    assert "update_ticket_status" not in names


def test_customer_cannot_execute_admin_only_tool(
    db_session,
    user_factory,
):
    """客户不能执行只授权给管理员的工具。"""

    customer = user_factory(role="customer")

    definition = ToolDefinition(
        name="admin_only_test_tool",
        description="管理员专用测试工具",
        parameters={
            "type": "object",
            "properties": {},
        },
        handler_name="get_ticket",
        allowed_roles=frozenset({"admin"}),
    )

    try:
        AgentToolRegistry.register(definition)

        tool_service = AgentToolService(
            db=db_session,
            current_user=customer,
        )

        tool_names = {
            item["function"]["name"]
            for item in tool_service.get_tool_definitions()
        }

        assert "admin_only_test_tool" not in tool_names

        result = tool_service.execute(
            tool_name="admin_only_test_tool",
            arguments={"ticket_id": 1},
        )

        assert result["success"] is False
        assert result["error"] == "当前用户没有执行此操作的权限"

    finally:
        AgentToolRegistry.unregister("admin_only_test_tool")
