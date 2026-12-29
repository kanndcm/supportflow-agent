import json
from types import SimpleNamespace
from unittest.mock import Mock

from app.schemas.agent import AgentTaskPlan
from app.services.agent_task_planner import AgentTaskPlanner


def create_planner_response(data):
    mock_create = Mock(
        return_value=SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content=json.dumps(data, ensure_ascii=False)
                    )
                )
            ]
        )
    )

    llm_service = SimpleNamespace(
        client=SimpleNamespace(
            chat=SimpleNamespace(
                completions=SimpleNamespace(
                    create=mock_create
                )
            )
        )
    )

    return AgentTaskPlanner(llm_service), mock_create


def test_planner_identifies_ticket_query():
    planner, mock_create = create_planner_response(
        {
            "task_type": "query_ticket",
            "ticket_id": 15,
            "needs_clarification": False,
            "clarification_question": None,
            "supported": True,
            "steps": ["调用 get_ticket 查询工单详情"],
            "reply": "",
        }
    )

    plan = planner.plan_task("帮我查询工单 15")

    assert isinstance(plan, AgentTaskPlan)
    assert plan.task_type == "query_ticket"
    assert plan.ticket_id == 15
    assert plan.supported is True
    assert plan.needs_clarification is False

    mock_create.assert_called_once()


def test_planner_requires_ticket_id():
    planner, _ = create_planner_response(
        {
            "task_type": "query_ticket",
            "ticket_id": None,
            "needs_clarification": False,
            "clarification_question": None,
            "supported": True,
            "steps": [],
            "reply": "",
        }
    )

    plan = planner.plan_task("帮我查询一下工单")

    assert plan.needs_clarification is True
    assert plan.ticket_id is None
    assert plan.supported is True
    assert "工单编号" in plan.reply


def test_planner_rejects_unsupported_ticket_update():
    planner, _ = create_planner_response(
        {
            "task_type": "update_ticket_status",
            "ticket_id": 15,
            "needs_clarification": False,
            "clarification_question": None,
            "supported": True,
            "steps": ["修改工单状态"],
            "reply": "工单已经关闭",
        }
    )

    plan = planner.plan_task("关闭工单 15")

    assert plan.task_type == "update_ticket_status"
    assert plan.supported is False
    assert plan.needs_clarification is False
    assert "不支持" in plan.reply


def test_planner_uses_history_for_ticket_comments():
    history = [
        {
            "role": "user",
            "content": "帮我查询工单 15",
        },
        {
            "role": "assistant",
            "content": "工单 15 当前处于处理中。",
        },
    ]

    planner, mock_create = create_planner_response(
        {
            "task_type": "query_ticket_comments",
            "ticket_id": 15,
            "needs_clarification": False,
            "clarification_question": None,
            "supported": True,
            "steps": ["调用 get_ticket_comments 查询工单评论"],
            "reply": "",
        }
    )

    plan = planner.plan_task(
        message="那它的评论呢？",
        history=history,
    )

    assert plan.task_type == "query_ticket_comments"
    assert plan.ticket_id == 15

    sent_messages = mock_create.call_args.kwargs["messages"]

    assert any(
        item.get("content") == "帮我查询工单 15"
        for item in sent_messages
    )

def test_planner_supports_knowledge_question():
    planner, mock_create = create_planner_response(
        {
            "task_type": "knowledge_question",
            "ticket_id": None,
            "needs_clarification": False,
            "clarification_question": None,
            "supported": False,
            "steps": [],
            "reply": "知识库暂不可用",
        }
    )

    plan = planner.plan_task("用户忘记密码后应该如何重新登录？")

    assert plan.task_type == "knowledge_question"
    assert plan.supported is True
    assert plan.needs_clarification is False
    assert plan.ticket_id is None
    assert plan.reply == ""
    assert "由服务端检索已发布的知识库内容" in plan.steps

    mock_create.assert_called_once()


def test_planner_still_rejects_unsupported_human_support():
    planner, _ = create_planner_response(
        {
            "task_type": "human_support",
            "ticket_id": None,
            "needs_clarification": False,
            "clarification_question": None,
            "supported": True,
            "steps": [],
            "reply": "",
        }
    )

    plan = planner.plan_task("帮我转接人工客服")

    assert plan.task_type == "human_support"
    assert plan.supported is False
    assert plan.needs_clarification is False
    assert "人工客服" in plan.reply
