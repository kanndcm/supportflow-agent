import logging
import re
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.core.logging import request_id_context

logger = logging.getLogger(__name__)

REQUEST_ID_PATTERN = re.compile(r"^[a-zA-Z0-9._-]{1,64}$")


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        supplied_request_id = request.headers.get("X-Request-ID", "")

        if REQUEST_ID_PATTERN.fullmatch(supplied_request_id):
            request_id = supplied_request_id
        else:
            request_id = str(uuid.uuid4())

        context_token = request_id_context.set(request_id)
        started_at = time.perf_counter()
        status_code = 500
        outcome = "error"

        try:
            response = await call_next(request)
            status_code = response.status_code
            response.headers["X-Request-ID"] = request_id
            outcome = "success" if status_code < 500 else "error"
            return response
        finally:
            duration_ms = round(
                (time.perf_counter() - started_at) * 1000,
                2,
            )

            logger.info(
                "HTTP request completed",
                extra={
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": status_code,
                    "duration_ms": duration_ms,
                    "outcome": outcome,
                    "request_id": request_id,
                },
            )

            request_id_context.reset(context_token)
