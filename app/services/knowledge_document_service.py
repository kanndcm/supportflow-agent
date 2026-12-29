from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models.knowledge_chunk import KnowledgeChunk
from app.models.knowledge_document import KnowledgeDocument
from app.schemas.knowledge_document import (
    KnowledgeDocumentCreate,
    KnowledgeDocumentUpdate,
)
from app.services.knowledge_vector_service import KnowledgeVectorService


class KnowledgeDocumentService:
    """负责知识文档管理及发布生命周期。"""

    def __init__(self, db: Session):
        self.db = db

    def create_document(
        self,
        data: KnowledgeDocumentCreate,
        created_by_id: int,
    ) -> KnowledgeDocument:
        document = KnowledgeDocument(
            **data.model_dump(),
            status="pending",
            is_deleted=False,
            created_by_id=created_by_id,
        )

        self.db.add(document)
        self.db.commit()
        self.db.refresh(document)

        return document

    def list_documents(
        self,
        status: str | None = None,
        include_deleted: bool = False,
        skip: int = 0,
        limit: int = 50,
    ) -> list[KnowledgeDocument]:
        statement = select(KnowledgeDocument)

        if not include_deleted:
            statement = statement.where(
                KnowledgeDocument.is_deleted.is_(False)
            )

        if status is not None:
            statement = statement.where(
                KnowledgeDocument.status == status
            )

        statement = (
            statement
            .order_by(KnowledgeDocument.created_at.desc())
            .offset(skip)
            .limit(limit)
        )

        return list(self.db.scalars(statement).all())

    def get_document(
        self,
        document_id: int,
        include_deleted: bool = False,
    ) -> KnowledgeDocument | None:
        document = self.db.get(KnowledgeDocument, document_id)

        if document is None:
            return None

        if document.is_deleted and not include_deleted:
            return None

        return document

    def update_document(
        self,
        document_id: int,
        data: KnowledgeDocumentUpdate,
    ) -> KnowledgeDocument:
        document = self.get_document(document_id)

        if document is None:
            raise LookupError("知识文档不存在")

        changes = data.model_dump(exclude_unset=True)

        if not changes:
            raise ValueError("没有提供需要修改的字段")

        for field_name, value in changes.items():
            setattr(document, field_name, value)

        # 文档内容或元数据发生变化后，必须重新建立索引并重新发布。
        self.db.execute(
            delete(KnowledgeChunk).where(
                KnowledgeChunk.document_id == document_id
            )
        )

        document.status = "pending"

        self.db.commit()
        self.db.refresh(document)

        return document

    def index_document(self, document_id: int) -> int:
        document = self.get_document(document_id)

        if document is None:
            raise LookupError("知识文档不存在")

        if not document.content.strip():
            raise ValueError("知识文档内容不能为空")

        vector_service = KnowledgeVectorService(self.db)
        chunk_count = vector_service.index_document(document_id)

        return chunk_count

    def publish_document(
        self,
        document_id: int,
    ) -> KnowledgeDocument:
        document = self.get_document(document_id)

        if document is None:
            raise LookupError("知识文档不存在")

        chunk_count = self.db.scalar(
            select(func.count(KnowledgeChunk.id)).where(
                KnowledgeChunk.document_id == document_id
            )
        )

        if not chunk_count:
            raise ValueError("文档尚未建立索引，不能发布")

        missing_embedding_count = self.db.scalar(
            select(func.count(KnowledgeChunk.id)).where(
                KnowledgeChunk.document_id == document_id,
                KnowledgeChunk.embedding.is_(None),
            )
        )

        if missing_embedding_count:
            raise ValueError("存在尚未生成向量的知识块，不能发布")

        document.status = "published"

        self.db.commit()
        self.db.refresh(document)

        return document

    def delete_document(self, document_id: int) -> KnowledgeDocument:
        document = self.get_document(document_id)

        if document is None:
            raise LookupError("知识文档不存在")

        document.is_deleted = True
        document.status = "archived"

        self.db.commit()
        self.db.refresh(document)

        return document