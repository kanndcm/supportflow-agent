
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.ticket_comment import TicketComment


class TicketCommentRepository:

    def __init__(self, db: Session):
        self.db = db

    # 创建评论
    def create(self, comment: TicketComment) -> TicketComment:
        self.db.add(comment)
        self.db.commit()
        self.db.refresh(comment)
        return comment

    # 根据工单 ID 查询所有评论
    def get_by_ticket_id(
        self,
        ticket_id: int
    ) -> list[TicketComment]:

        statement = (
            select(TicketComment)
            .where(TicketComment.ticket_id == ticket_id)
            .order_by(
                TicketComment.created_at.asc(),
                TicketComment.id.asc(),
            )
        )

        result = self.db.execute(statement)

        return list(result.scalars().all())
