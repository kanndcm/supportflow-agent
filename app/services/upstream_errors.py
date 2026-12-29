from openai import (
    APIConnectionError,
    APIError,
    APITimeoutError,
    RateLimitError,
)


def upstream_http_status(exc: APIError) -> int:
    """将上游 AI 服务异常映射为稳定的 HTTP 状态码。"""

    if isinstance(
        exc,
        (
            APITimeoutError,
            APIConnectionError,
            RateLimitError,
        ),
    ):
        return 503

    return 502
