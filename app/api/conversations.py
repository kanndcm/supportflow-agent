from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.schemas.conversation import (
    ConversationMessageResponse,
    ConversationResponse,
    ConversationTitleUpdate,
)
from app.services.conversation_message_service import ConversationMessageService
from app.services.conversation_service import ConversationService


router = APIRouter(
    prefix="/api/v1/conversations",
    tags=["Conversations"],
)


def get_owned_conversation(
    service: ConversationService,
    conversation_id: int,
    user_id: int,
):
    try:
        return service.get_conversation(
            conversation_id=conversation_id,
            user_id=user_id,
        )
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        ) from exc


@router.get(
    "",
    response_model=list[ConversationResponse],
)
def list_conversations(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = ConversationService(db)

    return service.list_conversations(
        user_id=current_user.id,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{conversation_id}",
    response_model=ConversationResponse,
)
def get_conversation(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = ConversationService(db)

    return get_owned_conversation(
        service=service,
        conversation_id=conversation_id,
        user_id=current_user.id,
    )


@router.get(
    "/{conversation_id}/messages",
    response_model=list[ConversationMessageResponse],
)
def get_conversation_messages(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    conversation_service = ConversationService(db)

    get_owned_conversation(
        service=conversation_service,
        conversation_id=conversation_id,
        user_id=current_user.id,
    )

    message_service = ConversationMessageService(db)

    return message_service.get_messages(
        conversation_id=conversation_id,
        user_id=current_user.id,
    )


@router.patch(
    "/{conversation_id}",
    response_model=ConversationResponse,
)
def update_conversation_title(
    conversation_id: int,
    payload: ConversationTitleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = ConversationService(db)

    get_owned_conversation(
        service=service,
        conversation_id=conversation_id,
        user_id=current_user.id,
    )

    try:
        return service.update_title(
            conversation_id=conversation_id,
            user_id=current_user.id,
            title=payload.title,
        )
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc


@router.delete(
    "/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_conversation(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = ConversationService(db)

    conversation = get_owned_conversation(
        service=service,
        conversation_id=conversation_id,
        user_id=current_user.id,
    )

    db.delete(conversation)
    db.commit()

    return Response(status_code=status.HTTP_204_NO_CONTENT)
