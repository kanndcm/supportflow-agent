import uuid
import pytest

from app.db.database import SessionLocal
from app.services.user_service import UserService

from app.core.security import verify_password
def test_register_user():
    db = SessionLocal()
    user = None

    username = f"lisi_{uuid.uuid4().hex[:8]}"
    email = f"{username}@example.com"

    try:
        service = UserService(db)

        user = service.register_user(
            username=username,
            email=email,
            password="TestPassword123!",
            phone = "13800138000"
        )
        assert user.hashed_password is not None

        assert verify_password(
            "TestPassword123!",
            user.hashed_password
        )
        assert user.username == username
        assert user.email == email
        assert user.role == "customer"

        with pytest.raises(ValueError):
            service.register_user(
                username=username,
                email=email,
                password="TestPassword123!"
            )

    finally:
        if user is not None:
            db.delete(user)
            db.commit()

        db.close()