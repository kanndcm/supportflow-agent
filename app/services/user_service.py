from sqlalchemy.orm import Session

from app.models.user import User
from app.repositories.user_repository import UserRepository

from app.core.security import hash_password
class UserService:

    def __init__(self, db: Session):
        self.user_repository = UserRepository(db)

    def register_user(
            self,
            username: str,
            email: str,
            password: str,
            phone: str | None = None,
    ) -> User:

        existing_user = self.user_repository.get_by_username(
            username
        )

        if existing_user:
            raise ValueError("用户名已经存在")

        existing_email = self.user_repository.get_by_email(
            email
        )

        if existing_email:
            raise ValueError("邮箱已经注册")

        hashed_password = hash_password(password)

        user = User(
            username=username,
            email=email,
            hashed_password=hashed_password,
            role="customer",
            phone=phone

        )

        return self.user_repository.create(user)