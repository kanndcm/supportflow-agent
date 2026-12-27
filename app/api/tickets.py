
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user, require_roles
from app.models.user import User
from app.schemas.ticket import (
    TicketCreate,
    TicketResponse,
    TicketStatusUpdate,
    TicketAssign,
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


@router.patch(
    "/{ticket_id}/assign",
    response_model=TicketResponse,
)
def assign_ticket(
    ticket_id: int,
    assign_data: TicketAssign,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    ticket_service = TicketService(db)

    try:
        ticket = ticket_service.assign_ticket(
            ticket_id=ticket_id,
            agent_id=assign_data.agent_id,
        )
    except LookupError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    if ticket is None:
        raise HTTPException(
            status_code=404,
            detail="工单不存在",
        )

    return ticket

@router.get("/assigned", response_model=list[TicketResponse])
def get_assigned_tickets(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("agent")),
):
    ticket_service = TicketService(db)

    return ticket_service.get_assigned_tickets(
        agent_id=current_user.id
    )
@router.get("/all", response_model=list[TicketResponse])
def get_all_tickets(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    ticket_service = TicketService(db)

    return ticket_service.get_all_tickets()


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

    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="工单不存在",
        )

    # 管理员可以查看所有工单
    is_admin = current_user.role == "admin"

    # 客户只能查看自己创建的工单
    is_owner = (
        current_user.role == "customer"
        and ticket.customer_id == current_user.id
    )

    # 客服只能查看分配给自己的工单
    is_assigned_agent = (
        current_user.role == "agent"
        and ticket.assigned_to_id == current_user.id
    )

    if not (is_admin or is_owner or is_assigned_agent):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="工单不存在",
        )

    return ticket


@router.patch("/{ticket_id}/status", response_model=TicketResponse)
def update_ticket_status(
    ticket_id: int,
    status_data: TicketStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ticket_service = TicketService(db)

    try:
        ticket = ticket_service.update_ticket_status(
            ticket_id=ticket_id,
            new_status=status_data.status,
            current_user=current_user,
        )
    except PermissionError as exc:
        raise HTTPException(
            status_code=403,
            detail=str(exc),
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    if ticket is None:
        raise HTTPException(
            status_code=404,
            detail="工单不存在",
        )

    return ticket
