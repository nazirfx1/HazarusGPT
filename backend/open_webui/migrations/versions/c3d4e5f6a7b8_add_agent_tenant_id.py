"""add tenant_id to agent

Revision ID: c3d4e5f6a7b8
Revises: f6a7b8c9d0e1
Create Date: 2026-12-22

Phase 3 multi-tenancy (ADR-003): agents are the first tenant-owned resource.
NULL tenant_id = personal scope; 'tenant' visibility shares with tenant members.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = 'c3d4e5f6a7b8'
down_revision: str | None = 'f6a7b8c9d0e1'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    if 'agent' not in inspector.get_table_names():
        return
    columns = [col['name'] for col in inspector.get_columns('agent')]
    if 'tenant_id' not in columns:
        op.add_column('agent', sa.Column('tenant_id', sa.Text(), nullable=True))


def downgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    if 'agent' in inspector.get_table_names():
        columns = [col['name'] for col in inspector.get_columns('agent')]
        if 'tenant_id' in columns:
            op.drop_column('agent', 'tenant_id')
