import pytest

from app.models.knowledge_chunk import KnowledgeChunk
from app.models.knowledge_document import KnowledgeDocument
from app.schemas.knowledge_document import (
    KnowledgeDocumentCreate,
    KnowledgeDocumentUpdate,
)
from app.services import knowledge_document_service as service_module
from app.services.knowledge_document_service import KnowledgeDocumentService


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


def create_chunk(db_session, document_id, embedding=None):
    chunk = KnowledgeChunk(
        document_id=document_id,
        chunk_index=0,
        content="用户可以通过注册邮箱重置密码。",
        token_count=10,
        embedding=embedding,
    )
    db_session.add(chunk)
    db_session.commit()
    db_session.refresh(chunk)
    return chunk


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


def test_create_document_defaults_to_pending(db_session, user_factory):
    admin = user_factory(role="admin")
    service = KnowledgeDocumentService(db_session)

    document = service.create_document(
        KnowledgeDocumentCreate(
            title="密码重置说明",
            content="通过邮箱重置密码。",
        ),
        created_by_id=admin.id,
    )

    assert document.id is not None
    assert document.status == "pending"
    assert document.is_deleted is False
    assert document.created_by_id == admin.id


def test_list_documents_filters_status_and_deleted(db_session):
    pending = create_document(db_session, title="待发布文档")
    published = create_document(
        db_session,
        title="已发布文档",
        status="published",
    )
    deleted = create_document(
        db_session,
        title="已删除文档",
        status="archived",
        is_deleted=True,
    )

    service = KnowledgeDocumentService(db_session)

    active_documents = service.list_documents()
    assert {item.id for item in active_documents} == {
        pending.id,
        published.id,
    }

    published_documents = service.list_documents(status="published")
    assert [item.id for item in published_documents] == [published.id]

    all_documents = service.list_documents(include_deleted=True)
    assert {item.id for item in all_documents} == {
        pending.id,
        published.id,
        deleted.id,
    }


def test_list_documents_supports_pagination(db_session):
    for index in range(3):
        create_document(db_session, title=f"文档{index}")

    service = KnowledgeDocumentService(db_session)

    first_page = service.list_documents(skip=0, limit=2)
    second_page = service.list_documents(skip=2, limit=2)

    assert len(first_page) == 2
    assert len(second_page) == 1


def test_get_document_returns_none_for_missing_document(db_session):
    service = KnowledgeDocumentService(db_session)

    assert service.get_document(999999) is None


def test_get_document_hides_deleted_document(db_session):
    document = create_document(
        db_session,
        is_deleted=True,
        status="archived",
    )
    service = KnowledgeDocumentService(db_session)

    assert service.get_document(document.id) is None
    assert service.get_document(
        document.id,
        include_deleted=True,
    ) is not None


def test_update_document_resets_status_and_removes_old_chunks(db_session):
    document = create_document(
        db_session,
        status="published",
    )
    create_chunk(db_session, document.id)

    service = KnowledgeDocumentService(db_session)

    updated = service.update_document(
        document.id,
        KnowledgeDocumentUpdate(
            title="新版密码重置说明",
            content="使用新的密码重置流程。",
        ),
    )

    assert updated.title == "新版密码重置说明"
    assert updated.status == "pending"

    chunks = (
        db_session.query(KnowledgeChunk)
        .filter(KnowledgeChunk.document_id == document.id)
        .all()
    )
    assert chunks == []


def test_update_document_can_update_source_name(db_session):
    document = create_document(db_session)
    service = KnowledgeDocumentService(db_session)

    updated = service.update_document(
        document.id,
        KnowledgeDocumentUpdate(source_name="new-guide.txt"),
    )

    assert updated.source_name == "new-guide.txt"
    assert updated.status == "pending"


def test_update_document_rejects_missing_document(db_session):
    service = KnowledgeDocumentService(db_session)

    with pytest.raises(LookupError):
        service.update_document(
            999999,
            KnowledgeDocumentUpdate(title="新标题"),
        )


def test_update_document_rejects_deleted_document(db_session):
    document = create_document(
        db_session,
        is_deleted=True,
        status="archived",
    )
    service = KnowledgeDocumentService(db_session)

    with pytest.raises(LookupError):
        service.update_document(
            document.id,
            KnowledgeDocumentUpdate(title="新标题"),
        )


def test_index_document_uses_vector_service(
    db_session,
    monkeypatch,
):
    document = create_document(db_session)

    monkeypatch.setattr(
        service_module,
        "KnowledgeVectorService",
        FakeVectorService,
    )

    service = KnowledgeDocumentService(db_session)
    count = service.index_document(document.id)

    assert count == 1

    chunks = (
        db_session.query(KnowledgeChunk)
        .filter(KnowledgeChunk.document_id == document.id)
        .all()
    )
    assert len(chunks) == 1
    assert chunks[0].embedding is not None


def test_index_document_rejects_missing_document(db_session):
    service = KnowledgeDocumentService(db_session)

    with pytest.raises(LookupError):
        service.index_document(999999)


def test_index_document_rejects_deleted_document(db_session):
    document = create_document(
        db_session,
        is_deleted=True,
        status="archived",
    )
    service = KnowledgeDocumentService(db_session)

    with pytest.raises(LookupError):
        service.index_document(document.id)


def test_index_document_rejects_empty_content(db_session):
    document = create_document(db_session, content="   ")
    service = KnowledgeDocumentService(db_session)

    with pytest.raises(ValueError, match="不能为空"):
        service.index_document(document.id)


def test_publish_document_rejects_missing_chunks(db_session):
    document = create_document(db_session)
    service = KnowledgeDocumentService(db_session)

    with pytest.raises(ValueError, match="尚未建立索引"):
        service.publish_document(document.id)

    db_session.refresh(document)
    assert document.status == "pending"


def test_publish_document_rejects_missing_embedding(db_session):
    document = create_document(db_session)
    create_chunk(db_session, document.id, embedding=None)

    service = KnowledgeDocumentService(db_session)

    with pytest.raises(ValueError, match="尚未生成向量"):
        service.publish_document(document.id)

    db_session.refresh(document)
    assert document.status == "pending"


def test_publish_document_succeeds_with_valid_chunks(db_session):
    document = create_document(db_session)
    create_chunk(
        db_session,
        document.id,
        embedding=[0.1] * 1024,
    )

    service = KnowledgeDocumentService(db_session)
    published = service.publish_document(document.id)

    assert published.status == "published"
    assert published.is_deleted is False


def test_publish_document_rejects_missing_document(db_session):
    service = KnowledgeDocumentService(db_session)

    with pytest.raises(LookupError):
        service.publish_document(999999)


def test_delete_document_is_soft_delete(db_session):
    document = create_document(
        db_session,
        status="published",
    )
    service = KnowledgeDocumentService(db_session)

    deleted = service.delete_document(document.id)

    assert deleted.is_deleted is True
    assert deleted.status == "archived"

    assert service.get_document(document.id) is None

    restored_view = service.get_document(
        document.id,
        include_deleted=True,
    )
    assert restored_view is not None
    assert restored_view.is_deleted is True


def test_delete_document_rejects_missing_document(db_session):
    service = KnowledgeDocumentService(db_session)

    with pytest.raises(LookupError):
        service.delete_document(999999)


def test_delete_document_does_not_physically_remove_record(db_session):
    document = create_document(db_session)
    service = KnowledgeDocumentService(db_session)

    service.delete_document(document.id)

    stored = db_session.get(KnowledgeDocument, document.id)

    assert stored is not None
    assert stored.is_deleted is True