from pydantic import BaseModel


class OrderResponse(BaseModel):
    order_id: int
    status: str
    message: str
