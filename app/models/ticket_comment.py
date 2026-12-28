
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class TicketComment(Base):
    __tablename__ = "ticket_comments"

    # 评论唯一编号
    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    # 评论所属工单 ID
    ticket_id: Mapped[int] = mapped_column(
        ForeignKey("tickets.id"),
        nullable=False,
        index=True
    )

    # 发布评论的用户 ID
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    # 评论正文
    content: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    # 评论创建时间
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
