
from app.core.security import verify_password

from tests.conftest import TEST_PASSWORD


def test_login_success(client, user_factory):
    # 创建测试用户
    user = user_factory()

    # 发送登录请求
    response = client.post(
        "/api/v1/auth/login",
        json={
            "username": user.username,
            "password": TEST_PASSWORD,
        },
    )

    # 验证登录成功
    assert response.status_code == 200

    data = response.json()

    assert "access_token" in data
    assert data["token_type"] == "bearer"

    # 使用登录返回的 Token 获取当前用户
    token = data["access_token"]

    me_response = client.get(
        "/api/v1/users/me",
        headers={
            "Authorization": f"Bearer {token}"
        },
    )

    assert me_response.status_code == 200
    assert me_response.json()["username"] == user.username


def test_login_wrong_password(client, user_factory):
    user = user_factory()

    response = client.post(
        "/api/v1/auth/login",
        json={
            "username": user.username,
            "password": "WrongPassword123!",
        },
    )

    assert response.status_code == 401


def test_get_me_without_token(client):
    response = client.get("/api/v1/users/me")

    assert response.status_code == 401


def test_get_me_with_invalid_token(client):
    response = client.get(
        "/api/v1/users/me",
        headers={
            "Authorization": "Bearer this-is-an-invalid-token"
        },
    )

    assert response.status_code == 401
