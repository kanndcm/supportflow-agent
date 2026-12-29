from types import SimpleNamespace
from unittest.mock import Mock

from app.services.agent_tool_service import AgentToolService
from app.services.agent_tool_registry import AgentToolRegistry
from app.services.llm_service import LLMService


def test_tool_service_rejects_ticket_id_outside_task_plan(
    db_session,
    user_factory,
):
    agent = user_factory(role="agent")

    tool_service = AgentToolService(
        db=db_session,
        current_user=agent,
        allowed_tool_names={"get_ticket"},
        expected_ticket_id=15,
    )

    result = tool_service.execute(
        tool_name="get_ticket",
        arguments={"ticket_id": 16},
    )

    assert result["success"] is False
    assert result["error"] == (
        "工具参数中的工单 ID 与任务计划不一致"
    )


def test_tool_service_only_exposes_task_allowed_tool(
    db_session,
    user_factory,
):
    agent = user_factory(role="agent")

    tool_service = AgentToolService(
        db=db_session,
        current_user=agent,
        allowed_tool_names={"get_ticket"},
        expected_ticket_id=15,
    )

    definitions = tool_service.get_tool_definitions()

    names = {
        item["function"]["name"]
        for item in definitions
    }

    assert names == {"get_ticket"}


def test_llm_rejects_tool_outside_task_allowlist():
    tool_call = SimpleNamespace(
        id="call_policy_test",
        function=SimpleNamespace(
            name="get_ticket",
            arguments='{"ticket_id": 15}',
        ),
        model_dump=lambda exclude_none=True: {
            "id": "call_policy_test",
            "type": "function",
            "function": {
                "name": "get_ticket",
                "arguments": '{"ticket_id": 15}',
            },
        },
    )

    assistant_message = SimpleNamespace(
        content=None,
        tool_calls=[tool_call],
    )

    tool_response = SimpleNamespace(
        choices=[
            SimpleNamespace(message=assistant_message)
        ]
    )

    final_message = SimpleNamespace(
        content="当前任务不允许查询工单。",
        tool_calls=None,
    )

    final_response = SimpleNamespace(
        choices=[
            SimpleNamespace(message=final_message)
        ]
    )

    mock_create = Mock(
        side_effect=[
            tool_response,
            final_response,
        ]
    )

    llm = LLMService.__new__(LLMService)
    llm.client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=mock_create
            )
        )
    )

    executor = Mock()
    executor.get_tool_definitions.return_value = (
        AgentToolRegistry.get_openai_tools()
    )

    executor.record_tool_error.return_value = {
        "success": False,
        "error": "当前任务不允许调用该工具",
    }

    result = llm.chat_with_tools(
        message="请帮我查询工单",
        tool_executor=executor,
        allowed_tool_names={"get_ticket_comments"},
    )

    assert result == "当前任务不允许查询工单。"

    executor.execute.assert_not_called()

    executor.record_tool_error.assert_called_once()

    sent_tools = mock_create.call_args_list[0].kwargs["tools"]

    sent_names = {
        item["function"]["name"]
        for item in sent_tools
    }

    assert sent_names == {"get_ticket_comments"}