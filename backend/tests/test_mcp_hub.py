"""MCP Hub + team-scoped billing tests.

DATABASE_URL must be set before any open_webui module is imported.
"""

import os
import tempfile
import uuid

os.environ.setdefault('DATABASE_URL', f"sqlite:///{tempfile.mkdtemp()}/mcp_hub_test.db")

import pytest
import pytest_asyncio

from open_webui.internal.db import Base, async_engine, get_async_db
from open_webui.models.billing import Billing, Plan, Subscription, SubscriptionForm, UsageEvent
from open_webui.models.mcp_hub import (
    McpAuditEvent,
    McpCredential,
    McpCredentialForm,
    McpHub,
    McpToolToggle,
)
from open_webui.models.teams import Team, TeamMember

_TABLES = [
    McpCredential.__table__,
    McpAuditEvent.__table__,
    McpToolToggle.__table__,
    Plan.__table__,
    Subscription.__table__,
    UsageEvent.__table__,
    Team.__table__,
    TeamMember.__table__,
]


@pytest_asyncio.fixture
async def hub_db():
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all, tables=_TABLES)
    await Billing.seed_plans()
    yield
    async with async_engine.begin() as conn:
        for table in reversed(_TABLES):
            await conn.execute(table.delete())


@pytest.mark.asyncio
async def test_credential_roundtrip_bearer(hub_db):
    cred = await McpHub.create_credential(
        'u1', McpCredentialForm(name='vault', auth_type='bearer', secret={'key': 'tok123'})
    )
    headers = await McpHub.credential_headers(cred.id)
    assert headers == {'Authorization': 'Bearer tok123'}


@pytest.mark.asyncio
async def test_credential_roundtrip_headers(hub_db):
    cred = await McpHub.create_credential(
        'u1', McpCredentialForm(name='hdrs', auth_type='headers', secret={'X-Api-Key': 'abc', 'X-Tenant': 't1'})
    )
    headers = await McpHub.credential_headers(cred.id)
    assert headers == {'X-Api-Key': 'abc', 'X-Tenant': 't1'}
    # Secrets must never appear in list output.
    listed = await McpHub.list_credentials('u1')
    assert listed[0].model_dump() == cred.model_dump()


@pytest.mark.asyncio
async def test_credential_missing_returns_empty(hub_db):
    assert await McpHub.credential_headers('nope') == {}


@pytest.mark.asyncio
async def test_toggle_default_enabled_then_disabled(hub_db):
    assert await McpHub.is_tool_enabled('u1', 'srv', 'tool_a') is True
    await McpHub.set_toggle('u1', 'srv', 'tool_a', False)
    assert await McpHub.is_tool_enabled('u1', 'srv', 'tool_a') is False
    # Other users unaffected.
    assert await McpHub.is_tool_enabled('u2', 'srv', 'tool_a') is True
    toggles = await McpHub.list_toggles('u1', server_id='srv')
    assert toggles == [{'server_id': 'srv', 'tool_name': 'tool_a', 'enabled': False}]


@pytest.mark.asyncio
async def test_credential_secret_encrypted_at_rest(hub_db):
    """Vault secrets must be Fernet ciphertext in the DB, and tampering must fail closed."""
    from sqlalchemy import update

    cred = await McpHub.create_credential(
        'u1', McpCredentialForm(name='vault', auth_type='bearer', secret={'key': 'supersecret-token'})
    )
    async with get_async_db() as session:
        row = await session.get(McpCredential, cred.id)
        assert 'supersecret-token' not in row.secret
        assert not row.secret.strip().startswith('{')

    # Tampered ciphertext must not decrypt into headers.
    async with get_async_db() as session:
        await session.execute(
            update(McpCredential).where(McpCredential.id == cred.id).values(secret='not-valid-fernet')
        )
        await session.commit()
    assert await McpHub.credential_headers(cred.id) == {}


@pytest.mark.asyncio
async def test_audit_record_and_list(hub_db):
    await McpHub.record_audit('u1', 'srv', 'tool_a', 'ok', duration_ms=12)
    await McpHub.record_audit('u2', 'srv', 'tool_b', 'error', error='boom')
    mine = await McpHub.list_audit(user_id='u1')
    assert len(mine) == 1 and mine[0].tool_name == 'tool_a' and mine[0].status == 'ok'
    all_events = await McpHub.list_audit()
    assert len(all_events) == 2


async def _add_team_member(team_id: str, user_id: str) -> None:
    async with get_async_db() as session:
        session.add(
            TeamMember(
                id=str(uuid.uuid4()),
                team_id=team_id,
                user_id=user_id,
                role='member',
                status='joined',
                created_at=1,
                updated_at=1,
            )
        )
        await session.commit()


@pytest.mark.asyncio
async def test_team_subscription_receives_member_usage(hub_db):
    team_id = 'team-1'
    async with get_async_db() as session:
        session.add(Team(id=team_id, name='T', user_id='owner', created_at=1, updated_at=1))
        await session.commit()
    await _add_team_member(team_id, 'member-1')
    await Billing.upsert_subscription(SubscriptionForm(owner_type='team', owner_id=team_id, plan_id='business'))

    assert await Billing.resolve_owner('member-1') == ('team', team_id)

    await Billing.record_user_usage('member-1', 'agent_execution', units=1)
    async with get_async_db() as session:
        from sqlalchemy import select

        row = (await session.execute(select(UsageEvent))).scalars().one()
        assert row.owner_type == 'team' and row.owner_id == team_id and row.user_id == 'member-1'


@pytest.mark.asyncio
async def test_personal_subscription_wins_over_team(hub_db):
    team_id = 'team-2'
    async with get_async_db() as session:
        session.add(Team(id=team_id, name='T2', user_id='owner', created_at=1, updated_at=1))
        await session.commit()
    await _add_team_member(team_id, 'member-2')
    await Billing.upsert_subscription(SubscriptionForm(owner_type='team', owner_id=team_id, plan_id='business'))
    await Billing.upsert_subscription(SubscriptionForm(owner_type='user', owner_id='member-2', plan_id='pro'))

    assert await Billing.resolve_owner('member-2') == ('user', 'member-2')
