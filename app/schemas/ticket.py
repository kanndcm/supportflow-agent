from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


# 创建工单时接收的数据
class TicketCreate(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1)
    priority: Literal["low", "normal", "high"] = "normal"


# 返回工单时的数据
class TicketResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    priority: str
    status: str
    customer_id: int
    assigned_to_id: int | None
    created_at: datetime
    updated_at: datetime

# 更新工单状态时接收的数据
class TicketStatusUpdate(BaseModel):
    status: Literal[
        "open",
        "in_progress",
        "resolved",
        "closed"
    ]

class TicketAssign(BaseModel):
    agent_id: int = Field(gt=0)
class TicketCommentCreate(BaseModel):
    content: str = Field(min_length=1, max_length=5000)


class TicketCommentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ticket_id: int
    user_id: int
    content: str
    created_at: datetime