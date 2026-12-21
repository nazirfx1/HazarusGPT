"""add tenant tables

Revision ID: f6a7b8c9d0e1
Revises: d1e2f3a4b5c6
Create Date: 2026-12-21

Phase 3 SaaS & multi-tenancy: top-level organization entity + membership
(ADR-003). Resource-level tenant_id scoping lands per-resource later.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = 'f6a7b8c9d0e1'
down_revision: str | None = 'd1e2f3a4b5c6'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _exists(table: str) -> bool:
    return table in sa.inspect(op.get_bind()).get_table_names()


def upgrade() -> None:
    if not _exists('tenant'):
        op.create_table(
            'tenant',
            sa.Column('id', sa.Text(), primary_key=True, nullable=False),
            sa.Column('name', sa.Text(), nullable=False),
            sa.Column('owner_id', sa.Text(), nullable=False),
            sa.Column('description', sa.Text(), nullable=True),
            sa.Column('created_at', sa.BigInteger(), nullable=False),
            sa.Column('updated_at', sa.BigInteger(), nullable=False),
        )
        op.create_index('ix_tenant_owner', 'tenant', ['owner_id'])

    if not _exists('tenant_member'):
        op.create_table(
            'tenant_member',
            sa.Column('id', sa.Text(), primary_key=True, nullable=False),
            sa.Column('tenant_id', sa.Text(), nullable=False),
            sa.Column('user_id', sa.Text(), nullable=False),
            sa.Column('role', sa.Text(), nullable=False, server_default='member'),
            sa.Column('status', sa.Text(), nullable=False, server_default='joined'),
            sa.Column('created_at', sa.BigInteger(), nullable=False),
            sa.Column('updated_at', sa.BigInteger(), nullable=False),
            sa.UniqueConstraint('tenant_id', 'user_id', name='uq_tenant_member_tenant_user'),
        )
        op.create_index('ix_tenant_member_user', 'tenant_member', ['user_id'])


def downgrade() -> None:
    for table in ('tenant_member', 'tenant'):
        if _exists(table):
            op.drop_table(table)
