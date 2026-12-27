from sqlalchemy.orm import Session

from app.core.security import (
    create_access_token,
    verify_password,
)
from app.repositories.user_repository import UserRepository


class AuthService:

    def __init__(self, db: Session):
        self.user_repository = UserRepository(db)

    def login(self, username: str, password: str) -> dict | None:
        # 1. 根据用户名查询用户
        user = self.user_repository.get_by_username(username)

        # 2. 用户不存在，登录失败
        if user is None:
            return None

        # 3. 检查密码哈希是否存在
        if not user.hashed_password:
            return None

        # 4. 验证用户输入的密码
        if not verify_password(password, user.hashed_password):
            return None

        # 5. 登录成功，签发 JWT
        access_token = create_access_token(
            data={"sub": str(user.id)}
        )

        return {
            "access_token": access_token,
            "token_type": "bearer"
        }