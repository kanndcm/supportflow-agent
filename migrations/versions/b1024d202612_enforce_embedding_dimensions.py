"""enforce 1024 embedding dimensions

Revision ID: b1024d202612
Revises: 00acbf72531f
"""
from typing import Sequence, Union

from alembic import op
from pgvector.sqlalchemy import Vector

revision: str = "b1024d202612"
down_revision: Union[str, Sequence[str], None] = "00acbf72531f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        "knowledge_chunks",
        "embedding",
        existing_type=Vector(),
        type_=Vector(1024),
        postgresql_using="embedding::vector(1024)",
    )


def downgrade() -> None:
    op.alter_column(
        "knowledge_chunks",
        "embedding",
        existing_type=Vector(1024),
        type_=Vector(),
        postgresql_using="embedding::vector",
    )
