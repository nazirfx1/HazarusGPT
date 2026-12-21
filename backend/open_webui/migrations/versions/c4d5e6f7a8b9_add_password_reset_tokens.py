"""add password reset tokens

Revision ID: c4d5e6f7a8b9
Revises: c3d4e5f6a7b8
Create Date: 2026-12-22

Forgot-password flow: single-use expiring tokens (sha256-hashed at rest).
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = 'c4d5e6f7a8b9'
down_revision: str | None = 'c3d4e5f6a7b8'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _exists(table: str) -> bool:
    return table in sa.inspect(op.get_bind()).get_table_names()


def upgrade() -> None:
    if not _exists('password_reset_token'):
        op.create_table(
            'password_reset_token',
            sa.Column('id', sa.Text(), primary_key=True, nullable=False),
            sa.Column('user_id', sa.Text(), nullable=False),
            sa.Column('token_hash', sa.Text(), nullable=False),
            sa.Column('expires_at', sa.BigInteger(), nullable=False),
            sa.Column('used_at', sa.BigInteger(), nullable=True),
            sa.Column('created_at', sa.BigInteger(), nullable=False),
            sa.UniqueConstraint('token_hash', name='uq_password_reset_token_hash'),
        )
        op.create_index('ix_password_reset_token_user', 'password_reset_token', ['user_id'])


def downgrade() -> None:
    if _exists('password_reset_token'):
        op.drop_table('password_reset_token')
