"""Admin user directory stats tests.

DATABASE_URL must be set before any open_webui module is imported, because
open_webui.env reads it at module load time.
"""

import os
import tempfile
import time

os.environ.setdefault('DATABASE_URL', f"sqlite:///{tempfile.mkdtemp()}/stats_test.db")

import pytest
import pytest_asyncio
from sqlalchemy import update

from open_webui.internal.db import Base, async_engine
from open_webui.models.users import User, Users

DAY = 24 * 60 * 60


@pytest_asyncio.fixture
async def stats_db():
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all, tables=[User.__table__])
    yield
    async with async_engine.begin() as conn:
        await conn.execute(User.__table__.delete())


async def _set_user(user_id: str, **fields):
    async with async_engine.begin() as conn:
        await conn.execute(update(User).where(User.id == user_id).values(**fields))


@pytest.mark.asyncio
async def test_directory_stats_counts(stats_db):
    now = int(time.time())

    await Users.insert_new_user(id='u-admin', name='Admin', email='admin@x.com', role='admin')
    await Users.insert_new_user(id='u-user', name='User', email='user@x.com', role='user')
    await Users.insert_new_user(id='u-pending', name='Pending', email='pending@x.com', role='pending')
    await Users.insert_new_user(id='u-archived', name='Archived', email='archived@x.com', role='user')

    # u-user was last active 10 days ago, u-archived 40 days ago.
    await _set_user('u-user', last_active_at=now - 10 * DAY)
    await _set_user('u-archived', last_active_at=now - 40 * DAY, archived_at=now - DAY)

    stats = await Users.get_directory_stats()

    assert stats['total'] == 4
    assert stats['admins'] == 1
    assert stats['pending'] == 1
    assert stats['archived'] == 1
    # Active within 7d: admin + pending (both stamped now). u-user at 10d, u-archived at 40d.
    assert stats['active_7d'] == 2
    # Active within 30d: admin, pending, u-user.
    assert stats['active_30d'] == 3


@pytest.mark.asyncio
async def test_directory_stats_empty(stats_db):
    stats = await Users.get_directory_stats()
    assert stats == {
        'total': 0,
        'active_7d': 0,
        'active_30d': 0,
        'admins': 0,
        'pending': 0,
        'archived': 0,
    }
