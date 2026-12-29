from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class AgentIntent(BaseModel):
    intent: Literal[
        "query_ticket",
        "update_ticket",
        "human_support",
        "knowledge_question",
        "other",
    ] = Field(description="用户当前请求的意图")

    confidence: float = Field(
        ge=0,
        le=1,
        description="模型对意图判断的置信度，范围为 0 到 1",
    )

    reply: str = Field(
        min_length=1,
        description="面向用户的中文回复",
    )


class AgentTaskPlan(BaseModel):
    """Agent 对用户当前请求生成的任务计划。"""

    task_type: Literal[
        "query_ticket",
        "query_ticket_comments",
        "update_ticket_status",
        "human_support",
        "knowledge_question",
        "other",
    ] = Field(description="识别出的具体任务类型")

    ticket_id: int | None = Field(
        default=None,
        gt=0,
        description="从当前消息或对话历史中识别出的工单 ID",
    )

    needs_clarification: bool = Field(
        description="执行任务前是否需要向用户补充询问",
    )

    clarification_question: str | None = Field(
        default=None,
        description="需要补充信息时，向用户提出的问题",
    )

    supported: bool = Field(
        description="当前系统是否支持完成该任务",
    )

    steps: list[str] = Field(
        default_factory=list,
        description="完成任务所需的执行步骤",
    )

    reply: str = Field(
        default="",
        description="需要追问或当前不支持任务时，直接返回给用户的回复",
    )


class GetTicketArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ticket_id: int = Field(gt=0, description="工单 ID")


class GetTicketCommentsArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ticket_id: int = Field(gt=0, description="工单 ID")


class UpdateTicketStatusArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ticket_id: int = Field(gt=0, description="工单 ID")

    status: Literal[
        "open",
        "in_progress",
        "resolved",
        "closed",
    ] = Field(description="要更新到的工单状态")


class AgentChatRequest(BaseModel):
    message: str = Field(
        min_length=1,
        max_length=4000,
        description="用户发送给 Agent 的消息",
    )

    conversation_id: int | None = Field(
        default=None,
        gt=0,
        description="已有对话 ID，不传则自动创建新对话",
    )


class KnowledgeSource(BaseModel):
    """由服务端根据实际检索结果生成的知识来源。"""

    document_id: int
    chunk_id: int
    title: str
    source_name: str | None = None
    chunk_index: int
    similarity: float = Field(ge=-1, le=1)


class AgentChatResponse(BaseModel):
    reply: str = Field(description="Agent 返回给用户的答复")

    conversation_id: int = Field(
        description="当前对话 ID",
    )

    sources: list[KnowledgeSource] = Field(
        default_factory=list,
        description="知识库回答使用的来源；非知识库回答为空列表",
    )
