
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user, require_roles
from app.models.user import User
from app.schemas.ticket import (
    TicketCreate,
    TicketResponse,
    TicketStatusUpdate,
)
from app.services.ticket_service import TicketService


router = APIRouter(
    prefix="/api/v1/tickets",
    tags=["Tickets"],
)


@router.post(
    "/",
    response_model=TicketResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_ticket(
    ticket_data: TicketCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ticket_service = TicketService(db)

    return ticket_service.create_ticket(
        ticket_data=ticket_data,
        customer_id=current_user.id,
    )


@router.get(
    "/",
    response_model=list[TicketResponse],
)
def get_my_tickets(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ticket_service = TicketService(db)

    return ticket_service.get_customer_tickets(
        customer_id=current_user.id,
    )


@router.get(
    "/{ticket_id}",
    response_model=TicketResponse,
)
def get_ticket_detail(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ticket_service = TicketService(db)

    ticket = ticket_service.get_ticket_by_id(ticket_id)

    if ticket is None or ticket.customer_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="工单不存在",
        )

    return ticket


@router.patch(
    "/{ticket_id}/status",
    response_model=TicketResponse,
)
def update_ticket_status(
    ticket_id: int,
    status_data: TicketStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    ticket_service = TicketService(db)

    try:
        ticket = ticket_service.update_ticket_status(
            ticket_id=ticket_id,
            new_status=status_data.status,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )

    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="工单不存在",
        )

    return ticket
