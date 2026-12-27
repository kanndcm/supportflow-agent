
import uuid

import pytest

from app.services.user_service import UserService
from app.core.security import verify_password


def test_register_user(db_session):
    username = f"lisi_{uuid.uuid4().hex[:8]}"
    email = f"{username}@example.com"

    service = UserService(db_session)

    user = service.register_user(
        username=username,
        email=email,
        password="TestPassword123!",
        phone="13800138000",
    )

    assert user.hashed_password is not None

    assert verify_password(
        "TestPassword123!",
        user.hashed_password,
    )

    assert user.username == username
    assert user.email == email
    assert user.role == "customer"

    # 验证重复注册会被拒绝
    with pytest.raises(ValueError):
        service.register_user(
            username=username,
            email=email,
            password="TestPassword123!",
        )
