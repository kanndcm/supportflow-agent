
from datetime import datetime
from typing import Any

from sqlalchemy import (
    DateTime,
    ForeignKey,
    JSON,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class ConversationMessage(Base):
    __tablename__ = "conversation_messages"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    # 消息所属会话
    conversation_id: Mapped[int] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # 消息角色：user / assistant / tool
    role: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    # 消息文本内容
    # Assistant 发起工具调用时，content 可能为空
    content: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    # 保存 Assistant 发起的工具调用信息
    tool_calls: Mapped[list[dict[str, Any]] | None] = mapped_column(
        JSON,
        nullable=True
    )

    # 工具调用 ID
    tool_call_id: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    # 工具名称
    name: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    # 消息创建时间
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
