from types import SimpleNamespace

import pytest

from app.services.agent_workflow import (
    build_agent_workflow,
    select_execution_path,
)


def make_plan(
    task_type="query_ticket",
    needs_clarification=False,
    supported=True,
):
    return SimpleNamespace(
        task_type=task_type,
        needs_clarification=needs_clarification,
        supported=supported,
    )


@pytest.mark.parametrize(
    ("state", "expected"),
    [
        (
            {"planning_failed": True},
            "direct",
        ),
        (
            {"task_plan": None},
            "tools",
        ),
        (
            {
                "task_plan": make_plan(
                    needs_clarification=True,
                ),
                "allowed_tool_names": {"get_ticket"},
                "expected_ticket_id": 101,
            },
            "direct",
        ),
        (
            {
                "task_plan": make_plan(
                    supported=False,
                ),
                "allowed_tool_names": {"get_ticket"},
                "expected_ticket_id": 101,
            },
            "direct",
        ),
        (
            {
                "task_plan": make_plan(
                    task_type="knowledge_question",
                ),
            },
            "knowledge",
        ),
        (
            {
                "task_plan": make_plan(),
                "allowed_tool_names": {"get_ticket"},
                "expected_ticket_id": 101,
            },
            "tools",
        ),
        (
            {
                "task_plan": make_plan(),
                "allowed_tool_names": None,
                "expected_ticket_id": 101,
            },
            "direct",
        ),
        (
            {
                "task_plan": make_plan(),
                "allowed_tool_names": {"get_ticket"},
                "expected_ticket_id": None,
            },
            "direct",
        ),
    ],
)
def test_select_execution_path(state, expected):
    assert select_execution_path(state) == expected


@pytest.mark.parametrize(
    ("task_type", "allowed_tools", "ticket_id", "expected_node"),
    [
        (
            "query_ticket",
            {"get_ticket"},
            101,
            "tools",
        ),
        (
            "knowledge_question",
            None,
            None,
            "knowledge",
        ),
        (
            "other",
            None,
            None,
            "direct",
        ),
    ],
)
def test_workflow_executes_selected_node(
    task_type,
    allowed_tools,
    ticket_id,
    expected_node,
):
    task_plan = make_plan(task_type=task_type)
    executed = []

    def classify_and_plan(state):
        return {
            "task_plan": task_plan,
            "planning_failed": False,
        }

    def validate_ticket_context(state):
        return {}

    def prepare_execution(state):
        return {
            "allowed_tool_names": allowed_tools,
            "expected_ticket_id": ticket_id,
        }

    def direct_response(state):
        executed.append("direct")
        return {
            "answer": "direct answer",
            "transcript": [],
        }

    def knowledge_answer(state):
        executed.append("knowledge")
        return {
            "answer": "knowledge answer",
            "transcript": [],
            "sources": [],
        }

    def execute_tools(state):
        executed.append("tools")
        return {
            "answer": "tool answer",
            "transcript": [],
        }

    workflow = build_agent_workflow(
        classify_and_plan=classify_and_plan,
        validate_ticket_context=validate_ticket_context,
        prepare_execution=prepare_execution,
        direct_response=direct_response,
        knowledge_answer=knowledge_answer,
        execute_tools=execute_tools,
    )

    result = workflow.invoke(
        {
            "message": "test message",
            "history": [],
            "sources": [],
        }
    )

    assert executed == [expected_node]
    assert result["answer"]


def test_workflow_routes_planning_failure_to_direct_response():
    executed = []

    def classify_and_plan(state):
        return {
            "planning_failed": True,
            "task_plan": None,
        }

    def validate_ticket_context(state):
        return {}

    def prepare_execution(state):
        return {
            "allowed_tool_names": None,
            "expected_ticket_id": None,
        }

    def direct_response(state):
        executed.append("direct")
        return {
            "answer": "planning failed",
            "transcript": [],
        }

    def knowledge_answer(state):
        executed.append("knowledge")
        return {
            "answer": "knowledge answer",
            "transcript": [],
        }

    def execute_tools(state):
        executed.append("tools")
        return {
            "answer": "tool answer",
            "transcript": [],
        }

    workflow = build_agent_workflow(
        classify_and_plan=classify_and_plan,
        validate_ticket_context=validate_ticket_context,
        prepare_execution=prepare_execution,
        direct_response=direct_response,
        knowledge_answer=knowledge_answer,
        execute_tools=execute_tools,
    )

    result = workflow.invoke(
        {
            "message": "test message",
            "history": [],
        }
    )

    assert executed == ["direct"]
    assert result["answer"] == "planning failed"
