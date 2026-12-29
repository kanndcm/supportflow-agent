
import json
from typing import Any

from app.core.config import settings
from app.schemas.agent import AgentTaskPlan
from app.services.llm_service import prepare_history


class AgentTaskPlanner:
    """负责识别用户请求并生成可执行的任务计划。"""

    def __init__(self, llm_service: Any):
        self.client = llm_service.client

    def plan_task(
        self,
        message: str,
        history: list[dict[str, Any]] | None = None,
    ) -> AgentTaskPlan:
        messages: list[dict[str, Any]] = [
            {
                "role": "system",
                "content": """
你是 SupportFlow AI 的任务规划模块。

结合用户当前消息和对话历史生成结构化任务计划。
只返回合法 JSON，不要使用 Markdown 代码块。

JSON 字段：
{
    "task_type": "knowledge_question",
    "ticket_id": null,
    "needs_clarification": false,
    "clarification_question": null,
    "supported": true,
    "steps": ["由服务端检索知识库，再根据检索结果生成回答"],
    "reply": ""
}

task_type 只能选择：
- query_ticket：查询工单详情
- query_ticket_comments：查询工单评论
- update_ticket_status：修改工单状态
- human_support：转接人工客服
- knowledge_question：产品使用或知识问题
- other：其他请求

当前系统支持：
- query_ticket：查询工单详情
- query_ticket_comments：查询工单评论
- knowledge_question：通过服务端知识库检索回答

当前系统不支持：
- 修改工单状态
- 转接人工客服

规则：

1. 优先从当前消息提取工单 ID。
2. 当前消息没有工单 ID 时，可以从对话历史提取明确的工单 ID。
3. 不允许猜测或编造工单 ID。
4. 查询工单或评论时缺少 ID，必须设置 needs_clarification=true，
   并询问用户工单编号。
5. 修改工单状态、转接人工客服必须设置 supported=false。
6. 知识库问题选择 knowledge_question，设置 supported=true，
   不需要工单编号。
7. 知识库问题由服务端执行检索，模型不得声称已经检索或编造检索结果。
8. 不得声称已经执行不支持的操作。
9. 用户之前说“查询工单 15”，随后说“那它的评论呢”，
   应识别为查询工单 15 的评论。
10. 如果历史中没有明确工单编号，不得猜测。
11. 查询工单的 steps 应包含调用 get_ticket。
12. 查询评论的 steps 应包含调用 get_ticket_comments。
13. 需要追问时，steps 应包含向用户询问工单编号。
14. 不支持的任务，reply 应明确告知用户当前不支持该操作。
15. reply 使用自然、简洁的中文。
""",
            }
        ]

        relevant_history = prepare_history(history, limit=8)

        messages.extend(
            item
            for item in relevant_history
            if item["role"] in {"user", "assistant"}
            and item.get("content")
        )

        messages.append(
            {
                "role": "user",
                "content": message,
            }
        )

        response = self.client.chat.completions.create(
            model=settings.DEEPSEEK_MODEL,
            messages=messages,
            response_format={"type": "json_object"},
            extra_body={
                "thinking": {
                    "type": "disabled"
                }
            },
            timeout=30.0,
        )

        if not response.choices:
            raise RuntimeError("DeepSeek 返回了空任务规划响应")

        content = response.choices[0].message.content

        if not content:
            raise RuntimeError("DeepSeek 没有返回任务规划结果")

        result = json.loads(content)
        plan = AgentTaskPlan.model_validate(result)

        # 服务端强制限制：不允许模型自行开放不支持的功能。
        unsupported_tasks = {
            "update_ticket_status",
            "human_support",
        }

        if plan.task_type in unsupported_tasks:
            plan.supported = False
            plan.needs_clarification = False
            plan.clarification_question = None

            if plan.task_type == "update_ticket_status":
                plan.reply = (
                    "当前系统暂不支持修改工单状态，"
                    "但可以帮你查询工单信息。"
                )
            else:
                plan.reply = (
                    "当前系统暂未接入人工客服转接功能。"
                )

            plan.steps = ["向用户说明当前系统不支持该操作"]

        # 知识库任务由服务端专用 RAG 流程执行，
        # 不允许模型通过任务计划自行决定工具或检索参数。
        elif plan.task_type == "knowledge_question":
            plan.supported = True
            plan.needs_clarification = False
            plan.clarification_question = None
            plan.ticket_id = None
            plan.steps = [
                "由服务端检索已发布的知识库内容",
                "根据检索结果生成有来源依据的回答",
            ]
            plan.reply = ""

        # 服务端强制限制：查询工单或评论必须有明确的工单 ID。
        query_tasks = {
            "query_ticket",
            "query_ticket_comments",
        }

        if (
            plan.task_type in query_tasks
            and plan.ticket_id is None
        ):
            plan.supported = True
            plan.needs_clarification = True
            plan.clarification_question = (
                "请提供需要查询的工单编号。"
            )
            plan.reply = (
                "可以，请告诉我工单编号，我再帮你查询。"
            )
            plan.steps = ["向用户询问缺少的工单编号"]

        return plan
