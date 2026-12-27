
import uuid

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.api.deps import get_db
from app.db.database import SessionLocal
from app.services.user_service import UserService


TEST_PASSWORD = "TestPassword123!"


@pytest.fixture
def db_session():
    """创建测试数据库会话。"""
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def client():
    """创建测试 HTTP 客户端。"""

    def override_get_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)


@pytest.fixture
def user_factory(db_session):
    """创建不同角色的测试用户，并在测试结束后清理。"""

    created_users = []

    def create_user(role="customer"):
        username = f"test_{uuid.uuid4().hex[:10]}"
        email = f"{username}@example.com"

        service = UserService(db_session)

        user = service.register_user(
            username=username,
            email=email,
            password=TEST_PASSWORD,
            phone="13800138000",
        )

        if role != "customer":
            user.role = role
            db_session.commit()
            db_session.refresh(user)

        created_users.append(user)

        return user

    yield create_user

    for user in created_users:
        db_session.delete(user)

    db_session.commit()
