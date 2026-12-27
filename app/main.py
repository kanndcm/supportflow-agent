from fastapi import FastAPI, HTTPException

from app.schemas.order import OrderResponse
from app.schemas.ticket import TicketCreate

from app.core.config import settings
from app.api.users import router as user_router
from app.api.auth import router as auth_router

app = FastAPI(
    title=settings.APP_NAME,
    description="Enterprise AI Customer Support System",
    version=settings.APP_VERSION,
    debug=settings.DEBUG

)

app.include_router(user_router)
app.include_router(auth_router)
@app.get("/")
def root():
    return {"message": "Hello World"}

@app.get("/health")
def health_check():
    return {"status": "ok",
            "project" : "SupportFlow Agent"
            }

@app.get("/orders/{order_id}", response_model=OrderResponse)
def get_order(order_id: int):
    if order_id != 10001:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    return {
        "order_id": order_id,
        "status": "shipped",
        "message": "Order found successfully",
        "internal_note": "仅供内部使用"
    }

@app.get("/products")
def get_products(category: str = "all"):
    return {
        "category": category,
        "products": ["Laptop", "Phone", "Tablet"]
    }
@app.post("/tickets")
def create_ticket(ticket: TicketCreate):
    return {
        "message": "Ticket created successfully",
        "ticket": ticket.model_dump()
    }