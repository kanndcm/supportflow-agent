import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from openai import APIError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_log_db, get_current_user
from app.models.user import User
from app.schemas.agent import (
    AgentChatRequest,
    AgentChatResponse,
    AgentIntent,
    KnowledgeSource,
)
from app.services.agent_task_planner import AgentTaskPlanner
from app.services.upstream_errors import upstream_http_status
from app.services.agent_tool_service import AgentToolService
from app.services.agent_workflow import build_agent_workflow
from app.services.conversation_service import ConversationService
from app.services.conversation_message_service import ConversationMessageService
from app.services.knowledge_vector_service import KnowledgeVectorService
from app.services.llm_service import LLMService
from app.services.ticket_context_service import resolve_ticket_id


router = APIRouter(
    prefix="/api/v1/agent",
    tags=["Agent"],
)


# 由服务端决定任务类型可以使用哪些工具。
# 不使用模型生成的 steps 或工具名称作为权限依据。
TASK_TOOL_ALLOWLIST = {
    "query_ticket": {
        "get_ticket",
    },
    "query_ticket_comments": {
        "get_ticket_comments",
    },
}


QUERY_TASK_TYPES = {
    "query_ticket",
    "query_ticket_comments",
}


def convert_message_to_llm_format(message: Any) -> dict:
    """将数据库消息转换成 DeepSeek/OpenAI 消息格式。"""

    result = {
        "role": message.role,
        "content": message.content,
    }

    if message.tool_calls is not None:
        result["tool_calls"] = message.tool_calls

    if message.tool_call_id is not None:
        result["tool_call_id"] = message.tool_call_id

    if message.name is not None:
        result["name"] = message.name

    return result


def require_ticket_clarification(task_plan: Any) -> None:
    """强制要求用户提供或确认明确的工单编号。"""

    task_plan.ticket_id = None
    task_plan.supported = True
    task_plan.needs_clarification = True
    task_plan.clarification_question = (
        "请确认需要查询的工单编号。"
    )
    task_plan.reply = (
        "为了避免查询错误，请告诉我你要查询的工单编号。"
    )
    task_plan.steps = [
        "向用户确认需要查询的工单编号"
    ]


def build_knowledge_sources(
    results: list[Any],
) -> list[KnowledgeSource]:
    """仅根据服务端实际检索结果构造来源，不接受模型生成的来源。"""

    return [
        KnowledgeSource(
            document_id=item.document_id,
            chunk_id=item.chunk_id,
            title=item.document_title,
            source_name=item.source_name,
            chunk_index=item.chunk_index,
            similarity=item.similarity,
        )
        for item in results
    ]


def build_direct_transcript(
    message: str,
    answer: str,
) -> list[dict[str, Any]]:
    """构造不涉及工具调用的对话记录。"""

    return [
        {
            "role": "user",
            "content": message,
        },
        {
            "role": "assistant",
            "content": answer,
        },
    ]


@router.post("/chat", response_model=AgentChatResponse)
def chat_with_agent(
    request: AgentChatRequest,
    db: Session = Depends(get_db),
    log_db: Session = Depends(get_log_db),
    current_user: User = Depends(get_current_user),
):
    conversation_service = ConversationService(db)
    message_service = ConversationMessageService(db)

    try:
        # 1. 获取已有对话，或者创建新对话。
        if request.conversation_id is None:
            conversation = conversation_service.create_conversation(
                user_id=current_user.id,
                title=request.message[:200],
                commit=False,
            )
        else:
            conversation = conversation_service.get_conversation(
                conversation_id=request.conversation_id,
                user_id=current_user.id,
            )

        # 2. 获取当前对话的历史消息。
        old_messages = message_service.get_messages(
            conversation_id=conversation.id,
            user_id=current_user.id,
        )

        history = [
            convert_message_to_llm_format(item)
            for item in old_messages
        ]

        llm_service = LLMService()

        # 3. 定义 LangGraph 工作节点。
        # 保留在 API 模块中创建服务对象的方式，
        # 以兼容现有测试对 app.api.agent 的 monkeypatch。

        def classify_and_plan(
            state: dict[str, Any],
        ) -> dict[str, Any]:
            """执行意图识别和任务规划。"""

            intent = AgentIntent(
                intent="other",
                confidence=0.0,
                reply="暂时无法准确判断用户意图。",
            )

            classifier = getattr(
                llm_service,
                "classify_intent",
                None,
            )

            if callable(classifier):
                try:
                    intent = classifier(
                        message=request.message,
                        history=history,
                    )
                except (
                    ValueError,
                    TypeError,
                    RuntimeError,
                ):
                    intent = AgentIntent(
                        intent="other",
                        confidence=0.0,
                        reply="暂时无法准确判断用户意图。",
                    )

            task_plan = None
            planning_failed = False

            # 兼容现有测试中的 FakeLLMService。
            # 真实 LLMService 有 client 属性，必须经过任务规划。
            if getattr(llm_service, "client", None) is not None:
                try:
                    planner = AgentTaskPlanner(llm_service)

                    task_plan = planner.plan_task(
                        message=request.message,
                        history=history,
                    )

                except (
                    ValueError,
                    TypeError,
                    RuntimeError,
                ):
                    # 规划失败时采用 fail-closed 策略。
                    # 不允许退回不受任务计划约束的工具调用。
                    planning_failed = True

            return {
                "intent": intent,
                "task_plan": task_plan,
                "planning_failed": planning_failed,
            }

        def validate_ticket_context(
            state: dict[str, Any],
        ) -> dict[str, Any]:
            """使用服务端上下文核验工单编号。"""

            task_plan = state.get("task_plan")

            if (
                task_plan is None
                or task_plan.task_type not in QUERY_TASK_TYPES
            ):
                return {}

            grounded_ticket_id, ambiguous = resolve_ticket_id(
                current_message=request.message,
                history=history,
            )

            if ambiguous or grounded_ticket_id is None:
                require_ticket_clarification(task_plan)

            else:
                # 服务端解析结果覆盖模型返回的编号。
                task_plan.ticket_id = grounded_ticket_id
                task_plan.needs_clarification = False
                task_plan.clarification_question = None

            return {
                "task_plan": task_plan,
            }

        def prepare_execution(
            state: dict[str, Any],
        ) -> dict[str, Any]:
            """根据任务计划生成服务端执行策略。"""

            task_plan = state.get("task_plan")

            allowed_tool_names = None
            expected_ticket_id = None

            if task_plan is not None:
                allowed_tool_names = TASK_TOOL_ALLOWLIST.get(
                    task_plan.task_type
                )

                if (
                    allowed_tool_names is not None
                    and not task_plan.needs_clarification
                    and task_plan.supported
                ):
                    expected_ticket_id = task_plan.ticket_id

            return {
                "allowed_tool_names": allowed_tool_names,
                "expected_ticket_id": expected_ticket_id,
            }

        def direct_response(
            state: dict[str, Any],
        ) -> dict[str, Any]:
            """处理不需要调用工具或 RAG 的任务。"""

            task_plan = state.get("task_plan")

            if state.get("planning_failed"):
                answer = (
                    "抱歉，当前暂时无法完成任务规划。"
                    "为避免执行错误操作，请稍后重试。"
                )

            elif (
                task_plan is not None
                and task_plan.needs_clarification
            ):
                answer = (
                    task_plan.reply
                    or task_plan.clarification_question
                    or "请提供需要查询的工单编号，以便继续查询。"
                )

            elif (
                task_plan is not None
                and not task_plan.supported
            ):
                answer = (
                    task_plan.reply
                    or "抱歉，当前系统暂不支持该操作。"
                )

            elif (
                task_plan is not None
                and state.get("allowed_tool_names") is None
            ):
                answer = (
                    task_plan.reply
                    or "抱歉，当前系统暂不支持该类型的任务。"
                )

            elif (
                task_plan is not None
                and state.get("expected_ticket_id") is None
            ):
                answer = (
                    task_plan.clarification_question
                    or "请提供工单编号，以便继续查询。"
                )

            else:
                answer = "抱歉，当前暂时无法处理该请求，请稍后重试。"

            return {
                "answer": answer,
                "transcript": build_direct_transcript(
                    request.message,
                    answer,
                ),
            }

        def knowledge_answer(
            state: dict[str, Any],
        ) -> dict[str, Any]:
            """执行服务端专用 RAG 流程。"""

            try:
                knowledge_service = KnowledgeVectorService(db)

                results = knowledge_service.search(
                    query=request.message,
                    top_k=5,
                )

                sources: list[KnowledgeSource] = []

                if not results:
                    answer = (
                        "抱歉，目前知识库中没有检索到与该问题相关的已发布资料。"
                        "你可以补充问题细节，或联系管理员完善知识库。"
                    )

                else:
                    answer = llm_service.generate_knowledge_answer(
                        message=request.message,
                        results=results,
                        history=history,
                    )

                    sources = build_knowledge_sources(results)

                return {
                    "answer": answer,
                    "sources": sources,
                    "transcript": build_direct_transcript(
                        request.message,
                        answer,
                    ),
                }

            except APIError:
                raise

            except (
                ValueError,
                TypeError,
                RuntimeError,
                SQLAlchemyError,
            ):
                db.rollback()
                raise HTTPException(
                    status_code=503,
                    detail="知识库服务暂时不可用，请稍后重试。",
                )

        def execute_tools(
            state: dict[str, Any],
        ) -> dict[str, Any]:
            """执行受服务端任务白名单约束的工具调用。"""

            allowed_tool_names = state.get(
                "allowed_tool_names"
            )

            expected_ticket_id = state.get(
                "expected_ticket_id"
            )

            tool_executor = AgentToolService(
                db=db,
                current_user=current_user,
                log_db=log_db,
                allowed_tool_names=allowed_tool_names,
                expected_ticket_id=expected_ticket_id,
            )

            chat_arguments = {
                "message": request.message,
                "tool_executor": tool_executor,
                "history": history,
                "return_messages": True,
            }

            classifier = getattr(
                llm_service,
                "classify_intent",
                None,
            )

            if callable(classifier):
                intent = state["intent"]
                context_reply = intent.reply

                task_plan = state.get("task_plan")

                if task_plan is not None:
                    context_reply += (
                        "\n任务规划结果："
                        + json.dumps(
                            task_plan.model_dump(),
                            ensure_ascii=False,
                        )
                    )

                task_context = AgentIntent(
                    intent=intent.intent,
                    confidence=intent.confidence,
                    reply=context_reply,
                )

                chat_arguments["task_context"] = task_context

            if state.get("task_plan") is not None:
                chat_arguments["allowed_tool_names"] = (
                    allowed_tool_names
                )

            answer, transcript = llm_service.chat_with_tools(
                **chat_arguments
            )

            return {
                "answer": answer,
                "transcript": transcript,
            }

        # 4. 构建并执行 LangGraph 工作流。
        workflow = build_agent_workflow(
            classify_and_plan=classify_and_plan,
            validate_ticket_context=validate_ticket_context,
            prepare_execution=prepare_execution,
            direct_response=direct_response,
            knowledge_answer=knowledge_answer,
            execute_tools=execute_tools,
        )

        workflow_result = workflow.invoke(
            {
                "message": request.message,
                "history": history,
                "llm_service": llm_service,
                "sources": [],
            }
        )

        answer = workflow_result["answer"]
        transcript = workflow_result["transcript"]
        sources = workflow_result.get("sources", [])

        # 5. 保存本轮用户消息、assistant 消息和工具结果。
        for item in transcript:
            role = item["role"]

            if role == "user":
                message_service.add_message(
                    conversation_id=conversation.id,
                    user_id=current_user.id,
                    role="user",
                    content=item.get("content"),
                    commit=False,
                )

            elif role == "assistant":
                message_service.add_message(
                    conversation_id=conversation.id,
                    user_id=current_user.id,
                    role="assistant",
                    content=item.get("content"),
                    tool_calls=item.get("tool_calls"),
                    commit=False,
                )

            elif role == "tool":
                message_service.add_message(
                    conversation_id=conversation.id,
                    user_id=current_user.id,
                    role="tool",
                    content=item.get("content"),
                    tool_call_id=item.get("tool_call_id"),
                    name=item.get("name"),
                    commit=False,
                )

        # 6. 统一提交本轮对话数据。
        db.commit()

        return AgentChatResponse(
            reply=answer,
            conversation_id=conversation.id,
            sources=sources,
        )

    except APIError as exc:
        db.rollback()
        upstream_status = upstream_http_status(exc)
        detail = (
            "AI \u670d\u52a1\u6682\u65f6\u4e0d\u53ef\u7528\uff0c\u8bf7\u7a0d\u540e\u91cd\u8bd5\u3002"
            if upstream_status == 503
            else "AI \u670d\u52a1\u8c03\u7528\u5931\u8d25\uff0c\u8bf7\u7a0d\u540e\u91cd\u8bd5\u3002"
        )
        raise HTTPException(
            status_code=upstream_status,
            detail=detail,
        ) from exc

    except LookupError:
        db.rollback()
        raise HTTPException(
            status_code=404,
            detail="对话不存在或无权访问",
        )
