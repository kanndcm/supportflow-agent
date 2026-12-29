from tests.conftest import TEST_PASSWORD


def get_token(client, user):
    response = client.post(
        "/api/v1/auth/login",
        json={
            "username": user.username,
            "password": TEST_PASSWORD,
        },
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


def test_admin_can_list_users(client, user_factory):
    admin = user_factory(role="admin")
    customer = user_factory()

    token = get_token(client, admin)

    response = client.get(
        "/api/v1/users/?skip=0&limit=50",
        headers=auth_headers(token),
    )

    assert response.status_code == 200

    user_ids = [item["id"] for item in response.json()]
    assert admin.id in user_ids
    assert customer.id in user_ids


def test_customer_cannot_list_users(client, user_factory):
    customer = user_factory()
    token = get_token(client, customer)

    response = client.get(
        "/api/v1/users/",
        headers=auth_headers(token),
    )

    assert response.status_code == 403


def test_unauthenticated_cannot_list_users(client):
    response = client.get("/api/v1/users/")
    assert response.status_code == 401


def test_admin_can_update_user_role(client, user_factory):
    admin = user_factory(role="admin")
    customer = user_factory()

    token = get_token(client, admin)

    response = client.patch(
        f"/api/v1/users/{customer.id}/role",
        json={"role": "agent"},
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert response.json()["role"] == "agent"


def test_admin_can_promote_customer_to_admin(client, user_factory):
    admin = user_factory(role="admin")
    customer = user_factory()

    token = get_token(client, admin)

    response = client.patch(
        f"/api/v1/users/{customer.id}/role",
        json={"role": "admin"},
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert response.json()["role"] == "admin"


def test_customer_cannot_update_user_role(client, user_factory):
    customer = user_factory()
    another_user = user_factory()

    token = get_token(client, customer)

    response = client.patch(
        f"/api/v1/users/{another_user.id}/role",
        json={"role": "agent"},
        headers=auth_headers(token),
    )

    assert response.status_code == 403


def test_admin_cannot_demote_self(client, user_factory):
    admin = user_factory(role="admin")
    token = get_token(client, admin)

    response = client.patch(
        f"/api/v1/users/{admin.id}/role",
        json={"role": "customer"},
        headers=auth_headers(token),
    )

    assert response.status_code == 400


def test_update_nonexistent_user_role(client, user_factory):
    admin = user_factory(role="admin")
    token = get_token(client, admin)

    response = client.patch(
        "/api/v1/users/999999/role",
        json={"role": "agent"},
        headers=auth_headers(token),
    )

    assert response.status_code == 404


def test_update_user_role_rejects_invalid_role(client, user_factory):
    admin = user_factory(role="admin")
    customer = user_factory()
    token = get_token(client, admin)

    response = client.patch(
        f"/api/v1/users/{customer.id}/role",
        json={"role": "superuser"},
        headers=auth_headers(token),
    )

    assert response.status_code == 422


def test_admin_user_list_pagination(client, user_factory):
    admin = user_factory(role="admin")
    user_factory()
    user_factory()

    token = get_token(client, admin)

    response = client.get(
        "/api/v1/users/?skip=0&limit=2",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert len(response.json()) == 2
