from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_roles
from app.models.user import User
from app.schemas.agent_tool_log import AgentToolLogResponse
from app.services.agent_tool_log_service import AgentToolLogService


router = APIRouter(
    prefix="/api/v1/agent/tool-logs",
    tags=["Agent Tool Logs"],
)


@router.get(
    "",
    response_model=list[AgentToolLogResponse],
)
def get_agent_tool_logs(
    tool_name: Annotated[
        str | None,
        Query(min_length=1, max_length=100),
    ] = None,
    success: bool | None = None,
    limit: Annotated[
        int,
        Query(ge=1, le=200),
    ] = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    """
    查询 Agent 工具调用日志。

    仅管理员可以查询。
    """
    log_service = AgentToolLogService(db)

    return log_service.get_logs(
        tool_name=tool_name,
        success=success,
        limit=limit,
    )