"""Agent permission and lifecycle tests (Phase 8 security suite).

Covers the agent authorization model: visibility scoping (private/team/
public), owner-only mutation, version snapshots, and execution lifecycle.

DATABASE_URL must be set before any open_webui module is imported.
"""

import os
import tempfile
import uuid

os.environ.setdefault('DATABASE_URL', f"sqlite:///{tempfile.mkdtemp()}/agent_perms_test.db")

import pytest
import pytest_asyncio

from open_webui.internal.db import Base, async_engine, get_async_db
from open_webui.models.agents import Agent, AgentExecution, AgentForm, AgentVersion, Agents
from open_webui.models.teams import Team, TeamMember

_TABLES = [Agent.__table__, AgentVersion.__table__, AgentExecution.__table__, Team.__table__, TeamMember.__table__]


@pytest_asyncio.fixture
async def agent_db():
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all, tables=_TABLES)
    yield
    async with async_engine.begin() as conn:
        for table in reversed(_TABLES):
            await conn.execute(table.delete())


def _form(name='Agent', **overrides) -> AgentForm:
    return AgentForm(**{'name': name, 'instructions': 'Do things.', **overrides})


async def _team_with_member(team_id: str, owner_id: str, member_id: str) -> None:
    async with get_async_db() as session:
        session.add(Team(id=team_id, name='T', user_id=owner_id, created_at=1, updated_at=1))
        session.add(
            TeamMember(
                id=str(uuid.uuid4()), team_id=team_id, user_id=owner_id,
                role='owner', status='joined', created_at=1, updated_at=1,
            )
        )
        session.add(
            TeamMember(
                id=str(uuid.uuid4()), team_id=team_id, user_id=member_id,
                role='member', status='joined', created_at=1, updated_at=1,
            )
        )
        await session.commit()


class _User:
    """Minimal stand-in for UserModel — _can_access only reads id/role."""

    def __init__(self, user_id: str, role: str = 'user'):
        self.id = user_id
        self.role = role


@pytest.mark.asyncio
async def test_private_agent_invisible_to_other_users(agent_db):
    agent = await Agents.create(_form('Private'), 'owner-1')
    mine = await Agents.list('owner-1')
    theirs = await Agents.list('intruder')
    assert [a.id for a in mine] == [agent.id]
    assert [a.id for a in theirs] == []


@pytest.mark.asyncio
async def test_public_agent_visible_to_everyone(agent_db):
    agent = await Agents.create(_form('Public', visibility='public'), 'owner-1')
    assert agent.id in [a.id for a in await Agents.list('intruder')]


@pytest.mark.asyncio
async def test_team_agent_scoped_to_team_members(agent_db):
    team_id = 'team-1'
    await _team_with_member(team_id, 'owner-1', 'member-1')
    agent = await Agents.create(_form('TeamAgent', visibility='team', team_id=team_id), 'owner-1')

    # Without a team filter the member does not see another user's team agent.
    assert agent.id not in [a.id for a in await Agents.list('member-1')]
    # With the verified team scope it is visible.
    team_list = await Agents.list('member-1', team_id=team_id)
    assert agent.id in [a.id for a in team_list]


@pytest.mark.asyncio
async def test_non_owner_cannot_update_delete_or_disable(agent_db):
    agent = await Agents.create(_form('Mine'), 'owner-1')
    assert await Agents.update(agent.id, _form('Hijacked'), 'intruder') is None
    assert await Agents.set_status(agent.id, 'disabled', 'intruder') is False
    assert await Agents.delete(agent.id, 'intruder') is False
    # Owner still can.
    assert (await Agents.update(agent.id, _form('Renamed'), 'owner-1')).name == 'Renamed'
    assert await Agents.set_status(agent.id, 'disabled', 'owner-1') is True
    assert await Agents.delete(agent.id, 'owner-1') is True


@pytest.mark.asyncio
async def test_archived_agents_excluded_from_list(agent_db):
    agent = await Agents.create(_form('Doomed'), 'owner-1')
    await Agents.set_status(agent.id, 'archived', 'owner-1')
    assert agent.id not in [a.id for a in await Agents.list('owner-1')]


@pytest.mark.asyncio
async def test_versions_snapshot_on_create_and_update(agent_db):
    agent = await Agents.create(_form('Versioned', instructions='v1 instructions'), 'owner-1')
    await Agents.update(agent.id, _form('Versioned', instructions='v2 instructions'), 'owner-1')

    versions = await Agents.list_versions(agent.id)
    assert sorted(v.version for v in versions) == [1, 2]
    by_version = {v.version: v.snapshot['instructions'] for v in versions}
    assert by_version == {1: 'v1 instructions', 2: 'v2 instructions'}


@pytest.mark.asyncio
async def test_execution_lifecycle(agent_db):
    agent = await Agents.create(_form('Runner'), 'owner-1')
    execution = await Agents.record_execution(agent.id, 'owner-1')
    assert execution.status == 'running'

    assert await Agents.attach_chat(execution.id, 'chat-1') is True
    assert await Agents.finish_execution(
        execution.id, 'completed', tokens_in=10, tokens_out=20, cost_micros=5
    ) is True

    executions = await Agents.list_executions(agent.id)
    assert len(executions) == 1
    done = executions[0]
    assert done.status == 'completed'
    assert done.chat_id == 'chat-1'
    assert done.tokens_in == 10 and done.tokens_out == 20 and done.cost_micros == 5
    assert done.finished_at is not None


@pytest.mark.asyncio
async def test_failed_execution_records_error(agent_db):
    agent = await Agents.create(_form('Fragile'), 'owner-1')
    execution = await Agents.record_execution(agent.id, 'owner-1')
    await Agents.finish_execution(execution.id, 'failed', error='pipeline_error')
    done = (await Agents.list_executions(agent.id))[0]
    assert done.status == 'failed' and done.error == 'pipeline_error'


@pytest.mark.asyncio
async def test_router_can_access_visibility_rules(agent_db):
    """Exercise the router-level _can_access used by get/execute/versions/executions."""
    from open_webui.routers.agents import _can_access

    team_id = 'team-2'
    await _team_with_member(team_id, 'owner-1', 'member-1')

    private_agent = await Agents.create(_form('Priv'), 'owner-1')
    public_agent = await Agents.create(_form('Pub', visibility='public'), 'owner-1')
    team_agent = await Agents.create(_form('Team', visibility='team', team_id=team_id), 'owner-1')

    assert await _can_access(private_agent, _User('owner-1')) is True
    assert await _can_access(private_agent, _User('intruder')) is False
    assert await _can_access(public_agent, _User('intruder')) is True
    assert await _can_access(team_agent, _User('member-1')) is True
    assert await _can_access(team_agent, _User('outsider')) is False


@pytest.mark.asyncio
async def test_delete_cascades_versions_and_executions(agent_db):
    agent = await Agents.create(_form('Ephemeral'), 'owner-1')
    await Agents.record_execution(agent.id, 'owner-1')
    assert await Agents.delete(agent.id, 'owner-1') is True
    assert await Agents.list_versions(agent.id) == []
    assert await Agents.list_executions(agent.id) == []
