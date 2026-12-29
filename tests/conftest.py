import uuid

import app.models
import pytest
from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_db, get_log_db
from app.db.database import Base
from app.main import app
from app.models.user import User
from app.services.user_service import UserService


TEST_PASSWORD = "TestPassword123!"


@pytest.fixture
def test_engine():
    """为每个测试创建独立的 SQLite 内存数据库。"""

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)

    yield engine

    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def db_session(test_engine):
    """提供测试数据库 Session。"""

    TestingSessionLocal = sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False,
    )

    db = TestingSessionLocal()

    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def client(test_engine):
    """提供使用 SQLite 测试数据库的 HTTP 客户端。"""

    TestingSessionLocal = sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False,
    )

    def override_get_db():
        db = TestingSessionLocal()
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
    """创建自动化测试用户。"""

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

        return user

    return create_user


def override_get_log_db(db=Depends(get_db)):
    yield db


app.dependency_overrides[get_log_db] = override_get_log_db
