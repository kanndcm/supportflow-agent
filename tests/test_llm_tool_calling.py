
from types import SimpleNamespace
from unittest.mock import Mock

from app.services.llm_service import LLMService
from app.services.agent_tool_registry import AgentToolRegistry


def create_llm_with_responses(responses):
    """创建使用模拟 DeepSeek 响应的 LLMService。"""

    mock_create = Mock(side_effect=responses)

    llm = LLMService.__new__(LLMService)
    llm.client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=mock_create
            )
        )
    )

    return llm, mock_create


def create_tool_response(raw_arguments, tool_name="get_ticket"):
    """创建包含工具调用的模拟模型响应。"""

    tool_call = SimpleNamespace(
        id="call_test_001",
        function=SimpleNamespace(
            name=tool_name,
            arguments=raw_arguments,
        ),
    )

    assistant_message = SimpleNamespace(
        content=None,
        tool_calls=[tool_call],
        model_dump=lambda exclude_none=True: {
            "role": "assistant",
            "tool_calls": [
                {
                    "id": "call_test_001",
                    "type": "function",
                    "function": {
                        "name": tool_name,
                        "arguments": raw_arguments,
                    },
                }
            ],
        },
    )

    return SimpleNamespace(
        choices=[
            SimpleNamespace(message=assistant_message)
        ]
    )


def create_final_response(content="工单查询完成。"):
    """创建不包含工具调用的最终回答。"""

    final_message = SimpleNamespace(
        content=content,
        tool_calls=None,
    )

    return SimpleNamespace(
        choices=[
            SimpleNamespace(message=final_message)
        ]
    )


def create_tool_executor():
    """创建模拟工具执行器。"""

    executor = Mock()

    executor.get_tool_definitions.return_value = (
        AgentToolRegistry.get_openai_tools()
    )

    executor.execute.return_value = {
        "success": True,
        "data": {
            "id": 15,
            "status": "in_progress",
        },
    }

    executor.record_tool_error.return_value = {
        "success": False,
        "error": "模型提供的工具参数格式不正确",
    }

    return executor


def test_chat_with_tools_executes_tool_and_returns_final_answer():
    llm, mock_create = create_llm_with_responses(
        [
            create_tool_response('{"ticket_id": 15}'),
            create_final_response("15号工单目前处于处理中。"),
        ]
    )

    tool_executor = create_tool_executor()

    result = llm.chat_with_tools(
        message="帮我查询15号工单",
        tool_executor=tool_executor,
    )

    assert result == "15号工单目前处于处理中。"

    tool_executor.execute.assert_called_once_with(
        tool_name="get_ticket",
        arguments={"ticket_id": 15},
    )

    tool_executor.record_tool_error.assert_not_called()

    assert tool_executor.get_tool_definitions.call_count == 2
    assert mock_create.call_count == 2

    first_call_tools = mock_create.call_args_list[0].kwargs["tools"]

    tool_names = {
        item["function"]["name"]
        for item in first_call_tools
    }

    assert tool_names == {
        "get_ticket",
        "get_ticket_comments",
    }

    second_messages = mock_create.call_args_list[1].kwargs["messages"]

    tool_messages = [
        item for item in second_messages
        if item.get("role") == "tool"
    ]

    assert len(tool_messages) == 1
    assert tool_messages[0]["tool_call_id"] == "call_test_001"


def test_llm_tools_only_expose_read_only_tools():
    llm, mock_create = create_llm_with_responses(
        [
            create_final_response("你好，我是 SupportFlow AI。")
        ]
    )

    tool_executor = create_tool_executor()

    llm.chat_with_tools(
        message="你好",
        tool_executor=tool_executor,
    )

    sent_tools = mock_create.call_args.kwargs["tools"]

    tool_names = {
        item["function"]["name"]
        for item in sent_tools
    }

    assert tool_names == {
        "get_ticket",
        "get_ticket_comments",
    }

    assert "update_ticket_status" not in tool_names


def test_invalid_json_arguments_create_failed_log():
    llm, _ = create_llm_with_responses(
        [
            create_tool_response('{"ticket_id":'),
            create_final_response("暂时无法查询该工单。"),
        ]
    )

    tool_executor = create_tool_executor()

    result = llm.chat_with_tools(
        message="查询工单",
        tool_executor=tool_executor,
    )

    assert result == "暂时无法查询该工单。"

    tool_executor.execute.assert_not_called()

    tool_executor.record_tool_error.assert_called_once_with(
        tool_name="get_ticket",
        arguments={},
        error_message="模型提供的工具参数格式不正确",
    )


def test_non_object_json_arguments_create_failed_log():
    llm, _ = create_llm_with_responses(
        [
            create_tool_response('[1, 2, 3]'),
            create_final_response("暂时无法查询该工单。"),
        ]
    )

    tool_executor = create_tool_executor()

    result = llm.chat_with_tools(
        message="查询工单",
        tool_executor=tool_executor,
    )

    assert result == "暂时无法查询该工单。"

    tool_executor.execute.assert_not_called()

    tool_executor.record_tool_error.assert_called_once_with(
        tool_name="get_ticket",
        arguments={},
        error_message="模型提供的工具参数格式不正确",
    )
