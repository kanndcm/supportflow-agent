from typing import Literal

from pydantic import BaseModel, Field


class TicketCreate(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1)
    priority: Literal["low", "normal", "high"] = "normal"
