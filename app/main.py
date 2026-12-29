from fastapi import FastAPI

from app.core.config import settings
from app.api.users import router as user_router
from app.api.auth import router as auth_router
from app.api.tickets import router as ticket_router
from app.api.agent import router as agent_router
from app.api.agent_tool_logs import router as agent_tool_logs_router
from app.api.knowledge_documents import router as knowledge_documents_router


app = FastAPI(
    title=settings.APP_NAME,
    description="Enterprise AI Customer Support System",
    version=settings.APP_VERSION,
    debug=settings.DEBUG,
)

app.include_router(user_router)
app.include_router(auth_router)
app.include_router(ticket_router)
app.include_router(agent_router)
app.include_router(agent_tool_logs_router)
app.include_router(knowledge_documents_router)


@app.get("/health")
def health_check():
    return {"status": "ok", "project": "SupportFlow Agent"}
