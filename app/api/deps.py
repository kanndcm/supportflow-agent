
from collections.abc import Generator

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.database import SessionLocal
from app.repositories.user_repository import UserRepository
from collections.abc import Generator
import jwt
from fastapi import Depends, HTTPException, status

# =========================
# 数据库依赖
# =========================

def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


# =========================
# JWT 身份认证依赖
# =========================

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db)
):
    # 1. 检查是否携带 Bearer Token
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="未提供身份认证 Token",
            headers={"WWW-Authenticate": "Bearer"}
        )

    token = credentials.credentials

    # 2. 验证 Token
    try:
        payload = decode_access_token(token)
    except (jwt.InvalidTokenError, KeyError, TypeError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="无效或已过期的 Token",
            headers={"WWW-Authenticate": "Bearer"}
        )

    # 3. 获取用户 ID
    user_id = payload.get("sub")

    if not isinstance(user_id, str) or not user_id.isdigit():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token 中的用户身份无效",
            headers={"WWW-Authenticate": "Bearer"}
        )

    # 4. 根据 ID 查询数据库
    user_repository = UserRepository(db)
    user = user_repository.get_by_id(int(user_id))

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户不存在",
            headers={"WWW-Authenticate": "Bearer"}
        )

    # 5. 返回当前用户
    return user
def require_roles(*allowed_roles: str):
    def role_checker(
        current_user=Depends(get_current_user)
    ):
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="权限不足"
            )

        return current_user

    return role_checker