from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class AgentToolLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int | None
    tool_name: str
    arguments: dict[str, Any]
    success: bool
    result: dict[str, Any] | None
    error_message: str | None
    duration_ms: int
    created_at: datetime