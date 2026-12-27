
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.ticket import Ticket


class TicketRepository:

    def __init__(self, db: Session):
        self.db = db

    # 创建工单
    def create(self, ticket: Ticket) -> Ticket:
        self.db.add(ticket)
        self.db.commit()
        self.db.refresh(ticket)
        return ticket

    # 根据工单 ID 查询
    def get_by_id(self, ticket_id: int) -> Ticket | None:
        statement = select(Ticket).where(Ticket.id == ticket_id)
        result = self.db.execute(statement)
        return result.scalar_one_or_none()

    # 查询某个用户创建的所有工单
    def get_by_customer_id(self, customer_id: int) -> list[Ticket]:
        statement = (
            select(Ticket)
            .where(Ticket.customer_id == customer_id)
            .order_by(Ticket.created_at.desc())
        )
        result = self.db.execute(statement)
        return list(result.scalars().all())

    # 更新工单
    def update(self, ticket: Ticket) -> Ticket:
        self.db.commit()
        self.db.refresh(ticket)
        return ticket

    # 删除工单
    def delete(self, ticket: Ticket) -> None:
        self.db.delete(ticket)
        self.db.commit()
    # 更新工单状态
    def update_status(self, ticket: Ticket, new_status: str) -> Ticket:
        ticket.status = new_status
        self.db.commit()
        self.db.refresh(ticket)
        return ticket

    def get_by_agent_id(self, agent_id: int) -> list[Ticket]:
        statement = (
            select(Ticket)
            .where(Ticket.assigned_to_id == agent_id)
            .order_by(Ticket.created_at.desc())
        )

        result = self.db.execute(statement)
        return list(result.scalars().all())

    def get_all(self) -> list[Ticket]:
        statement = select(Ticket).order_by(
            Ticket.created_at.desc()
        )

        result = self.db.execute(statement)
        return list(result.scalars().all())
    def assign(self, ticket: Ticket, agent_id: int) -> Ticket:
        ticket.assigned_to_id = agent_id
        self.db.commit()
        self.db.refresh(ticket)
        return ticket
