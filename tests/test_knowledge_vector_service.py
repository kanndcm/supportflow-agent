from dataclasses import dataclass

import pytest
from sqlalchemy.dialects import postgresql

from app.models.knowledge_chunk import KnowledgeChunk
from app.models.knowledge_document import KnowledgeDocument
from app.services.knowledge_vector_service import KnowledgeVectorService


@dataclass
class FakeChunk:
    chunk_index: int
    content: str
    token_count: int


class FakeChunkingService:
    def chunk_text(self, text):
        if not text.strip():
            return []

        return [
            FakeChunk(
                chunk_index=0,
                content=text,
                token_count=5,
            )
        ]


class FakeEmbeddingService:
    def __init__(self, dimensions=1024):
        self.dimensions = dimensions
        self.calls = []

    def embed_texts(self, texts):
        self.calls.append(texts)
        return [
            [0.1] * self.dimensions
            for _ in texts
        ]

    def embed_text(self, text):
        self.calls.append([text])
        return [0.1] * self.dimensions


def create_document(db_session, **overrides):
    values = {
        "title": "密码重置说明",
        "content": "用户可以通过账户设置页面重置密码。",
        "source_name": "password-guide.txt",
        "source_type": "text",
        "status": "pending",
        "is_deleted": False,
    }
    values.update(overrides)

    document = KnowledgeDocument(**values)
    db_session.add(document)
    db_session.commit()
    db_session.refresh(document)

    return document


def create_service(db_session, embedding_service=None):
    return KnowledgeVectorService(
        db=db_session,
        embedding_service=embedding_service or FakeEmbeddingService(),
        chunking_service=FakeChunkingService(),
    )


def test_index_document_creates_knowledge_chunks(db_session):
    document = create_document(db_session)
    service = create_service(db_session)

    count = service.index_document(document.id)

    assert count == 1

    chunks = (
        db_session.query(KnowledgeChunk)
        .filter(KnowledgeChunk.document_id == document.id)
        .all()
    )

    assert len(chunks) == 1
    assert chunks[0].chunk_index == 0
    assert chunks[0].content == document.content
    assert chunks[0].token_count == 5


def test_index_document_replaces_existing_chunks(db_session):
    document = create_document(db_session)
    service = create_service(db_session)

    first_count = service.index_document(document.id)
    second_count = service.index_document(document.id)

    chunks = (
        db_session.query(KnowledgeChunk)
        .filter(KnowledgeChunk.document_id == document.id)
        .all()
    )

    assert first_count == 1
    assert second_count == 1
    assert len(chunks) == 1


def test_index_document_rejects_missing_document(db_session):
    service = create_service(db_session)

    with pytest.raises(LookupError):
        service.index_document(999999)


def test_index_document_rejects_deleted_document(db_session):
    document = create_document(
        db_session,
        is_deleted=True,
    )
    service = create_service(db_session)

    with pytest.raises(ValueError):
        service.index_document(document.id)


def test_index_document_rejects_invalid_vector_dimension(db_session):
    document = create_document(db_session)

    embedding_service = FakeEmbeddingService(dimensions=3)
    service = create_service(
        db_session,
        embedding_service=embedding_service,
    )

    with pytest.raises(ValueError, match="dimension mismatch"):
        service.index_document(document.id)

    chunks = (
        db_session.query(KnowledgeChunk)
        .filter(KnowledgeChunk.document_id == document.id)
        .all()
    )

    assert chunks == []


def test_search_rejects_empty_query(db_session):
    service = create_service(db_session)

    with pytest.raises(ValueError):
        service.search("   ")


@pytest.mark.parametrize(
    "top_k",
    [0, -1, 21, True, 1.5],
)
def test_search_rejects_invalid_top_k(db_session, top_k):
    service = create_service(db_session)

    with pytest.raises(ValueError):
        service.search("如何重置密码？", top_k=top_k)


def test_search_rejects_invalid_query_vector_dimension(db_session):
    embedding_service = FakeEmbeddingService(dimensions=3)
    service = create_service(
        db_session,
        embedding_service=embedding_service,
    )

    with pytest.raises(ValueError, match="dimension mismatch"):
        service.search("如何重置密码？")


def test_search_statement_uses_cosine_distance(db_session):
    service = create_service(db_session)

    statement = service._build_search_statement(
        query_vector=[0.1] * 1024,
        top_k=5,
    )

    compiled = str(
        statement.compile(dialect=postgresql.dialect())
    )

    assert "<=>" in compiled
    assert "knowledge_chunks" in compiled
    assert "knowledge_documents" in compiled
    assert "ORDER BY" in compiled
    assert "LIMIT" in compiled

    assert "published" in statement.compile(
        dialect=postgresql.dialect()
    ).params.values()


def test_search_statement_filters_deleted_documents(db_session):
    service = create_service(db_session)

    statement = service._build_search_statement(
        query_vector=[0.1] * 1024,
        top_k=5,
    )

    compiled = statement.compile(
        dialect=postgresql.dialect()
    )

    assert "is false" in str(compiled).lower()

