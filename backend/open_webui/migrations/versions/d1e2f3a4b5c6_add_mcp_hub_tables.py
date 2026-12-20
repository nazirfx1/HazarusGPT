"""add mcp hub tables

Revision ID: d1e2f3a4b5c6
Revises: b7e4a9c2f1d8
Create Date: 2026-12-21

MCP Hub persistence: encrypted credential vault, per-tool-call audit trail,
and per-user tool toggles.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = 'd1e2f3a4b5c6'
down_revision: str | None = 'b7e4a9c2f1d8'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _exists(table: str) -> bool:
    return table in sa.inspect(op.get_bind()).get_table_names()


def upgrade() -> None:
    if not _exists('mcp_credential'):
        op.create_table(
            'mcp_credential',
            sa.Column('id', sa.Text(), primary_key=True, nullable=False),
            sa.Column('user_id', sa.Text(), nullable=False),
            sa.Column('name', sa.Text(), nullable=False),
            sa.Column('auth_type', sa.Text(), nullable=False, server_default='headers'),
            sa.Column('secret', sa.Text(), nullable=False),
            sa.Column('created_at', sa.BigInteger(), nullable=False),
        )
        op.create_index('ix_mcp_credential_user_id', 'mcp_credential', ['user_id'])

    if not _exists('mcp_audit_event'):
        op.create_table(
            'mcp_audit_event',
            sa.Column('id', sa.Text(), primary_key=True, nullable=False),
            sa.Column('user_id', sa.Text(), nullable=True),
            sa.Column('server_id', sa.Text(), nullable=False),
            sa.Column('tool_name', sa.Text(), nullable=False),
            sa.Column('status', sa.Text(), nullable=False),
            sa.Column('error', sa.Text(), nullable=True),
            sa.Column('duration_ms', sa.BigInteger(), nullable=True),
            sa.Column('created_at', sa.BigInteger(), nullable=False),
        )
        op.create_index('ix_mcp_audit_event_user_id', 'mcp_audit_event', ['user_id'])
        op.create_index('ix_mcp_audit_event_server_id', 'mcp_audit_event', ['server_id'])
        op.create_index('ix_mcp_audit_event_created_at', 'mcp_audit_event', ['created_at'])

    if not _exists('mcp_tool_toggle'):
        op.create_table(
            'mcp_tool_toggle',
            sa.Column('id', sa.Text(), primary_key=True, nullable=False),
            sa.Column('user_id', sa.Text(), nullable=False),
            sa.Column('server_id', sa.Text(), nullable=False),
            sa.Column('tool_name', sa.Text(), nullable=False),
            sa.Column('enabled', sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column('created_at', sa.BigInteger(), nullable=False),
            sa.UniqueConstraint('user_id', 'server_id', 'tool_name', name='uq_mcp_tool_toggle'),
        )
        op.create_index('ix_mcp_tool_toggle_user_id', 'mcp_tool_toggle', ['user_id'])


def downgrade() -> None:
    for table in ('mcp_tool_toggle', 'mcp_audit_event', 'mcp_credential'):
        if _exists(table):
            op.drop_table(table)
