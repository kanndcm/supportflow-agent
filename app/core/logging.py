import json
import logging
import sys
from contextvars import ContextVar
from datetime import datetime, timezone

request_id_context: ContextVar[str] = ContextVar(
    "request_id",
    default="-",
)


class RequestContextFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if not hasattr(record, "request_id"):
            record.request_id = request_id_context.get()
        return True


class JSONFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        data = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": getattr(record, "request_id", "-"),
        }

        for field in (
            "method",
            "path",
            "status_code",
            "duration_ms",
            "workflow_node",
            "outcome",
        ):
            value = getattr(record, field, None)
            if value is not None:
                data[field] = value

        if record.exc_info:
            data["exception"] = self.formatException(record.exc_info)

        return json.dumps(data, ensure_ascii=False)


def configure_logging() -> None:
    root_logger = logging.getLogger()

    if not getattr(root_logger, "_supportflow_configured", False):
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(JSONFormatter())
        handler.addFilter(RequestContextFilter())

        root_logger.addHandler(handler)
        root_logger.setLevel(logging.INFO)
        root_logger._supportflow_configured = True

    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
