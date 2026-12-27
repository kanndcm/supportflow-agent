from sqlalchemy.orm import Session

from app.models.ticket import Ticket
from app.repositories.ticket_repository import TicketRepository
from app.schemas.ticket import TicketCreate
from app.repositories.user_repository import UserRepository
from app.models.user import User
class TicketService:

    def __init__(self, db: Session):
        self.db = db
        self.ticket_repository = TicketRepository(db)
        self.user_repository = UserRepository(db)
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
            new_status: str,
            current_user: User,
    ) -> Ticket | None:
        # 1. 查询工单
        ticket = self.ticket_repository.get_by_id(ticket_id)

        if ticket is None:
            return None

        # 2. 检查操作者权限
        is_admin = current_user.role == "admin"

        is_assigned_agent = (
                current_user.role == "agent"
                and ticket.assigned_to_id == current_user.id
        )

        if not is_admin and not is_assigned_agent:
            raise PermissionError("权限不足")

        # 3. 检查工单状态流转是否合法
        allowed_transitions = {
            "open": ["in_progress"],
            "in_progress": ["resolved"],
            "resolved": ["closed"],
            "closed": [],
        }

        allowed_statuses = allowed_transitions[ticket.status]

        if new_status not in allowed_statuses:
            raise ValueError(
                f"不允许将工单状态从 {ticket.status} 修改为 {new_status}"
            )

        # 4. 更新状态
        return self.ticket_repository.update_status(
            ticket=ticket,
            new_status=new_status,
        )

    def get_assigned_tickets(self, agent_id: int) -> list[Ticket]:
        return self.ticket_repository.get_by_agent_id(agent_id)

    def get_all_tickets(self) -> list[Ticket]:
        return self.ticket_repository.get_all()
    def assign_ticket(
        self,
        ticket_id: int,
        agent_id: int,
    ) -> Ticket | None:

        # 1. 查询工单
        ticket = self.ticket_repository.get_by_id(ticket_id)

        if ticket is None:
            return None

        # 2. 查询被分配的用户
        agent = self.user_repository.get_by_id(agent_id)

        if agent is None:
            raise LookupError("指定的客服用户不存在")

        # 3. 检查用户角色
        if agent.role != "agent":
            raise ValueError("只能将工单分配给客服人员")

        # 4. 执行分配
        return self.ticket_repository.assign(
            ticket=ticket,
            agent_id=agent_id,
        )
