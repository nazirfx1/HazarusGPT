"""Doc-level authorization tests for retrieval collection filtering.

Phase 5 gate: a document from an unauthorized collection must be
unretrievable. The choke point is
``open_webui.retrieval.utils.filter_accessible_collections`` /
``has_access_to_collection`` — every vector query must pass through it.

DATABASE_URL must be set before any open_webui module is imported, because
open_webui.env reads it at module load time.
"""

import os
import tempfile
import time
import uuid

os.environ.setdefault('DATABASE_URL', f"sqlite:///{tempfile.mkdtemp()}/retrieval_authz_test.db")

import pytest
import pytest_asyncio

from open_webui.internal.db import Base, async_engine, get_async_db
from open_webui.models.access_grants import AccessGrant
from open_webui.models.files import File
from open_webui.models.groups import Group, GroupMember
from open_webui.models.knowledge import Knowledge
from open_webui.models.users import UserModel
from open_webui.retrieval.utils import filter_accessible_collections, has_access_to_collection


@pytest_asyncio.fixture
async def authz_db():
    async with async_engine.begin() as conn:
        await conn.run_sync(
            Base.metadata.create_all,
            tables=[
                Knowledge.__table__,
                AccessGrant.__table__,
                Group.__table__,
                GroupMember.__table__,
                File.__table__,
            ],
        )
    yield
    async with async_engine.begin() as conn:
        for table in (
            AccessGrant.__table__,
            Knowledge.__table__,
            GroupMember.__table__,
            Group.__table__,
            File.__table__,
        ):
            await conn.execute(table.delete())


def _user(user_id: str, role: str = 'user') -> UserModel:
    now = int(time.time())
    return UserModel(
        id=user_id,
        email=f'{user_id}@example.com',
        name=user_id,
        role=role,
        created_at=now,
        updated_at=now,
        last_active_at=now,
    )


async def _make_knowledge(owner_id: str) -> str:
    kb_id = str(uuid.uuid4())
    now = int(time.time())
    async with get_async_db() as session:
        session.add(
            Knowledge(
                id=kb_id,
                user_id=owner_id,
                name='Private KB',
                description='',
                meta=None,
                created_at=now,
                updated_at=now,
            )
        )
        await session.commit()
    return kb_id


async def _grant_read(resource_id: str, principal_id: str, permission: str = 'read') -> None:
    async with get_async_db() as session:
        session.add(
            AccessGrant(
                id=str(uuid.uuid4()),
                resource_type='knowledge',
                resource_id=resource_id,
                principal_type='user',
                principal_id=principal_id,
                permission=permission,
                created_at=int(time.time()),
            )
        )
        await session.commit()


@pytest.mark.asyncio
async def test_knowledge_collection_denies_unrelated_user(authz_db):
    kb_id = await _make_knowledge('owner-1')
    assert await has_access_to_collection(kb_id, _user('intruder'), 'read') is False


@pytest.mark.asyncio
async def test_knowledge_collection_allows_owner(authz_db):
    kb_id = await _make_knowledge('owner-1')
    assert await has_access_to_collection(kb_id, _user('owner-1'), 'read') is True


@pytest.mark.asyncio
async def test_knowledge_collection_honors_read_grant_but_not_write(authz_db):
    kb_id = await _make_knowledge('owner-1')
    await _grant_read(kb_id, 'granted-user')
    assert await has_access_to_collection(kb_id, _user('granted-user'), 'read') is True
    assert await has_access_to_collection(kb_id, _user('granted-user'), 'write') is False


@pytest.mark.asyncio
async def test_knowledge_collection_denies_without_grant_even_for_write_owner_check(authz_db):
    kb_id = await _make_knowledge('owner-1')
    # A different user with no grant is denied for both access types.
    assert await has_access_to_collection(kb_id, _user('other'), 'write') is False


@pytest.mark.asyncio
async def test_system_collections_always_denied(authz_db):
    user = _user('u1')
    assert await has_access_to_collection('knowledge-bases', user, 'read') is False
    assert await has_access_to_collection('user-memory-other-user', user, 'read') is False
    assert await has_access_to_collection('web-search-other-user-abc', user, 'read') is False


@pytest.mark.asyncio
async def test_user_memory_collection_allows_only_owner(authz_db):
    user = _user('u1')
    assert await has_access_to_collection('user-memory-u1', user, 'read') is True


@pytest.mark.asyncio
async def test_unknown_collection_denied_by_default(authz_db):
    # ENABLE_RETRIEVAL_UNSCOPED_COLLECTIONS defaults to False: names that do
    # not resolve to a knowledge base are denied.
    assert await has_access_to_collection('no-such-collection', _user('u1'), 'read') is False


@pytest.mark.asyncio
async def test_file_collection_denied_when_file_inaccessible(authz_db):
    # A file-* collection for a nonexistent/inaccessible file must be denied.
    assert await has_access_to_collection('file-does-not-exist', _user('u1'), 'read') is False


@pytest.mark.asyncio
async def test_filter_accessible_collections_drops_denied_and_unsafe(authz_db):
    kb_id = await _make_knowledge('owner-1')
    user = _user('intruder')
    allowed = await filter_accessible_collections({kb_id, 'user-memory-intruder', 'bad name!'}, user, 'read')
    assert allowed == {'user-memory-intruder'}


@pytest.mark.asyncio
async def test_filter_accessible_collections_admin_bypass_returns_safe_names(authz_db):
    admin = _user('admin-1', role='admin')
    allowed = await filter_accessible_collections({'anything-goes', 'bad name!'}, admin, 'read')
    assert allowed == {'anything-goes'}
