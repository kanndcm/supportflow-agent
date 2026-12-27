
from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from app.core.config import settings


# =========================
# 密码安全：Argon2
# =========================

password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """
    将明文密码转换为安全哈希。
    """
    return password_hash.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:
    """
    验证用户输入的密码是否正确。
    """
    return password_hash.verify(
        plain_password,
        hashed_password
    )


# =========================
# Token 安全：JWT
# =========================

def create_access_token(
    data: dict,
    expires_delta: timedelta | None = None
) -> str:
    """
    创建 JWT Access Token。
    """
    to_encode = data.copy()

    if expires_delta is None:
        expires_delta = timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )

    now = datetime.now(timezone.utc)
    expire = now + expires_delta

    to_encode.update({
        "iat": now,
        "exp": expire
    })

    encoded_jwt = jwt.encode(
        to_encode,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM
    )

    return encoded_jwt


def decode_access_token(token: str) -> dict:
    """
    验证 JWT 签名和有效期，并返回 Token 中的数据。
    验证失败时，PyJWT 会抛出异常。
    """
    payload = jwt.decode(
        token,
        settings.SECRET_KEY,
        algorithms=[settings.ALGORITHM]
    )

    return payload
