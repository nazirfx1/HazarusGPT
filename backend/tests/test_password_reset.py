"""Password reset token tests.

DATABASE_URL must be set before any open_webui module is imported, because
open_webui.env reads it at module load time.
"""

import os
import tempfile

os.environ.setdefault('DATABASE_URL', f"sqlite:///{tempfile.mkdtemp()}/reset_test.db")

import pytest
import pytest_asyncio

from open_webui.internal.db import Base, async_engine
from open_webui.models.password_reset import PasswordResetToken, PasswordResetTokens


@pytest_asyncio.fixture
async def reset_db():
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all, tables=[PasswordResetToken.__table__])
    yield
    async with async_engine.begin() as conn:
        await conn.execute(PasswordResetToken.__table__.delete())


@pytest.mark.asyncio
async def test_create_and_validate_token(reset_db):
    raw = await PasswordResetTokens.create('user-1')
    assert raw and len(raw) > 20

    row = await PasswordResetTokens.get_valid(raw)
    assert row is not None
    assert row.user_id == 'user-1'


@pytest.mark.asyncio
async def test_raw_token_not_stored(reset_db):
    raw = await PasswordResetTokens.create('user-1')
    async with async_engine.connect() as conn:
        result = await conn.execute(PasswordResetToken.__table__.select())
        stored = [r.token_hash for r in result.fetchall()]
    assert raw not in stored
    assert all(len(h) == 64 for h in stored)  # sha256 hex


@pytest.mark.asyncio
async def test_invalid_token_rejected(reset_db):
    assert await PasswordResetTokens.get_valid('bogus-token') is None
    assert await PasswordResetTokens.get_valid('') is None


@pytest.mark.asyncio
async def test_consume_makes_token_single_use(reset_db):
    raw = await PasswordResetTokens.create('user-1')
    row = await PasswordResetTokens.get_valid(raw)
    assert await PasswordResetTokens.consume(row.id) is True
    assert await PasswordResetTokens.get_valid(raw) is None
    # Second consume fails — already used.
    assert await PasswordResetTokens.consume(row.id) is False


@pytest.mark.asyncio
async def test_new_token_invalidates_previous(reset_db):
    first = await PasswordResetTokens.create('user-1')
    second = await PasswordResetTokens.create('user-1')
    assert await PasswordResetTokens.get_valid(first) is None
    assert await PasswordResetTokens.get_valid(second) is not None


@pytest.mark.asyncio
async def test_expired_token_rejected(reset_db):
    import time

    from sqlalchemy import update

    raw = await PasswordResetTokens.create('user-1')
    async with async_engine.begin() as conn:
        await conn.execute(
            update(PasswordResetToken.__table__)
            .values(expires_at=int(time.time()) - 10)
        )
    assert await PasswordResetTokens.get_valid(raw) is None
