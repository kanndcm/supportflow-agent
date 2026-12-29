from datetime import datetime
from typing import Any

from sqlalchemy import desc
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.agent_tool_log import AgentToolLog


class AgentToolLogService:
    """负责保存和查询 Agent 工具调用日志。"""

    SENSITIVE_KEYS = {
        "password",
        "hashed_password",
        "token",
        "access_token",
        "refresh_token",
        "api_key",
        "secret",
        "authorization",
        "content",
        "description",
    }

    def __init__(self, db: Session):
        self.db = db

    @classmethod
    def _sanitize_value(cls, value: Any) -> Any:
        """清理敏感字段，并转换为可存入 JSON 的类型。"""

        if value is None or isinstance(value, (bool, int, float)):
            return value

        if isinstance(value, str):
            return value[:500]

        if isinstance(value, datetime):
            return value.isoformat()

        if isinstance(value, dict):
            sanitized = {}

            for key, item in value.items():
                key_name = str(key)

                if key_name.lower() in cls.SENSITIVE_KEYS:
                    sanitized[key_name] = "[REDACTED]"
                else:
                    sanitized[key_name] = cls._sanitize_value(item)

            return sanitized

        if isinstance(value, (list, tuple)):
            return [
                cls._sanitize_value(item)
                for item in value[:100]
            ]

        return str(value)[:500]

    @classmethod
    def _build_result_summary(
        cls,
        response: dict[str, Any],
    ) -> dict[str, Any] | None:
        """生成经过清理的工具执行结果摘要。"""

        data = response.get("data")

        if data is None:
            return None

        if isinstance(data, dict):
            return cls._sanitize_value(data)

        if isinstance(data, list):
            return {"item_count": len(data)}

        return {"value": cls._sanitize_value(data)}

    def record(
        self,
        user_id: int | None,
        tool_name: str,
        arguments: dict[str, Any],
        response: dict[str, Any],
        duration_ms: int,
        commit: bool = False,
    ) -> AgentToolLog:
        """
        记录一次工具调用。

        commit=False：只写入当前事务，交由调用方提交。
        commit=True：立即提交，适用于独立的日志数据库 Session。
        """

        success = response.get("success") is True

        error_message = response.get("error")

        if error_message is not None:
            error_message = str(error_message)[:2000]

        log = AgentToolLog(
            user_id=user_id,
            tool_name=tool_name,
            arguments=self._sanitize_value(arguments),
            success=success,
            result=self._build_result_summary(response),
            error_message=error_message,
            duration_ms=max(0, duration_ms),
        )

        try:
            self.db.add(log)
            self.db.flush()

            if commit:
                self.db.commit()
                self.db.refresh(log)

        except SQLAlchemyError:
            self.db.rollback()
            raise

        return log

    def get_logs(
        self,
        user_id: int | None = None,
        tool_name: str | None = None,
        success: bool | None = None,
        limit: int = 50,
    ) -> list[AgentToolLog]:
        """查询工具调用日志，按创建时间倒序返回。"""

        if limit < 1 or limit > 200:
            raise ValueError("limit 必须在 1 到 200 之间")

        query = self.db.query(AgentToolLog)

        if user_id is not None:
            query = query.filter(
                AgentToolLog.user_id == user_id
            )

        if tool_name is not None:
            query = query.filter(
                AgentToolLog.tool_name == tool_name
            )

        if success is not None:
            query = query.filter(
                AgentToolLog.success == success
            )

        return (
            query
            .order_by(
                desc(AgentToolLog.created_at),
                desc(AgentToolLog.id),
            )
            .limit(limit)
            .all()
        )