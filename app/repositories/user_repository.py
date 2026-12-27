from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User

from pydantic import BaseModel, ConfigDict, Field

class UserRepository:

    def __init__(self, db: Session):
        self.db = db

    def create(self, user: User) -> User:
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def get_by_username(self, username: str) -> User | None:
        statement = select(User).where(
            User.username == username
        )

        result = self.db.execute(statement)

        return result.scalar_one_or_none()

    def get_by_id(self, user_id: int) -> User | None:
        statement = select(User).where(
            User.id == user_id
        )

        result = self.db.execute(statement)

        return result.scalar_one_or_none()
    def update(self, user: User) -> User:
        self.db.commit()
        self.db.refresh(user)
        return user

    def get_by_email(self, email: str) -> User | None:
        statement = select(User).where(
            User.email == email
        )

        result = self.db.execute(statement)

        return result.scalar_one_or_none()

    def delete(self, user: User) -> None:
        self.db.delete(user)
        self.db.commit()


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: str = Field(max_length=100)


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    role: str

    model_config = ConfigDict(from_attributes=True)