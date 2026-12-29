from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from openai import APIError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_roles
from app.models.user import User
from app.schemas.knowledge_document import (
    KnowledgeDeleteResponse,
    KnowledgeDocumentCreate,
    KnowledgeDocumentResponse,
    KnowledgeDocumentUpdate,
    KnowledgeIndexResponse,
    KnowledgePublishResponse,
)
from app.services.embedding_service import EmbeddingConfigurationError
from app.services.upstream_errors import upstream_http_status
from app.services.knowledge_document_service import KnowledgeDocumentService


router = APIRouter(
    prefix="/api/v1/knowledge-documents",
    tags=["Knowledge Documents"],
)


def get_service(db: Session) -> KnowledgeDocumentService:
    return KnowledgeDocumentService(db)


@router.post(
    "",
    response_model=KnowledgeDocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_knowledge_document(
    data: KnowledgeDocumentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    return get_service(db).create_document(
        data=data,
        created_by_id=current_user.id,
    )


@router.get(
    "",
    response_model=list[KnowledgeDocumentResponse],
)
def list_knowledge_documents(
    document_status: Annotated[
        Literal["pending", "published", "archived"] | None,
        Query(alias="status"),
    ] = None,
    include_deleted: bool = False,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    return get_service(db).list_documents(
        status=document_status,
        include_deleted=include_deleted,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{document_id}",
    response_model=KnowledgeDocumentResponse,
)
def get_knowledge_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    document = get_service(db).get_document(document_id)

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="知识文档不存在",
        )

    return document


@router.put(
    "/{document_id}",
    response_model=KnowledgeDocumentResponse,
)
def update_knowledge_document(
    document_id: int,
    data: KnowledgeDocumentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    try:
        return get_service(db).update_document(document_id, data)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post(
    "/{document_id}/index",
    response_model=KnowledgeIndexResponse,
)
def index_knowledge_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    try:
        chunk_count = get_service(db).index_document(document_id)

        if chunk_count < 1:
            raise HTTPException(
                status_code=400,
                detail="文档没有生成有效知识块，不能建立索引",
            )

        document = get_service(db).get_document(document_id)

        if document is None:
            raise HTTPException(
                status_code=404,
                detail="知识文档不存在",
            )

        return KnowledgeIndexResponse(
            document_id=document_id,
            chunk_count=chunk_count,
            status=document.status,
        )

    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except APIError as exc:
        db.rollback()
        upstream_status = upstream_http_status(exc)
        detail = (
            "Embedding \u670d\u52a1\u6682\u65f6\u4e0d\u53ef\u7528\uff0c\u8bf7\u7a0d\u540e\u91cd\u8bd5\u3002"
            if upstream_status == 503
            else "Embedding \u670d\u52a1\u8c03\u7528\u5931\u8d25\uff0c\u8bf7\u7a0d\u540e\u91cd\u8bd5\u3002"
        )
        raise HTTPException(
            status_code=upstream_status,
            detail=detail,
        ) from exc
    except EmbeddingConfigurationError as exc:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="Embedding 服务配置错误，请检查服务端配置",
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="知识库索引服务暂时不可用",
        ) from exc
    except RuntimeError as exc:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="知识库索引生成失败",
        ) from exc


@router.post(
    "/{document_id}/publish",
    response_model=KnowledgePublishResponse,
)
def publish_knowledge_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    try:
        document = get_service(db).publish_document(document_id)

        return KnowledgePublishResponse(
            document_id=document.id,
            status=document.status,
            message="知识文档发布成功",
        )

    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.delete(
    "/{document_id}",
    response_model=KnowledgeDeleteResponse,
)
def delete_knowledge_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    try:
        document = get_service(db).delete_document(document_id)

        return KnowledgeDeleteResponse(
            document_id=document.id,
            is_deleted=document.is_deleted,
            message="知识文档已软删除",
        )

    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))