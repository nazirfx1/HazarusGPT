"""add deleted_user tombstone table

Revision ID: f7a8b9c0d1e2
Revises: e5f6a7b8c9d0
Create Date: 2026-12-22

Preserves email + OAuth provider/sub of hard-deleted users so the same
identity cannot silently re-register via signup or OAuth login.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = 'f7a8b9c0d1e2'
down_revision: str | None = 'e5f6a7b8c9d0'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _exists(table: str) -> bool:
    return table in sa.inspect(op.get_bind()).get_table_names()


def upgrade() -> None:
    if _exists('deleted_user'):
        return
    op.create_table(
        'deleted_user',
        sa.Column('id', sa.String(), primary_key=True),
        sa.Column('email', sa.String(), nullable=False),
        sa.Column('name', sa.Text(), nullable=True),
        sa.Column('oauth', sa.JSON(), nullable=True),
        sa.Column('deleted_by', sa.String(), nullable=True),
        sa.Column('created_at', sa.BigInteger(), nullable=False),
    )
    op.create_index('ix_deleted_user_email', 'deleted_user', ['email'])


def downgrade() -> None:
    if _exists('deleted_user'):
        op.drop_index('ix_deleted_user_email', table_name='deleted_user')
        op.drop_table('deleted_user')
