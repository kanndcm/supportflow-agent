import math
from dataclasses import dataclass
from numbers import Real

from pgvector.sqlalchemy import Vector
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.knowledge_chunk import KnowledgeChunk
from app.models.knowledge_document import KnowledgeDocument
from app.services.embedding_service import EmbeddingService
from app.services.knowledge_chunking_service import DocumentChunkingService


@dataclass(frozen=True)
class KnowledgeSearchResult:
    chunk_id: int
    document_id: int
    document_title: str
    source_name: str | None
    chunk_index: int
    content: str
    similarity: float


class KnowledgeVectorService:
    """负责知识文档向量化、存储和 PostgreSQL 语义检索。"""

    def __init__(
        self,
        db: Session,
        embedding_service: EmbeddingService | None = None,
        chunking_service: DocumentChunkingService | None = None,
    ) -> None:
        self.db = db
        self.embedding_service = embedding_service or EmbeddingService()
        self.chunking_service = chunking_service or DocumentChunkingService()
        self.dimensions = settings.SILICONFLOW_EMBEDDING_DIMENSIONS

    def _validate_vector(self, vector: list[float]) -> None:
        if not isinstance(vector, list):
            raise TypeError("Embedding vector must be a list")

        if len(vector) != self.dimensions:
            raise ValueError(
                f"Embedding dimension mismatch: expected "
                f"{self.dimensions}, received {len(vector)}"
            )

        for value in vector:
            if isinstance(value, bool) or not isinstance(value, Real):
                raise ValueError("Embedding contains a non-numeric value")

            if not math.isfinite(float(value)):
                raise ValueError("Embedding contains a non-finite value")

    def index_document(self, document_id: int) -> int:
        """切分指定文档、生成向量，并替换该文档原有知识块。"""

        document = self.db.get(KnowledgeDocument, document_id)

        if document is None:
            raise LookupError("Knowledge document does not exist")

        if document.is_deleted:
            raise ValueError("Cannot index a deleted knowledge document")

        chunks = self.chunking_service.chunk_text(document.content)

        vectors = self.embedding_service.embed_texts(
            [chunk.content for chunk in chunks]
        )

        if len(vectors) != len(chunks):
            raise RuntimeError(
                "Embedding service returned an unexpected number of vectors"
            )

        for vector in vectors:
            self._validate_vector(vector)

        # 只有切分和向量化全部成功后，才替换旧知识块。
        self.db.execute(
            delete(KnowledgeChunk).where(
                KnowledgeChunk.document_id == document_id
            )
        )

        knowledge_chunks = [
            KnowledgeChunk(
                document_id=document_id,
                chunk_index=chunk.chunk_index,
                content=chunk.content,
                token_count=chunk.token_count,
                embedding=vector,
            )
            for chunk, vector in zip(chunks, vectors)
        ]

        self.db.add_all(knowledge_chunks)
        self.db.commit()

        return len(knowledge_chunks)

    def _build_search_statement(
        self,
        query_vector: list[float],
        top_k: int,
    ):
        distance = KnowledgeChunk.embedding.cosine_distance(
            query_vector
        ).label("distance")

        return (
            select(
                KnowledgeChunk,
                KnowledgeDocument.title,
                KnowledgeDocument.source_name,
                distance,
            )
            .join(
                KnowledgeDocument,
                KnowledgeChunk.document_id == KnowledgeDocument.id,
            )
            .where(
                KnowledgeChunk.embedding.is_not(None),
                KnowledgeDocument.status == "published",
                KnowledgeDocument.is_deleted.is_(False),
            )
            .order_by(distance)
            .limit(top_k)
        )

    def search(
        self,
        query: str,
        top_k: int = 5,
    ) -> list[KnowledgeSearchResult]:
        """使用余弦距离检索已发布且未删除的知识块。"""

        if not isinstance(query, str):
            raise TypeError("Query must be a string")

        if not query.strip():
            raise ValueError("Query cannot be empty")

        if (
            isinstance(top_k, bool)
            or not isinstance(top_k, int)
            or top_k < 1
            or top_k > 20
        ):
            raise ValueError("top_k must be an integer between 1 and 20")

        query_vector = self.embedding_service.embed_text(query)
        self._validate_vector(query_vector)

        statement = self._build_search_statement(
            query_vector=query_vector,
            top_k=top_k,
        )

        rows = self.db.execute(statement).all()

        results: list[KnowledgeSearchResult] = []

        for row in rows:
            chunk = row[0]
            document_title = row[1]
            source_name = row[2]
            distance = float(row[3])

            results.append(
                KnowledgeSearchResult(
                    chunk_id=chunk.id,
                    document_id=chunk.document_id,
                    document_title=document_title,
                    source_name=source_name,
                    chunk_index=chunk.chunk_index,
                    content=chunk.content,
                    similarity=1.0 - distance,
                )
            )

        return results
