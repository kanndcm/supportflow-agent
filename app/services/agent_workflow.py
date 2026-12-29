import logging
from functools import wraps
from time import perf_counter
from typing import Any, Callable, TypedDict

from langgraph.graph import END, START, StateGraph

logger = logging.getLogger(__name__)


class AgentWorkflowState(TypedDict, total=False):
    message: str
    history: list[dict[str, Any]]
    llm_service: Any
    intent: Any
    task_plan: Any
    planning_failed: bool
    allowed_tool_names: set[str] | None
    expected_ticket_id: int | None
    answer: str
    transcript: list[dict[str, Any]] | None
    sources: list[Any]
    request: Any
    db: Any
    log_db: Any
    current_user: Any


WorkflowNode = Callable[[AgentWorkflowState], dict[str, Any]]


def select_execution_path(state: AgentWorkflowState) -> str:
    if state.get("planning_failed"):
        return "direct"

    task_plan = state.get("task_plan")

    if task_plan is None:
        return "tools"

    if task_plan.needs_clarification:
        return "direct"

    if not task_plan.supported:
        return "direct"

    if task_plan.task_type == "knowledge_question":
        return "knowledge"

    if state.get("allowed_tool_names") is None:
        return "direct"

    if state.get("expected_ticket_id") is None:
        return "direct"

    return "tools"


def instrument_workflow_node(
    node_name: str,
    node: WorkflowNode,
) -> WorkflowNode:
    @wraps(node)
    def wrapper(state: AgentWorkflowState) -> dict[str, Any]:
        started_at = perf_counter()
        outcome = "error"

        try:
            result = node(state)
            outcome = "success"
            return result
        finally:
            duration_ms = round(
                (perf_counter() - started_at) * 1000,
                2,
            )

            logger.info(
                "Agent workflow node completed",
                extra={
                    "workflow_node": node_name,
                    "duration_ms": duration_ms,
                    "outcome": outcome,
                },
            )

    return wrapper


def build_agent_workflow(
    classify_and_plan: WorkflowNode,
    validate_ticket_context: WorkflowNode,
    prepare_execution: WorkflowNode,
    direct_response: WorkflowNode,
    knowledge_answer: WorkflowNode,
    execute_tools: WorkflowNode,
):
    nodes = {
        "classify_and_plan": classify_and_plan,
        "validate_ticket_context": validate_ticket_context,
        "prepare_execution": prepare_execution,
        "direct_response": direct_response,
        "knowledge_answer": knowledge_answer,
        "execute_tools": execute_tools,
    }

    graph = StateGraph(AgentWorkflowState)

    for node_name, node in nodes.items():
        graph.add_node(
            node_name,
            instrument_workflow_node(node_name, node),
        )

    graph.add_edge(START, "classify_and_plan")
    graph.add_edge("classify_and_plan", "validate_ticket_context")
    graph.add_edge("validate_ticket_context", "prepare_execution")

    graph.add_conditional_edges(
        "prepare_execution",
        select_execution_path,
        {
            "direct": "direct_response",
            "knowledge": "knowledge_answer",
            "tools": "execute_tools",
        },
    )

    graph.add_edge("direct_response", END)
    graph.add_edge("knowledge_answer", END)
    graph.add_edge("execute_tools", END)

    return graph.compile()

