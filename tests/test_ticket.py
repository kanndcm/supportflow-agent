
from app.core.security import create_access_token


def get_auth_headers(user):
    """根据用户生成 JWT 请求头。"""

    token = create_access_token(
        data={"sub": str(user.id)}
    )

    return {
        "Authorization": f"Bearer {token}"
    }


def create_test_ticket(client, user, title="测试工单"):
    """使用指定用户创建工单。"""

    response = client.post(
        "/api/v1/tickets/",
        headers=get_auth_headers(user),
        json={
            "title": title,
            "description": "这是一条自动化测试工单。",
            "priority": "normal",
        },
    )

    return response


def test_customer_can_create_ticket(client, user_factory):
    """测试客户可以成功创建工单。"""

    user = user_factory(role="customer")

    response = create_test_ticket(
        client,
        user,
        title="客户创建的工单",
    )

    assert response.status_code == 201

    data = response.json()

    assert data["title"] == "客户创建的工单"
    assert data["status"] == "open"
    assert data["priority"] == "normal"
    assert data["customer_id"] == user.id
    assert data["assigned_to_id"] is None


def test_customer_can_get_own_tickets(client, user_factory):
    """测试客户可以查询自己的工单列表。"""

    user = user_factory(role="customer")

    create_response = create_test_ticket(
        client,
        user,
    )

    assert create_response.status_code == 201

    response = client.get(
        "/api/v1/tickets/",
        headers=get_auth_headers(user),
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["customer_id"] == user.id


def test_customer_cannot_get_other_users_ticket(
    client,
    user_factory,
):
    """测试客户不能查看其他用户的工单。"""

    customer_a = user_factory(role="customer")
    customer_b = user_factory(role="customer")

    # 客户 A 创建工单
    create_response = create_test_ticket(
        client,
        customer_a,
    )

    assert create_response.status_code == 201

    ticket_id = create_response.json()["id"]

    # 客户 B 尝试查看客户 A 的工单
    response = client.get(
        f"/api/v1/tickets/{ticket_id}",
        headers=get_auth_headers(customer_b),
    )

    assert response.status_code == 404


def test_admin_can_update_ticket_status(
    client,
    user_factory,
):
    """测试管理员可以按顺序更新工单状态。"""

    customer = user_factory(role="customer")
    admin = user_factory(role="admin")

    create_response = create_test_ticket(
        client,
        customer,
    )

    assert create_response.status_code == 201

    ticket_id = create_response.json()["id"]

    headers = get_auth_headers(admin)

    # open -> in_progress
    response = client.patch(
        f"/api/v1/tickets/{ticket_id}/status",
        headers=headers,
        json={"status": "in_progress"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "in_progress"

    # in_progress -> resolved
    response = client.patch(
        f"/api/v1/tickets/{ticket_id}/status",
        headers=headers,
        json={"status": "resolved"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "resolved"

    # resolved -> closed
    response = client.patch(
        f"/api/v1/tickets/{ticket_id}/status",
        headers=headers,
        json={"status": "closed"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "closed"


def test_customer_cannot_update_ticket_status(
    client,
    user_factory,
):
    """测试普通客户不能修改工单状态。"""

    customer = user_factory(role="customer")

    create_response = create_test_ticket(
        client,
        customer,
    )

    assert create_response.status_code == 201

    ticket_id = create_response.json()["id"]

    response = client.patch(
        f"/api/v1/tickets/{ticket_id}/status",
        headers=get_auth_headers(customer),
        json={"status": "in_progress"},
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "权限不足"


def test_invalid_ticket_status_transition(
    client,
    user_factory,
):
    """测试不允许跳过工单状态。"""

    customer = user_factory(role="customer")
    admin = user_factory(role="admin")

    create_response = create_test_ticket(
        client,
        customer,
    )

    assert create_response.status_code == 201

    ticket_id = create_response.json()["id"]

    response = client.patch(
        f"/api/v1/tickets/{ticket_id}/status",
        headers=get_auth_headers(admin),
        json={"status": "resolved"},
    )

    assert response.status_code == 400

    assert response.json()["detail"] == (
        "不允许将工单状态从 open 修改为 resolved"
    )


def test_update_nonexistent_ticket(client, user_factory):
    """测试更新不存在的工单。"""

    admin = user_factory(role="admin")

    response = client.patch(
        "/api/v1/tickets/999999/status",
        headers=get_auth_headers(admin),
        json={"status": "in_progress"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "工单不存在"


def test_customer_can_get_ticket_detail(client, user_factory):
    """测试客户可以查看自己的工单详情。"""

    customer = user_factory(role="customer")

    create_response = create_test_ticket(
        client,
        customer,
    )

    assert create_response.status_code == 201

    ticket_id = create_response.json()["id"]

    response = client.get(
        f"/api/v1/tickets/{ticket_id}",
        headers=get_auth_headers(customer),
    )

    assert response.status_code == 200
    assert response.json()["id"] == ticket_id
    assert response.json()["customer_id"] == customer.id

def test_admin_can_assign_ticket_to_agent(client, user_factory):
    customer = user_factory(role="customer")
    admin = user_factory(role="admin")
    agent = user_factory(role="agent")

    create_response = create_test_ticket(client, customer)
    assert create_response.status_code == 201

    ticket_id = create_response.json()["id"]

    response = client.patch(
        f"/api/v1/tickets/{ticket_id}/assign",
        headers=get_auth_headers(admin),
        json={"agent_id": agent.id},
    )

    assert response.status_code == 200
    assert response.json()["assigned_to_id"] == agent.id


def test_customer_cannot_assign_ticket(client, user_factory):
    customer = user_factory(role="customer")
    another_agent = user_factory(role="agent")

    create_response = create_test_ticket(client, customer)
    ticket_id = create_response.json()["id"]

    response = client.patch(
        f"/api/v1/tickets/{ticket_id}/assign",
        headers=get_auth_headers(customer),
        json={"agent_id": another_agent.id},
    )

    assert response.status_code == 403


def test_cannot_assign_ticket_to_customer(client, user_factory):
    customer = user_factory(role="customer")
    admin = user_factory(role="admin")

    create_response = create_test_ticket(client, customer)
    ticket_id = create_response.json()["id"]

    response = client.patch(
        f"/api/v1/tickets/{ticket_id}/assign",
        headers=get_auth_headers(admin),
        json={"agent_id": customer.id},
    )

    assert response.status_code == 400


def test_assign_ticket_to_nonexistent_agent(client, user_factory):
    customer = user_factory(role="customer")
    admin = user_factory(role="admin")

    create_response = create_test_ticket(client, customer)
    ticket_id = create_response.json()["id"]

    response = client.patch(
        f"/api/v1/tickets/{ticket_id}/assign",
        headers=get_auth_headers(admin),
        json={"agent_id": 999999},
    )

    assert response.status_code == 404
def test_agent_can_get_assigned_tickets(client, user_factory):
    customer = user_factory(role="customer")
    admin = user_factory(role="admin")
    agent = user_factory(role="agent")

    create_response = create_test_ticket(client, customer)
    assert create_response.status_code == 201

    ticket_id = create_response.json()["id"]

    assign_response = client.patch(
        f"/api/v1/tickets/{ticket_id}/assign",
        headers=get_auth_headers(admin),
        json={"agent_id": agent.id},
    )
    assert assign_response.status_code == 200

    response = client.get(
        "/api/v1/tickets/assigned",
        headers=get_auth_headers(agent),
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == ticket_id


def test_agent_cannot_get_other_agents_tickets(client, user_factory):
    customer = user_factory(role="customer")
    admin = user_factory(role="admin")
    agent_a = user_factory(role="agent")
    agent_b = user_factory(role="agent")

    create_response = create_test_ticket(client, customer)
    ticket_id = create_response.json()["id"]

    assign_response = client.patch(
        f"/api/v1/tickets/{ticket_id}/assign",
        headers=get_auth_headers(admin),
        json={"agent_id": agent_a.id},
    )
    assert assign_response.status_code == 200

    response = client.get(
        "/api/v1/tickets/assigned",
        headers=get_auth_headers(agent_b),
    )

    assert response.status_code == 200
    assert response.json() == []


def test_customer_cannot_get_assigned_tickets(client, user_factory):
    customer = user_factory(role="customer")

    response = client.get(
        "/api/v1/tickets/assigned",
        headers=get_auth_headers(customer),
    )

    assert response.status_code == 403

def test_admin_can_get_all_tickets(client, user_factory):
    customer_a = user_factory(role="customer")
    customer_b = user_factory(role="customer")
    admin = user_factory(role="admin")

    response_a = create_test_ticket(
        client,
        customer_a,
        title="客户 A 的工单",
    )
    response_b = create_test_ticket(
        client,
        customer_b,
        title="客户 B 的工单",
    )

    assert response_a.status_code == 201
    assert response_b.status_code == 201

    response = client.get(
        "/api/v1/tickets/all",
        headers=get_auth_headers(admin),
    )

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_customer_cannot_get_all_tickets(client, user_factory):
    customer = user_factory(role="customer")

    response = client.get(
        "/api/v1/tickets/all",
        headers=get_auth_headers(customer),
    )

    assert response.status_code == 403

def test_assigned_agent_can_update_ticket_status(client, user_factory):
    customer = user_factory(role="customer")
    admin = user_factory(role="admin")
    agent = user_factory(role="agent")

    create_response = create_test_ticket(client, customer)
    assert create_response.status_code == 201

    ticket_id = create_response.json()["id"]

    assign_response = client.patch(
        f"/api/v1/tickets/{ticket_id}/assign",
        headers=get_auth_headers(admin),
        json={"agent_id": agent.id},
    )
    assert assign_response.status_code == 200

    response = client.patch(
        f"/api/v1/tickets/{ticket_id}/status",
        headers=get_auth_headers(agent),
        json={"status": "in_progress"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "in_progress"


def test_unassigned_agent_cannot_update_ticket_status(client, user_factory):
    customer = user_factory(role="customer")
    agent = user_factory(role="agent")

    create_response = create_test_ticket(client, customer)
    ticket_id = create_response.json()["id"]

    response = client.patch(
        f"/api/v1/tickets/{ticket_id}/status",
        headers=get_auth_headers(agent),
        json={"status": "in_progress"},
    )

    assert response.status_code == 403


def test_other_agent_cannot_update_ticket_status(client, user_factory):
    customer = user_factory(role="customer")
    admin = user_factory(role="admin")
    assigned_agent = user_factory(role="agent")
    other_agent = user_factory(role="agent")

    create_response = create_test_ticket(client, customer)
    ticket_id = create_response.json()["id"]

    assign_response = client.patch(
        f"/api/v1/tickets/{ticket_id}/assign",
        headers=get_auth_headers(admin),
        json={"agent_id": assigned_agent.id},
    )
    assert assign_response.status_code == 200

    response = client.patch(
        f"/api/v1/tickets/{ticket_id}/status",
        headers=get_auth_headers(other_agent),
        json={"status": "in_progress"},
    )

    assert response.status_code == 403
def test_admin_can_get_any_ticket_detail(client, user_factory):
    customer = user_factory(role="customer")
    admin = user_factory(role="admin")

    create_response = create_test_ticket(client, customer)
    assert create_response.status_code == 201

    ticket_id = create_response.json()["id"]

    response = client.get(
        f"/api/v1/tickets/{ticket_id}",
        headers=get_auth_headers(admin),
    )

    assert response.status_code == 200
    assert response.json()["id"] == ticket_id


def test_assigned_agent_can_get_ticket_detail(client, user_factory):
    customer = user_factory(role="customer")
    admin = user_factory(role="admin")
    agent = user_factory(role="agent")

    create_response = create_test_ticket(client, customer)
    assert create_response.status_code == 201

    ticket_id = create_response.json()["id"]

    assign_response = client.patch(
        f"/api/v1/tickets/{ticket_id}/assign",
        headers=get_auth_headers(admin),
        json={"agent_id": agent.id},
    )
    assert assign_response.status_code == 200

    response = client.get(
        f"/api/v1/tickets/{ticket_id}",
        headers=get_auth_headers(agent),
    )

    assert response.status_code == 200
    assert response.json()["id"] == ticket_id


def test_other_agent_cannot_get_ticket_detail(client, user_factory):
    customer = user_factory(role="customer")
    admin = user_factory(role="admin")
    assigned_agent = user_factory(role="agent")
    other_agent = user_factory(role="agent")

    create_response = create_test_ticket(client, customer)
    assert create_response.status_code == 201

    ticket_id = create_response.json()["id"]

    assign_response = client.patch(
        f"/api/v1/tickets/{ticket_id}/assign",
        headers=get_auth_headers(admin),
        json={"agent_id": assigned_agent.id},
    )
    assert assign_response.status_code == 200

    response = client.get(
        f"/api/v1/tickets/{ticket_id}",
        headers=get_auth_headers(other_agent),
    )

    assert response.status_code == 404