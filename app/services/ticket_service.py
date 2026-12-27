from sqlalchemy.orm import Session

from app.models.ticket import Ticket
from app.repositories.ticket_repository import TicketRepository
from app.schemas.ticket import TicketCreate


class TicketService:

    def __init__(self, db: Session):
        self.ticket_repository = TicketRepository(db)

    # 创建工单
    def create_ticket(
        self,
        ticket_data: TicketCreate,
        customer_id: int
    ) -> Ticket:

        ticket = Ticket(
            **ticket_data.model_dump(),
            customer_id=customer_id
        )

        return self.ticket_repository.create(ticket)

    # 根据工单 ID 查询
    def get_ticket_by_id(self, ticket_id: int) -> Ticket | None:
        return self.ticket_repository.get_by_id(ticket_id)

    # 查询用户创建的所有工单
    def get_customer_tickets(self, customer_id: int) -> list[Ticket]:
        return self.ticket_repository.get_by_customer_id(customer_id)
    # 更新工单状态
    def update_ticket_status(
        self,
        ticket_id: int,
        new_status: str
    ) -> Ticket | None:

        # 先查询工单
        ticket = self.ticket_repository.get_by_id(ticket_id)

        # 工单不存在
        if ticket is None:
            return None

        # 定义允许的状态流转
        allowed_transitions = {
            "open": ["in_progress"],
            "in_progress": ["resolved"],
            "resolved": ["closed"],
            "closed": []
        }

        # 获取当前状态允许进入的下一个状态
        allowed_statuses = allowed_transitions[ticket.status]

        # 检查状态流转是否合法
        if new_status not in allowed_statuses:
            raise ValueError(
                f"不允许将工单状态从 {ticket.status} 修改为 {new_status}"
            )

        # 合法时才更新数据库
        return self.ticket_repository.update_status(
            ticket=ticket,
            new_status=new_status
        )
