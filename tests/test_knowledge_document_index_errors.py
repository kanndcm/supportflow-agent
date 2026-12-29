import httpx
import pytest
from fastapi import HTTPException
from openai import APIError

from app.api import knowledge_documents
from app.core.security import create_access_token


BASE_URL = "/api/v1/knowledge-documents"


def auth_headers(user):
    token = create_access_token(
        data={"sub": str(user.id)}
    )
    return {"Authorization": f"Bearer {token}"}


class FailingIndexService:
    def __init__(self, error):
        self.error = error

    def index_document(self, document_id):
        raise self.error


@pytest.fixture
def admin_headers(user_factory):
    admin = user_factory(role="admin")
    return auth_headers(admin)


def test_index_maps_upstream_api_error_to_502(
    client,
    admin_headers,
    monkeypatch,
):
    request = httpx.Request(
        "POST",
        "https://api.siliconflow.cn/v1/embeddings",
    )
    error = APIError(
        "Embedding upstream failure",
        request=request,
        body=None,
    )

    monkeypatch.setattr(
        knowledge_documents,
        "get_service",
        lambda db: FailingIndexService(error),
    )

    response = client.post(
        f"{BASE_URL}/1/index",
        headers=admin_headers,
    )

    assert response.status_code == 502
    assert response.json()["detail"] == "Embedding \u670d\u52a1\u8c03\u7528\u5931\u8d25\uff0c\u8bf7\u7a0d\u540e\u91cd\u8bd5\u3002"


def test_index_maps_runtime_error_to_503(
    client,
    admin_headers,
    monkeypatch,
):
    monkeypatch.setattr(
        knowledge_documents,
        "get_service",
        lambda db: FailingIndexService(
            RuntimeError("Embedding service unavailable")
        ),
    )

    response = client.post(
        f"{BASE_URL}/1/index",
        headers=admin_headers,
    )

    assert response.status_code == 503
    assert response.json()["detail"] == "知识库索引生成失败"


def test_index_maps_business_value_error_to_400(
    client,
    admin_headers,
    monkeypatch,
):
    monkeypatch.setattr(
        knowledge_documents,
        "get_service",
        lambda db: FailingIndexService(
            ValueError("知识文档内容不能为空")
        ),
    )

    response = client.post(
        f"{BASE_URL}/1/index",
        headers=admin_headers,
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "知识文档内容不能为空"


def test_index_maps_embedding_configuration_error_to_503(
    client,
    admin_headers,
    monkeypatch,
):
    from app.services.embedding_service import EmbeddingConfigurationError

    monkeypatch.setattr(
        knowledge_documents,
        "get_service",
        lambda db: FailingIndexService(
            EmbeddingConfigurationError("Invalid dimensions")
        ),
    )

    response = client.post(
        f"{BASE_URL}/1/index",
        headers=admin_headers,
    )

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "Embedding 服务配置错误，请检查服务端配置"
    )