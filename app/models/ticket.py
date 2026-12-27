
from datetime import datetime

from sqlalchemy import String, Text, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class Ticket(Base):
    __tablename__ = "tickets"

    # 工单唯一编号
    id: Mapped[int] = mapped_column(
        primary_key=True,
    )

    # 工单标题
    title: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    # 工单详细描述
    description: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    # 工单优先级
    priority: Mapped[str] = mapped_column(
        String(20),
        default="normal",
        nullable=False
    )

    # 工单状态
    status: Mapped[str] = mapped_column(
        String(20),
        default="open",
        nullable=False
    )

    # 创建工单的用户 ID
    customer_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    # 负责处理工单的客服 ID，可以为空
    assigned_to_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"),
        nullable=True
    )

    # 工单创建时间
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    # 工单更新时间
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )
