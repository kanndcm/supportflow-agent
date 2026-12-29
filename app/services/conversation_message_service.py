
from typing import Any

from sqlalchemy import desc, func
from sqlalchemy.orm import Session

from app.models.conversation_message import ConversationMessage
from app.services.conversation_service import ConversationService


class ConversationMessageService:
    ALLOWED_ROLES = {"user", "assistant", "tool"}

    def __init__(self, db: Session):
        self.db = db
        self.conversation_service = ConversationService(db)

    def add_message(
        self,
        conversation_id: int,
        user_id: int,
        role: str,
        content: str | None = None,
        tool_calls: list[dict[str, Any]] | None = None,
        tool_call_id: str | None = None,
        name: str | None = None,
        commit: bool = True,
    ) -> ConversationMessage:
        """保存一条对话消息。"""

        if role not in self.ALLOWED_ROLES:
            raise ValueError("不支持的消息角色")

        if role == "tool" and not tool_call_id:
            raise ValueError("工具消息必须提供 tool_call_id")

        if tool_calls is not None and role != "assistant":
            raise ValueError("只有 assistant 消息可以包含 tool_calls")

        if content is None and not tool_calls:
            raise ValueError("消息内容和工具调用不能同时为空")

        if tool_calls is not None and not isinstance(tool_calls, list):
            raise ValueError("tool_calls 必须是列表")

        conversation = self.conversation_service.get_conversation(
            conversation_id=conversation_id,
            user_id=user_id,
        )

        message = ConversationMessage(
            conversation_id=conversation.id,
            role=role,
            content=content,
            tool_calls=tool_calls,
            tool_call_id=tool_call_id,
            name=name,
        )

        self.db.add(message)

        conversation.updated_at = func.now()

        # flush 先将数据写入当前事务，但不立即提交。
        self.db.flush()

        if commit:
            self.db.commit()
            self.db.refresh(message)

        return message

    MAX_HISTORY_MESSAGES = 40

    def get_messages(
            self,
            conversation_id: int,
            user_id: int,
    ) -> list[ConversationMessage]:
        """获取最近的对话消息，按时间正序排列，最多返回40条。"""

        self.conversation_service.get_conversation(
            conversation_id=conversation_id,
            user_id=user_id,
        )

        messages = (
            self.db.query(ConversationMessage)
            .filter(
                ConversationMessage.conversation_id == conversation_id
            )
            .order_by(
                desc(ConversationMessage.created_at),
                desc(ConversationMessage.id),
            )
            .limit(self.MAX_HISTORY_MESSAGES)
            .all()
        )

        return list(reversed(messages))

    def get_recent_messages(
        self,
        conversation_id: int,
        user_id: int,
        limit: int = 20,
    ) -> list[ConversationMessage]:
        """获取最近的 N 条消息，最终仍按时间正序返回。"""

        if limit < 1 or limit > 200:
            raise ValueError("limit 必须在 1 到 200 之间")

        self.conversation_service.get_conversation(
            conversation_id=conversation_id,
            user_id=user_id,
        )

        messages = (
            self.db.query(ConversationMessage)
            .filter(
                ConversationMessage.conversation_id == conversation_id
            )
            .order_by(
                desc(ConversationMessage.created_at),
                desc(ConversationMessage.id),
            )
            .limit(limit)
            .all()
        )

        return list(reversed(messages))
