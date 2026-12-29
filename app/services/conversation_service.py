
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.models.conversation import Conversation


class ConversationService:
    def __init__(self, db: Session):
        self.db = db

    def create_conversation(
            self,
            user_id: int,
            title: str = "新对话",
            commit: bool = True,
    ) -> Conversation:
        """为指定用户创建新对话。"""

        title = (title or "").strip() or "新对话"

        conversation = Conversation(
            user_id=user_id,
            title=title[:200],
        )

        self.db.add(conversation)
        self.db.flush()

        if commit:
            self.db.commit()
            self.db.refresh(conversation)

        return conversation
    def get_conversation(
        self,
        conversation_id: int,
        user_id: int,
    ) -> Conversation:
        """查询用户自己的对话，不允许访问其他用户的对话。"""
        conversation = (
            self.db.query(Conversation)
            .filter(
                Conversation.id == conversation_id,
                Conversation.user_id == user_id,
            )
            .first()
        )

        if conversation is None:
            raise LookupError("对话不存在或无权访问")

        return conversation

    def list_conversations(
        self,
        user_id: int,
        skip: int = 0,
        limit: int = 20,
    ) -> list[Conversation]:
        """获取当前用户的对话列表。"""
        if skip < 0:
            raise ValueError("skip 不能小于 0")

        if limit < 1 or limit > 100:
            raise ValueError("limit 必须在 1 到 100 之间")

        return (
            self.db.query(Conversation)
            .filter(Conversation.user_id == user_id)
            .order_by(
                desc(Conversation.updated_at),
                desc(Conversation.id),
            )
            .offset(skip)
            .limit(limit)
            .all()
        )

    def update_title(
        self,
        conversation_id: int,
        user_id: int,
        title: str,
    ) -> Conversation:
        """更新对话标题。"""
        title = title.strip()

        if not title:
            raise ValueError("对话标题不能为空")

        if len(title) > 200:
            raise ValueError("对话标题不能超过 200 个字符")

        conversation = self.get_conversation(
            conversation_id=conversation_id,
            user_id=user_id,
        )

        conversation.title = title

        self.db.commit()
        self.db.refresh(conversation)

        return conversation
