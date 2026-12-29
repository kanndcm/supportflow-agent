import pytest

from app.core.security import create_access_token
from app.models.knowledge_chunk import KnowledgeChunk
from app.models.knowledge_document import KnowledgeDocument
from app.schemas.knowledge_document import KnowledgeDocumentCreate
from app.services.knowledge_document_service import KnowledgeDocumentService


BASE_URL = "/api/v1/knowledge-documents"


def get_auth_headers(user):
    token = create_access_token(
        data={"sub": str(user.id)}
    )
    return {"Authorization": f"Bearer {token}"}


def create_document(db_session, user_id=None, **overrides):
    values = {
        "title": "密码重置说明",
        "content": "用户可以通过注册邮箱重置密码。",
        "source_name": "password-guide.txt",
        "source_type": "text",
        "status": "pending",
        "is_deleted": False,
        "created_by_id": user_id,
    }
    values.update(overrides)

    document = KnowledgeDocument(**values)
    db_session.add(document)
    db_session.commit()
    db_session.refresh(document)
    return document


class FakeVectorService:
    def __init__(self, db):
        self.db = db

    def index_document(self, document_id):
        self.db.add(
            KnowledgeChunk(
                document_id=document_id,
                chunk_index=0,
                content="测试知识块",
                token_count=5,
                embedding=[0.1] * 1024,
            )
        )
        self.db.commit()
        return 1


def test_admin_can_manage_complete_document_lifecycle(
    client,
    user_factory,
    db_session,
    monkeypatch,
):
    from app.services import knowledge_document_service as service_module

    admin = user_factory(role="admin")
    headers = get_auth_headers(admin)

    # 1. 创建文档
    create_response = client.post(
        BASE_URL,
        headers=headers,
        json={
            "title": "密码重置说明",
            "content": "用户可以通过注册邮箱重置密码。",
            "source_name": "password-guide.txt",
            "source_type": "text",
        },
    )

    assert create_response.status_code == 201

    document = create_response.json()
    document_id = document["id"]

    assert document["status"] == "pending"
    assert document["is_deleted"] is False
    assert document["created_by_id"] == admin.id

    # 2. 查询列表
    list_response = client.get(
        BASE_URL,
        headers=headers,
    )

    assert list_response.status_code == 200
    assert any(item["id"] == document_id for item in list_response.json())

    # 3. 查询详情
    detail_response = client.get(
        f"{BASE_URL}/{document_id}",
        headers=headers,
    )

    assert detail_response.status_code == 200
    assert detail_response.json()["title"] == "密码重置说明"

    # 4. 修改文档
    update_response = client.put(
        f"{BASE_URL}/{document_id}",
        headers=headers,
        json={
            "title": "新版密码重置说明",
            "content": "请使用最新的密码重置流程。",
        },
    )

    assert update_response.status_code == 200
    assert update_response.json()["status"] == "pending"
    assert update_response.json()["title"] == "新版密码重置说明"

    # 5. 使用 Mock 建立索引，不调用真实 Embedding API
    monkeypatch.setattr(
        service_module,
        "KnowledgeVectorService",
        FakeVectorService,
    )

    index_response = client.post(
        f"{BASE_URL}/{document_id}/index",
        headers=headers,
    )

    assert index_response.status_code == 200
    assert index_response.json()["chunk_count"] == 1
    assert index_response.json()["status"] == "pending"

    # 6. 发布文档
    publish_response = client.post(
        f"{BASE_URL}/{document_id}/publish",
        headers=headers,
    )

    assert publish_response.status_code == 200
    assert publish_response.json()["status"] == "published"

    # 7. 软删除
    delete_response = client.delete(
        f"{BASE_URL}/{document_id}",
        headers=headers,
    )

    assert delete_response.status_code == 200
    assert delete_response.json()["is_deleted"] is True

    # 8. 正常详情接口不再返回已删除文档
    hidden_response = client.get(
        f"{BASE_URL}/{document_id}",
        headers=headers,
    )
    assert hidden_response.status_code == 404

    # 9. 默认列表不包含已删除文档
    active_response = client.get(
        BASE_URL,
        headers=headers,
    )

    assert all(
        item["id"] != document_id
        for item in active_response.json()
    )

    # 10. 管理员可以选择查看已删除文档
    deleted_response = client.get(
        BASE_URL,
        params={"include_deleted": "true"},
        headers=headers,
    )

    assert deleted_response.status_code == 200
    deleted_items = deleted_response.json()

    deleted_document = next(
        item for item in deleted_items
        if item["id"] == document_id
    )

    assert deleted_document["is_deleted"] is True
    assert deleted_document["status"] == "archived"


def test_admin_can_filter_documents_by_status(
    client,
    user_factory,
    db_session,
):
    admin = user_factory(role="admin")

    create_document(
        db_session,
        user_id=admin.id,
        title="待发布文档",
        status="pending",
    )
    create_document(
        db_session,
        user_id=admin.id,
        title="已发布文档",
        status="published",
    )

    response = client.get(
        BASE_URL,
        params={"status": "published"},
        headers=get_auth_headers(admin),
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["status"] == "published"


@pytest.mark.parametrize("role", ["admin"])
def test_admin_can_create_document(
    client,
    user_factory,
    role,
):
    admin = user_factory(role=role)

    response = client.post(
        BASE_URL,
        headers=get_auth_headers(admin),
        json={
            "title": "测试文档",
            "content": "测试内容",
        },
    )

    assert response.status_code == 201


@pytest.mark.parametrize(
    ("method", "path", "payload"),
    [
        ("GET", BASE_URL, None),
        ("POST", BASE_URL, {
            "title": "测试文档",
            "content": "测试内容",
        }),
        ("GET", f"{BASE_URL}/{{id}}", None),
        ("PUT", f"{BASE_URL}/{{id}}", {"title": "新标题"}),
        ("POST", f"{BASE_URL}/{{id}}/index", None),
        ("POST", f"{BASE_URL}/{{id}}/publish", None),
        ("DELETE", f"{BASE_URL}/{{id}}", None),
    ],
)
@pytest.mark.parametrize("role", ["agent", "customer"])
def test_non_admin_cannot_access_knowledge_management(
    client,
    user_factory,
    db_session,
    method,
    path,
    payload,
    role,
):
    user = user_factory(role=role)
    document = create_document(db_session)

    actual_path = path.replace("{id}", str(document.id))

    response = client.request(
        method,
        actual_path,
        headers=get_auth_headers(user),
        json=payload,
    )

    assert response.status_code == 403


@pytest.mark.parametrize(
    ("method", "path", "payload"),
    [
        ("GET", BASE_URL, None),
        ("POST", BASE_URL, {
            "title": "测试文档",
            "content": "测试内容",
        }),
        ("GET", f"{BASE_URL}/1", None),
        ("PUT", f"{BASE_URL}/1", {"title": "新标题"}),
        ("POST", f"{BASE_URL}/1/index", None),
        ("POST", f"{BASE_URL}/1/publish", None),
        ("DELETE", f"{BASE_URL}/1", None),
    ],
)
def test_unauthenticated_users_cannot_manage_knowledge(
    client,
    method,
    path,
    payload,
):
    response = client.request(
        method,
        path,
        json=payload,
    )

    assert response.status_code == 401


def test_create_document_rejects_invalid_payload(
    client,
    user_factory,
):
    admin = user_factory(role="admin")

    response = client.post(
        BASE_URL,
        headers=get_auth_headers(admin),
        json={
            "title": "",
            "content": "",
        },
    )

    assert response.status_code == 422


def test_update_document_rejects_empty_payload(
    client,
    user_factory,
    db_session,
):
    admin = user_factory(role="admin")
    document = create_document(db_session)

    response = client.put(
        f"{BASE_URL}/{document.id}",
        headers=get_auth_headers(admin),
        json={},
    )

    assert response.status_code == 422


def test_update_document_rejects_blank_title(
    client,
    user_factory,
    db_session,
):
    admin = user_factory(role="admin")
    document = create_document(db_session)

    response = client.put(
        f"{BASE_URL}/{document.id}",
        headers=get_auth_headers(admin),
        json={"title": "   "},
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    ("method", "suffix"),
    [
        ("GET", ""),
        ("PUT", ""),
        ("POST", "/index"),
        ("POST", "/publish"),
        ("DELETE", ""),
    ],
)
def test_missing_document_returns_404(
    client,
    user_factory,
    method,
    suffix,
):
    admin = user_factory(role="admin")

    response = client.request(
        method,
        f"{BASE_URL}/999999{suffix}",
        headers=get_auth_headers(admin),
        json={"title": "新标题"} if method == "PUT" else None,
    )

    assert response.status_code == 404


def test_admin_cannot_publish_document_without_index(
    client,
    user_factory,
    db_session,
):
    admin = user_factory(role="admin")
    document = create_document(db_session)

    response = client.post(
        f"{BASE_URL}/{document.id}/publish",
        headers=get_auth_headers(admin),
    )

    assert response.status_code == 400


def test_admin_cannot_publish_document_with_missing_embedding(
    client,
    user_factory,
    db_session,
):
    admin = user_factory(role="admin")
    document = create_document(db_session)

    db_session.add(
        KnowledgeChunk(
            document_id=document.id,
            chunk_index=0,
            content="未向量化知识块",
            token_count=5,
            embedding=None,
        )
    )
    db_session.commit()

    response = client.post(
        f"{BASE_URL}/{document.id}/publish",
        headers=get_auth_headers(admin),
    )

    assert response.status_code == 400


def test_admin_cannot_index_deleted_document(
    client,
    user_factory,
    db_session,
):
    admin = user_factory(role="admin")
    document = create_document(
        db_session,
        is_deleted=True,
        status="archived",
    )

    response = client.post(
        f"{BASE_URL}/{document.id}/index",
        headers=get_auth_headers(admin),
    )

    assert response.status_code == 404


def test_list_rejects_invalid_status(
    client,
    user_factory,
):
    admin = user_factory(role="admin")

    response = client.get(
        BASE_URL,
        params={"status": "invalid"},
        headers=get_auth_headers(admin),
    )

    assert response.status_code == 422


def test_list_rejects_invalid_limit(
    client,
    user_factory,
):
    admin = user_factory(role="admin")

    response = client.get(
        BASE_URL,
        params={"limit": 201},
        headers=get_auth_headers(admin),
    )

    assert response.status_code == 422