import logging

from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import settings
from app.core.logging import configure_logging
from app.db.database import engine

from app.api.users import router as user_router
from app.api.auth import router as auth_router
from app.api.tickets import router as ticket_router
from app.api.agent import router as agent_router
from app.api.agent_tool_logs import router as agent_tool_logs_router
from app.api.knowledge_documents import router as knowledge_documents_router
from app.api.conversations import router as conversations_router

from app.middleware.request_logging import RequestLoggingMiddleware


configure_logging()
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.APP_NAME,
    description="Enterprise AI Customer Support System",
    version=settings.APP_VERSION,
    debug=settings.DEBUG,
)

app.add_middleware(RequestLoggingMiddleware)

app.include_router(user_router)
app.include_router(auth_router)
app.include_router(ticket_router)
app.include_router(agent_router)
app.include_router(agent_tool_logs_router)
app.include_router(knowledge_documents_router)
app.include_router(conversations_router)


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "project": "SupportFlow Agent",
    }


@app.get("/health/ready")
def readiness_check():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

    except SQLAlchemyError:
        logger.exception("Database readiness check failed")
        raise HTTPException(
            status_code=503,
            detail="Database is not ready",
        )

    return {
        "status": "ready",
        "database": "connected",
        "project": "SupportFlow Agent",
    }
