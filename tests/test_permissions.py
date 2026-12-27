
from app.core.security import create_access_token


def test_customer_cannot_access_admin_check(
    client,
    user_factory,
):
    # 创建普通用户
    user = user_factory(role="customer")

    # 生成普通用户 Token
    token = create_access_token(
        data={"sub": str(user.id)}
    )

    # 访问管理员接口
    response = client.get(
        "/api/v1/users/admin-check",
        headers={
            "Authorization": f"Bearer {token}"
        },
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "权限不足"


def test_admin_can_access_admin_check(
    client,
    user_factory,
):
    # 创建管理员用户
    user = user_factory(role="admin")

    # 生成管理员 Token
    token = create_access_token(
        data={"sub": str(user.id)}
    )

    # 访问管理员接口
    response = client.get(
        "/api/v1/users/admin-check",
        headers={
            "Authorization": f"Bearer {token}"
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["message"] == "管理员权限验证成功"
    assert data["username"] == user.username
    assert data["role"] == "admin"


def test_invalid_token_cannot_access_admin_check(client):
    response = client.get(
        "/api/v1/users/admin-check",
        headers={
            "Authorization": "Bearer this-is-an-invalid-token"
        },
    )

    assert response.status_code == 401


def test_no_token_cannot_access_admin_check(client):
    response = client.get(
        "/api/v1/users/admin-check"
    )

    assert response.status_code == 401
