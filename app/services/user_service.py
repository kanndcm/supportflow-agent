from app.core.security import hash_password
from app.models.user import User
from app.repositories.user_repository import UserRepository


class UserService:

    def __init__(self, db):
        self.user_repository = UserRepository(db)

    def register_user(
        self,
        username: str,
        email: str,
        password: str,
        phone: str | None = None,
    ) -> User:

        existing_user = self.user_repository.get_by_username(username)

        if existing_user:
            raise ValueError("用户名已经存在")

        existing_email = self.user_repository.get_by_email(email)

        if existing_email:
            raise ValueError("邮箱已经注册")

        user = User(
            username=username,
            email=email,
            hashed_password=hash_password(password),
            role="customer",
            phone=phone,
        )

        return self.user_repository.create(user)

    def list_users(self, skip: int = 0, limit: int = 50) -> list[User]:
        return self.user_repository.list_users(skip=skip, limit=limit)

    def update_user_role(self, user_id: int, role: str) -> User:
        user = self.user_repository.get_by_id(user_id)

        if user is None:
            raise LookupError("用户不存在")

        user.role = role
        return self.user_repository.update(user)
