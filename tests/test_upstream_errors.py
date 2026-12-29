import httpx
from openai import (
    APIConnectionError,
    APIError,
    APIStatusError,
    APITimeoutError,
    RateLimitError,
)

from app.services.upstream_errors import upstream_http_status


def make_request():
    return httpx.Request(
        "POST",
        "https://api.example.com/v1/test",
    )


def test_timeout_maps_to_503():
    error = APITimeoutError(request=make_request())
    assert upstream_http_status(error) == 503


def test_connection_error_maps_to_503():
    error = APIConnectionError(request=make_request())
    assert upstream_http_status(error) == 503


def test_rate_limit_maps_to_503():
    request = make_request()
    response = httpx.Response(429, request=request)
    error = RateLimitError(
        "Rate limited",
        response=response,
        body=None,
    )
    assert upstream_http_status(error) == 503


def test_upstream_server_error_maps_to_502():
    request = make_request()
    response = httpx.Response(500, request=request)
    error = APIStatusError(
        "Upstream server error",
        response=response,
        body=None,
    )
    assert upstream_http_status(error) == 502


def test_generic_api_error_maps_to_502():
    error = APIError(
        "Upstream API error",
        request=make_request(),
        body=None,
    )
    assert upstream_http_status(error) == 502
