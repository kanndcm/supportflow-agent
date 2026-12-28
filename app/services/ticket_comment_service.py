from sqlalchemy.orm import Session

from app.models.ticket import Ticket
from app.models.ticket_comment import TicketComment
from app.models.user import User

from app.repositories.ticket_repository import TicketRepository
from app.repositories.ticket_comment_repository import TicketCommentRepository


class TicketCommentService:

    def __init__(self, db: Session):
        self.db = db
        self.ticket_repository = TicketRepository(db)
        self.comment_repository = TicketCommentRepository(db)

    def _get_accessible_ticket(
        self,
        ticket_id: int,
        current_user: User,
    ) -> Ticket:
        """查询工单，并检查当前用户是否有权访问。"""

        ticket = self.ticket_repository.get_by_id(ticket_id)

        if ticket is None:
            raise LookupError("工单不存在")

        is_admin = current_user.role == "admin"

        is_owner = (
            current_user.role == "customer"
            and ticket.customer_id == current_user.id
        )

        is_assigned_agent = (
            current_user.role == "agent"
            and ticket.assigned_to_id == current_user.id
        )

        if not (is_admin or is_owner or is_assigned_agent):
            raise LookupError("工单不存在")

        return ticket

    def create_comment(
        self,
        ticket_id: int,
        content: str,
        current_user: User,
    ) -> TicketComment:
        """在有权限访问的工单下创建评论。"""

        ticket = self._get_accessible_ticket(
            ticket_id=ticket_id,
            current_user=current_user,
        )

        comment = TicketComment(
            ticket_id=ticket.id,
            user_id=current_user.id,
            content=content,
        )

        return self.comment_repository.create(comment)

    def get_comments(
        self,
        ticket_id: int,
        current_user: User,
    ) -> list[TicketComment]:
        """查询有权限访问的工单的全部评论。"""

        ticket = self._get_accessible_ticket(
            ticket_id=ticket_id,
            current_user=current_user,
        )

        return self.comment_repository.get_by_ticket_id(ticket.id)