"""Bulk user admin action tests.

DATABASE_URL must be set before any open_webui module is imported, because
open_webui.env reads it at module load time.
"""

import os
import tempfile

os.environ.setdefault('DATABASE_URL', f"sqlite:///{tempfile.mkdtemp()}/bulk_test.db")

from types import SimpleNamespace

import pytest
import pytest_asyncio

from open_webui.internal.db import Base, async_engine
from open_webui.models.deleted_users import DeletedUser
from open_webui.models.users import User, UserBulkForm, Users
from open_webui.routers.users import apply_bulk_user_action


@pytest_asyncio.fixture
async def bulk_db():
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all, tables=[User.__table__, DeletedUser.__table__])
    yield
    async with async_engine.begin() as conn:
        await conn.execute(User.__table__.delete())
        await conn.execute(DeletedUser.__table__.delete())


async def _seed(user_id: str, role: str = 'user', email: str | None = None):
    await Users.insert_new_user(id=user_id, name=user_id, email=email or f'{user_id}@x.com', role=role)


@pytest.mark.asyncio
async def test_bulk_archive(bulk_db):
    await _seed('root', role='admin')  # earliest user = protected primary admin
    await _seed('a1')
    await _seed('a2')
    actor = SimpleNamespace(id='admin-1')

    results = await apply_bulk_user_action(
        None, actor, UserBulkForm(action='archive', user_ids=['a1', 'a2']), None
    )

    assert [r['ok'] for r in results] == [True, True]
    assert (await Users.get_user_by_id('a1')).archived_at is not None
    assert (await Users.get_user_by_id('a2')).archived_at is not None


@pytest.mark.asyncio
async def test_bulk_restore(bulk_db):
    import time

    await _seed('root', role='admin')
    await _seed('r1')
    await Users.set_archived('r1', 'admin-1')
    actor = SimpleNamespace(id='admin-1')

    results = await apply_bulk_user_action(
        None, actor, UserBulkForm(action='restore', user_ids=['r1']), None
    )

    assert results[0]['ok'] is True
    assert (await Users.get_user_by_id('r1')).archived_at is None


@pytest.mark.asyncio
async def test_bulk_delete_writes_tombstone(bulk_db):
    from open_webui.models.deleted_users import DeletedUsers

    await _seed('root', role='admin')
    await _seed('d1', email='gone@x.com')
    actor = SimpleNamespace(id='admin-1')

    results = await apply_bulk_user_action(
        None, actor, UserBulkForm(action='delete', user_ids=['d1']), None
    )

    assert results[0]['ok'] is True
    assert await Users.get_user_by_id('d1') is None
    assert await DeletedUsers.is_blocked('gone@x.com') is True


@pytest.mark.asyncio
async def test_bulk_delete_self_and_sibling(bulk_db):
    await _seed('me')
    await _seed('other')
    actor = SimpleNamespace(id='me')

    results = await apply_bulk_user_action(
        None, actor, UserBulkForm(action='delete', user_ids=['me', 'other']), None
    )

    by_id = {r['id']: r for r in results}
    assert by_id['me']['ok'] is False
    assert by_id['other']['ok'] is True
    assert await Users.get_user_by_id('me') is not None
    assert await Users.get_user_by_id('other') is None


@pytest.mark.asyncio
async def test_bulk_delete_primary_admin_target_rejected(bulk_db):
    # First created user is the primary admin.
    await _seed('first', role='admin')
    await _seed('second-admin', role='admin')
    await _seed('third', role='user')
    actor = SimpleNamespace(id='second-admin')

    results = await apply_bulk_user_action(
        None, actor, UserBulkForm(action='delete', user_ids=['first', 'third']), None
    )

    by_id = {r['id']: r for r in results}
    assert by_id['first']['ok'] is False
    assert by_id['third']['ok'] is True


@pytest.mark.asyncio
async def test_bulk_delete_admin_by_primary_admin_allowed(bulk_db):
    await _seed('first', role='admin')
    await _seed('second-admin', role='admin')
    actor = SimpleNamespace(id='first')

    results = await apply_bulk_user_action(
        None, actor, UserBulkForm(action='delete', user_ids=['second-admin']), None
    )

    assert results[0]['ok'] is True
    assert await Users.get_user_by_id('second-admin') is None


@pytest.mark.asyncio
async def test_bulk_delete_admin_by_non_primary_admin_rejected(bulk_db):
    await _seed('first', role='admin')
    await _seed('second-admin', role='admin')
    await _seed('third-admin', role='admin')
    actor = SimpleNamespace(id='second-admin')

    results = await apply_bulk_user_action(
        None, actor, UserBulkForm(action='delete', user_ids=['third-admin']), None
    )

    assert results[0]['ok'] is False
    assert await Users.get_user_by_id('third-admin') is not None


@pytest.mark.asyncio
async def test_bulk_set_role(bulk_db):
    await _seed('p1', role='pending')
    actor = SimpleNamespace(id='admin-1')

    results = await apply_bulk_user_action(
        None, actor, UserBulkForm(action='set_role', user_ids=['p1'], role='user'), None
    )

    assert results[0]['ok'] is True
    assert (await Users.get_user_by_id('p1')).role == 'user'


@pytest.mark.asyncio
async def test_bulk_set_role_invalid(bulk_db):
    await _seed('p2', role='pending')
    actor = SimpleNamespace(id='admin-1')

    results = await apply_bulk_user_action(
        None, actor, UserBulkForm(action='set_role', user_ids=['p2'], role='superadmin'), None
    )

    assert results[0]['ok'] is False
    assert (await Users.get_user_by_id('p2')).role == 'pending'


@pytest.mark.asyncio
async def test_bulk_unknown_user(bulk_db):
    actor = SimpleNamespace(id='admin-1')

    results = await apply_bulk_user_action(
        None, actor, UserBulkForm(action='archive', user_ids=['ghost']), None
    )

    assert results[0]['ok'] is False
    assert results[0]['error']
