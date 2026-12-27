
from datetime import timedelta

import jwt
import pytest

from app.core.security import (
    create_access_token,
    decode_access_token,
)


def test_create_and_decode_access_token():
    token = create_access_token({
        "sub": "1"
    })

    payload = decode_access_token(token)

    assert payload["sub"] == "1"
    assert "exp" in payload
    assert "iat" in payload


def test_expired_access_token():
    token = create_access_token(
        {"sub": "1"},
        expires_delta=timedelta(seconds=-1)
    )

    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(token)


def test_invalid_access_token():
    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token("this-is-not-a-valid-token")
