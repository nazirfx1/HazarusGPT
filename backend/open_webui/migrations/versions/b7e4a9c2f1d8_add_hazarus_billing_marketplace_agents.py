"""add billing, marketplace and agent studio tables

Revision ID: b7e4a9c2f1d8
Revises: a8c3e5f2d917
Create Date: 2026-12-20 16:00:00

Hazarus AIE Phase 4/6/7 foundations: subscription plans and usage metering,
marketplace listings/installs, and the agent studio (agents, versions, executions).
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = 'b7e4a9c2f1d8'
down_revision: str | None = 'a8c3e5f2d917'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _exists(table: str) -> bool:
    return table in sa.inspect(op.get_bind()).get_table_names()


def upgrade() -> None:
    if not _exists('plan'):
        op.create_table(
            'plan',
            sa.Column('id', sa.Text(), primary_key=True, nullable=False),
            sa.Column('name', sa.Text(), nullable=False),
            sa.Column('description', sa.Text(), nullable=True),
            sa.Column('quotas', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('is_public', sa.Text(), nullable=False, server_default='true'),
            sa.Column('created_at', sa.BigInteger(), nullable=False),
            sa.Column('updated_at', sa.BigInteger(), nullable=False),
        )

    if not _exists('subscription'):
        op.create_table(
            'subscription',
            sa.Column('id', sa.Text(), primary_key=True, nullable=False),
            sa.Column('owner_type', sa.Text(), nullable=False),
            sa.Column('owner_id', sa.Text(), nullable=False),
            sa.Column('plan_id', sa.Text(), nullable=False),
            sa.Column('status', sa.Text(), nullable=False, server_default='active'),
            sa.Column('provider', sa.Text(), nullable=True),
            sa.Column('provider_subscription_id', sa.Text(), nullable=True),
            sa.Column('current_period_start', sa.BigInteger(), nullable=True),
            sa.Column('current_period_end', sa.BigInteger(), nullable=True),
            sa.Column('cancel_at_period_end', sa.Text(), nullable=False, server_default='false'),
            sa.Column('created_at', sa.BigInteger(), nullable=False),
            sa.Column('updated_at', sa.BigInteger(), nullable=False),
        )
        op.create_index('ix_subscription_owner', 'subscription', ['owner_type', 'owner_id'])

    if not _exists('usage_event'):
        op.create_table(
            'usage_event',
            sa.Column('id', sa.Text(), primary_key=True, nullable=False),
            sa.Column('owner_type', sa.Text(), nullable=False),
            sa.Column('owner_id', sa.Text(), nullable=False),
            sa.Column('user_id', sa.Text(), nullable=True),
            sa.Column('resource', sa.Text(), nullable=False),
            sa.Column('units', sa.Text(), nullable=False, server_default='1'),
            sa.Column('cost_micros', sa.Text(), nullable=False, server_default='0'),
            sa.Column('model', sa.Text(), nullable=True),
            sa.Column('metadata', sa.Text(), nullable=True),
            sa.Column('idempotency_key', sa.Text(), nullable=True),
            sa.Column('created_at', sa.BigInteger(), nullable=False),
            sa.UniqueConstraint('idempotency_key', name='uq_usage_event_idempotency'),
        )
        op.create_index('ix_usage_event_owner_created', 'usage_event', ['owner_type', 'owner_id', 'created_at'])
        op.create_index('ix_usage_event_resource_created', 'usage_event', ['resource', 'created_at'])

    if not _exists('marketplace_listing'):
        op.create_table(
            'marketplace_listing',
            sa.Column('id', sa.Text(), primary_key=True, nullable=False),
            sa.Column('resource_type', sa.Text(), nullable=False),
            sa.Column('resource_id', sa.Text(), nullable=False),
            sa.Column('publisher_id', sa.Text(), nullable=False),
            sa.Column('team_id', sa.Text(), nullable=True),
            sa.Column('name', sa.Text(), nullable=False),
            sa.Column('description', sa.Text(), nullable=True),
            sa.Column('category', sa.Text(), nullable=True),
            sa.Column('version', sa.Text(), nullable=False, server_default='1.0.0'),
            sa.Column('status', sa.Text(), nullable=False, server_default='draft'),
            sa.Column('review_status', sa.Text(), nullable=False, server_default='pending'),
            sa.Column('downloads', sa.Text(), nullable=False, server_default='0'),
            sa.Column('created_at', sa.BigInteger(), nullable=False),
            sa.Column('updated_at', sa.BigInteger(), nullable=False),
        )
        op.create_index('ix_marketplace_listing_status_type', 'marketplace_listing', ['status', 'resource_type'])

    if not _exists('marketplace_install'):
        op.create_table(
            'marketplace_install',
            sa.Column('id', sa.Text(), primary_key=True, nullable=False),
            sa.Column('listing_id', sa.Text(), nullable=False),
            sa.Column('user_id', sa.Text(), nullable=False),
            sa.Column('team_id', sa.Text(), nullable=True),
            sa.Column('installed_resource_id', sa.Text(), nullable=True),
            sa.Column('created_at', sa.BigInteger(), nullable=False),
            sa.UniqueConstraint('listing_id', 'user_id', 'team_id', name='uq_marketplace_install'),
        )
        op.create_index('ix_marketplace_install_listing', 'marketplace_install', ['listing_id'])

    if not _exists('agent'):
        op.create_table(
            'agent',
            sa.Column('id', sa.Text(), primary_key=True, nullable=False),
            sa.Column('user_id', sa.Text(), nullable=False),
            sa.Column('team_id', sa.Text(), nullable=True),
            sa.Column('name', sa.Text(), nullable=False),
            sa.Column('description', sa.Text(), nullable=True),
            sa.Column('instructions', sa.Text(), nullable=False, server_default=''),
            sa.Column('model_id', sa.Text(), nullable=True),
            sa.Column('tools', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('knowledge_ids', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('skill_ids', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('max_steps', sa.Text(), nullable=False, server_default='20'),
            sa.Column('max_cost_micros', sa.Text(), nullable=False, server_default='0'),
            sa.Column('memory_enabled', sa.Text(), nullable=False, server_default='false'),
            sa.Column('visibility', sa.Text(), nullable=False, server_default='private'),
            sa.Column('status', sa.Text(), nullable=False, server_default='active'),
            sa.Column('version', sa.Text(), nullable=False, server_default='1'),
            sa.Column('template_id', sa.Text(), nullable=True),
            sa.Column('created_at', sa.BigInteger(), nullable=False),
            sa.Column('updated_at', sa.BigInteger(), nullable=False),
        )
        op.create_index('ix_agent_owner', 'agent', ['user_id', 'team_id'])
        op.create_index('ix_agent_visibility', 'agent', ['visibility', 'status'])

    if not _exists('agent_version'):
        op.create_table(
            'agent_version',
            sa.Column('id', sa.Text(), primary_key=True, nullable=False),
            sa.Column('agent_id', sa.Text(), nullable=False),
            sa.Column('version', sa.Text(), nullable=False),
            sa.Column('snapshot', sa.Text(), nullable=False),
            sa.Column('created_by', sa.Text(), nullable=False),
            sa.Column('created_at', sa.BigInteger(), nullable=False),
        )
        op.create_index('ix_agent_version_agent', 'agent_version', ['agent_id', 'version'])

    if not _exists('agent_execution'):
        op.create_table(
            'agent_execution',
            sa.Column('id', sa.Text(), primary_key=True, nullable=False),
            sa.Column('agent_id', sa.Text(), nullable=False),
            sa.Column('user_id', sa.Text(), nullable=False),
            sa.Column('chat_id', sa.Text(), nullable=True),
            sa.Column('status', sa.Text(), nullable=False, server_default='running'),
            sa.Column('error', sa.Text(), nullable=True),
            sa.Column('tokens_in', sa.Text(), nullable=True),
            sa.Column('tokens_out', sa.Text(), nullable=True),
            sa.Column('cost_micros', sa.Text(), nullable=True),
            sa.Column('created_at', sa.BigInteger(), nullable=False),
            sa.Column('finished_at', sa.BigInteger(), nullable=True),
        )
        op.create_index('ix_agent_execution_agent_created', 'agent_execution', ['agent_id', 'created_at'])


def downgrade() -> None:
    for table in (
        'agent_execution',
        'agent_version',
        'agent',
        'marketplace_install',
        'marketplace_listing',
        'usage_event',
        'subscription',
        'plan',
    ):
        if _exists(table):
            op.drop_table(table)
