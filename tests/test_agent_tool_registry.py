
import pytest

from app.services.agent_tool_registry import (
    AgentToolRegistry,
    ToolDefinition,
)


def test_default_tools_registered():
    """注册中心默认注册两个只读工具。"""

    names = {item.name for item in AgentToolRegistry.get_all()}

    assert names == {"get_ticket", "get_ticket_comments"}


def test_get_tool_by_name():
    """根据名称获取已注册工具。"""

    definition = AgentToolRegistry.get_by_name("get_ticket")

    assert definition is not None
    assert definition.name == "get_ticket"


def test_get_unknown_tool_returns_none():
    """查询不存在的工具返回 None。"""

    assert AgentToolRegistry.get_by_name("unknown_tool") is None


def test_get_openai_tools():
    """注册中心能够生成 OpenAI 兼容工具定义。"""

    tools = AgentToolRegistry.get_openai_tools()

    assert len(tools) == 2
    assert all(item["type"] == "function" for item in tools)

    names = {
        item["function"]["name"]
        for item in tools
    }

    assert names == {"get_ticket", "get_ticket_comments"}


def test_tool_parameters_use_pydantic_schema():
    """工具参数来自 Pydantic Schema。"""

    definition = AgentToolRegistry.get_by_name("get_ticket")

    assert definition is not None
    assert definition.parameters["type"] == "object"
    assert "ticket_id" in definition.parameters["properties"]


def test_update_ticket_status_is_not_registered():
    """不向 Agent 注册修改工单状态工具。"""

    assert (
        AgentToolRegistry.get_by_name("update_ticket_status")
        is None
    )

    names = {
        item["function"]["name"]
        for item in AgentToolRegistry.get_openai_tools()
    }

    assert "update_ticket_status" not in names


def test_register_new_tool():
    """可以注册新的工具。"""

    definition = ToolDefinition(
        name="test_new_tool",
        description="测试工具",
        parameters={"type": "object", "properties": {}},
        handler_name="get_ticket",
        allowed_roles=frozenset({"admin"}),
    )

    try:
        AgentToolRegistry.register(definition)

        assert (
            AgentToolRegistry.get_by_name("test_new_tool")
            == definition
        )
    finally:
        AgentToolRegistry.unregister("test_new_tool")


def test_register_duplicate_tool_raises_value_error():
    """重复注册工具应当报错。"""

    definition = ToolDefinition(
        name="test_duplicate_tool",
        description="重复注册测试",
        parameters={"type": "object", "properties": {}},
        handler_name="get_ticket",
    )

    try:
        AgentToolRegistry.register(definition)

        with pytest.raises(ValueError):
            AgentToolRegistry.register(definition)
    finally:
        AgentToolRegistry.unregister("test_duplicate_tool")


def test_register_invalid_object_raises_type_error():
    """不能注册非 ToolDefinition 对象。"""

    with pytest.raises(TypeError):
        AgentToolRegistry.register({"name": "invalid"})


def test_unregister_tool():
    """注销工具成功，重复注销返回 False。"""

    definition = ToolDefinition(
        name="test_unregister_tool",
        description="注销测试",
        parameters={"type": "object", "properties": {}},
        handler_name="get_ticket",
    )

    AgentToolRegistry.register(definition)

    assert AgentToolRegistry.unregister("test_unregister_tool") is True
    assert AgentToolRegistry.get_by_name("test_unregister_tool") is None
    assert AgentToolRegistry.unregister("test_unregister_tool") is False
