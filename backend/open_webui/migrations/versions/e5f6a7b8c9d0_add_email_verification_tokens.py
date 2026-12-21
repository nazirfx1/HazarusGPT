"""add email verification tokens and user.email_verified

Revision ID: e5f6a7b8c9d0
Revises: c4d5e6f7a8b9
Create Date: 2026-12-22

Email verification flow: single-use expiring tokens (sha256-hashed at rest)
plus an email_verified flag on the user table.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = 'e5f6a7b8c9d0'
down_revision: str | None = 'c4d5e6f7a8b9'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _exists(table: str) -> bool:
    return table in sa.inspect(op.get_bind()).get_table_names()


def _has_column(table: str, column: str) -> bool:
    inspector = sa.inspect(op.get_bind())
    return column in {c['name'] for c in inspector.get_columns(table)}


def upgrade() -> None:
    if not _exists('email_verification_token'):
        op.create_table(
            'email_verification_token',
            sa.Column('id', sa.Text(), primary_key=True, nullable=False),
            sa.Column('user_id', sa.Text(), nullable=False),
            sa.Column('token_hash', sa.Text(), nullable=False, unique=True),
            sa.Column('expires_at', sa.BigInteger(), nullable=False),
            sa.Column('used_at', sa.BigInteger(), nullable=True),
            sa.Column('created_at', sa.BigInteger(), nullable=False),
        )
        op.create_index('ix_email_verification_token_user_id', 'email_verification_token', ['user_id'])
        op.create_index('ix_email_verification_token_token_hash', 'email_verification_token', ['token_hash'])

    if _exists('user') and not _has_column('user', 'email_verified'):
        op.add_column('user', sa.Column('email_verified', sa.Boolean(), nullable=True))


def downgrade() -> None:
    if _exists('user') and _has_column('user', 'email_verified'):
        op.drop_column('user', 'email_verified')
    if _exists('email_verification_token'):
        op.drop_table('email_verification_token')
