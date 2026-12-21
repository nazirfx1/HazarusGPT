"""Tenant (organization) model + billing-resolution tests — Phase 3 foundation.

DATABASE_URL must be set before any open_webui module is imported.
"""

import os
import tempfile

os.environ.setdefault('DATABASE_URL', f"sqlite:///{tempfile.mkdtemp()}/tenants_test.db")

import pytest
import pytest_asyncio

from open_webui.internal.db import Base, async_engine
from open_webui.models.agents import Agent, AgentExecution, AgentForm, AgentVersion, Agents
from open_webui.models.billing import Billing, Plan, Subscription, SubscriptionForm, UsageEvent
from open_webui.models.teams import Team, TeamMember
from open_webui.models.tenants import Tenant, TenantForm, TenantMember, Tenants

_TABLES = [
    Tenant.__table__,
    TenantMember.__table__,
    Plan.__table__,
    Subscription.__table__,
    UsageEvent.__table__,
    Team.__table__,
    TeamMember.__table__,
    Agent.__table__,
    AgentVersion.__table__,
    AgentExecution.__table__,
]


@pytest_asyncio.fixture
async def tenant_db():
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all, tables=_TABLES)
    await Billing.seed_plans()
    yield
    async with async_engine.begin() as conn:
        for table in reversed(_TABLES):
            await conn.execute(table.delete())


@pytest.mark.asyncio
async def test_create_makes_creator_owner(tenant_db):
    tenant = await Tenants.create(TenantForm(name='Acme', description='org'), 'user-1')
    assert tenant.name == 'Acme'
    members = await Tenants.list_members(tenant.id)
    assert len(members) == 1
    assert members[0].user_id == 'user-1' and members[0].role == 'owner'
    assert await Tenants.is_admin(tenant.id, 'user-1') is True


@pytest.mark.asyncio
async def test_list_for_user_scoped_to_membership(tenant_db):
    t1 = await Tenants.create(TenantForm(name='One'), 'user-1')
    t2 = await Tenants.create(TenantForm(name='Two'), 'user-2')
    await Tenants.add_member(t2.id, 'user-1', role='member')

    mine = await Tenants.list_for_user('user-1')
    assert {t.id for t in mine} == {t1.id, t2.id}
    assert [t.id for t in await Tenants.list_for_user('user-2')] == [t2.id]


@pytest.mark.asyncio
async def test_member_roles_and_admin_checks(tenant_db):
    tenant = await Tenants.create(TenantForm(name='Roles'), 'owner-1')
    await Tenants.add_member(tenant.id, 'admin-1', role='admin')
    await Tenants.add_member(tenant.id, 'member-1', role='member')

    assert await Tenants.get_member_role(tenant.id, 'admin-1') == 'admin'
    assert await Tenants.is_admin(tenant.id, 'admin-1') is True
    assert await Tenants.is_admin(tenant.id, 'member-1') is False
    assert await Tenants.is_member(tenant.id, 'member-1') is True
    assert await Tenants.is_member(tenant.id, 'outsider') is False


@pytest.mark.asyncio
async def test_add_member_idempotent_and_rejoin(tenant_db):
    tenant = await Tenants.create(TenantForm(name='Idem'), 'owner-1')
    first = await Tenants.add_member(tenant.id, 'u2', role='member')
    assert first is not None
    assert await Tenants.add_member(tenant.id, 'u2', role='member') is None  # duplicate

    await Tenants.remove_member(tenant.id, 'u2')
    rejoined = await Tenants.add_member(tenant.id, 'u2', role='admin')
    assert rejoined is not None and rejoined.role == 'admin'


@pytest.mark.asyncio
async def test_owner_cannot_be_removed(tenant_db):
    tenant = await Tenants.create(TenantForm(name='Owned'), 'owner-1')
    assert await Tenants.remove_member(tenant.id, 'owner-1') is False
    assert await Tenants.is_member(tenant.id, 'owner-1') is True


@pytest.mark.asyncio
async def test_invalid_role_rejected(tenant_db):
    tenant = await Tenants.create(TenantForm(name='BadRole'), 'owner-1')
    with pytest.raises(ValueError):
        await Tenants.add_member(tenant.id, 'u2', role='superuser')


@pytest.mark.asyncio
async def test_update_and_delete(tenant_db):
    tenant = await Tenants.create(TenantForm(name='Old'), 'owner-1')
    updated = await Tenants.update(tenant.id, TenantForm(name='New', description='d'))
    assert updated.name == 'New' and updated.description == 'd'
    assert await Tenants.delete(tenant.id) is True
    assert await Tenants.get(tenant.id) is None
    assert await Tenants.list_members(tenant.id) == []


@pytest.mark.asyncio
async def test_tenant_subscription_resolves_for_member(tenant_db):
    tenant = await Tenants.create(TenantForm(name='SubOrg'), 'owner-1')
    await Tenants.add_member(tenant.id, 'member-1', role='member')
    await Billing.upsert_subscription(
        SubscriptionForm(owner_type='tenant', owner_id=tenant.id, plan_id='business')
    )

    assert await Billing.resolve_owner('member-1') == ('tenant', tenant.id)
    # Personal subscription still wins.
    await Billing.upsert_subscription(
        SubscriptionForm(owner_type='user', owner_id='member-1', plan_id='pro')
    )
    assert await Billing.resolve_owner('member-1') == ('user', 'member-1')
    # Non-member unaffected.
    assert await Billing.resolve_owner('outsider') == ('user', 'outsider')


@pytest.mark.asyncio
async def test_agent_tenant_id_stored_and_scoped(tenant_db):
    """Cross-tenant isolation: 'tenant'-visibility agents are visible only to
    members of their tenant (ADR-003 reference resource scoping)."""
    org_a = await Tenants.create(TenantForm(name='OrgA'), 'owner-a')
    org_b = await Tenants.create(TenantForm(name='OrgB'), 'owner-b')
    await Tenants.add_member(org_a.id, 'member-a', role='member')

    agent = await Agents.create(
        AgentForm(name='OrgAgent', visibility='tenant', tenant_id=org_a.id), 'owner-a'
    )
    assert agent.tenant_id == org_a.id

    # Tenant member sees it; owner of a different tenant does not; outsider does not.
    member_ids = {a.id for a in await Agents.list('member-a', tenant_ids=[org_a.id])}
    assert agent.id in member_ids

    other_tenant_ids = {a.id for a in await Agents.list('owner-b', tenant_ids=[org_b.id])}
    assert agent.id not in other_tenant_ids

    outsider_ids = {a.id for a in await Agents.list('outsider', tenant_ids=[])}
    assert agent.id not in outsider_ids

    # Personal agents remain visible to their owner regardless of tenant_ids.
    personal = await Agents.create(AgentForm(name='Mine', visibility='private'), 'outsider')
    assert personal.id in {a.id for a in await Agents.list('outsider', tenant_ids=[])}


@pytest.mark.asyncio
async def test_agent_private_not_leaked_to_tenant(tenant_db):
    """tenant_id alone must not expose a private agent to other tenant members."""
    org = await Tenants.create(TenantForm(name='Org'), 'owner-1')
    await Tenants.add_member(org.id, 'member-1', role='member')

    private_agent = await Agents.create(
        AgentForm(name='Secret', visibility='private', tenant_id=org.id), 'owner-1'
    )
    member_ids = {a.id for a in await Agents.list('member-1', tenant_ids=[org.id])}
    assert private_agent.id not in member_ids
