
from datetime import datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class AgentToolLog(Base):
    __tablename__ = "agent_tool_logs"

    id: Mapped[int] = mapped_column(
        primary_key=True,
    )

    # 发起工具调用的用户；用户删除后保留日志
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # 工具名称
    tool_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
    )

    # 工具调用参数
    arguments: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        nullable=False,
    )

    # 是否执行成功
    success: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
    )

    # 工具执行结果
    result: Mapped[dict[str, Any] | None] = mapped_column(
        JSON,
        nullable=True,
    )

    # 执行失败时的错误信息
    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # 执行耗时，单位毫秒
    duration_ms: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    # 日志创建时间
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )
