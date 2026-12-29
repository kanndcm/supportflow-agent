from typing import Any, Callable, TypedDict

from langgraph.graph import END, START, StateGraph


class AgentWorkflowState(TypedDict, total=False):
    """Agent LangGraph 工作流共享状态。"""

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


WorkflowNode = Callable[
    [AgentWorkflowState],
    dict[str, Any],
]


def select_execution_path(
    state: AgentWorkflowState,
) -> str:
    """根据已经过服务端核验的任务状态选择执行路径。"""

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


def build_agent_workflow(
    *,
    classify_and_plan: WorkflowNode,
    validate_ticket_context: WorkflowNode,
    prepare_execution: WorkflowNode,
    direct_response: WorkflowNode,
    knowledge_answer: WorkflowNode,
    execute_tools: WorkflowNode,
):
    """构建 Agent 的显式 LangGraph 工作流。"""

    graph = StateGraph(AgentWorkflowState)

    graph.add_node(
        "classify_and_plan",
        classify_and_plan,
    )

    graph.add_node(
        "validate_ticket_context",
        validate_ticket_context,
    )

    graph.add_node(
        "prepare_execution",
        prepare_execution,
    )

    graph.add_node(
        "direct_response",
        direct_response,
    )

    graph.add_node(
        "knowledge_answer",
        knowledge_answer,
    )

    graph.add_node(
        "execute_tools",
        execute_tools,
    )

    graph.add_edge(
        START,
        "classify_and_plan",
    )

    graph.add_edge(
        "classify_and_plan",
        "validate_ticket_context",
    )

    graph.add_edge(
        "validate_ticket_context",
        "prepare_execution",
    )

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
