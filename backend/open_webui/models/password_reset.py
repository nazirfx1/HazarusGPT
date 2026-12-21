"""Password reset token model and data-access layer."""

from __future__ import annotations

import hashlib
import secrets
import time
import uuid

from open_webui.internal.db import Base, get_async_db_context
from pydantic import BaseModel, ConfigDict
from sqlalchemy import BigInteger, Column, String, Text, select, update
from sqlalchemy.ext.asyncio import AsyncSession

RESET_TOKEN_TTL_SECONDS = 60 * 60  # 1 hour


class PasswordResetToken(Base):
    """Single-use, expiring token authorizing a password reset."""

    __tablename__ = 'password_reset_token'

    id = Column(String, primary_key=True)
    user_id = Column(String, nullable=False)
    token_hash = Column(Text, nullable=False, unique=True)
    expires_at = Column(BigInteger, nullable=False)
    used_at = Column(BigInteger, nullable=True)
    created_at = Column(BigInteger, nullable=False)


class PasswordResetTokenModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    expires_at: int
    used_at: int | None = None
    created_at: int


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class _PasswordResetTokens:
    """CRUD for password reset tokens. Raw tokens are never stored."""

    async def create(self, user_id: str, db: AsyncSession | None = None) -> str:
        """Create a reset token for a user; returns the raw token (shown once)."""
        raw = secrets.token_urlsafe(32)
        now = int(time.time())
        async with get_async_db_context(db) as session:
            # Invalidate any outstanding tokens for this user.
            await session.execute(
                update(PasswordResetToken)
                .where(PasswordResetToken.user_id == user_id, PasswordResetToken.used_at.is_(None))
                .values(used_at=now)
            )
            session.add(
                PasswordResetToken(
                    id=str(uuid.uuid4()),
                    user_id=user_id,
                    token_hash=_hash_token(raw),
                    expires_at=now + RESET_TOKEN_TTL_SECONDS,
                    used_at=None,
                    created_at=now,
                )
            )
            await session.commit()
        return raw

    async def get_valid(self, token: str, db: AsyncSession | None = None) -> PasswordResetTokenModel | None:
        """Return the token row if it exists, is unused, and unexpired."""
        if not token:
            return None
        async with get_async_db_context(db) as session:
            row = (
                await session.execute(
                    select(PasswordResetToken).where(PasswordResetToken.token_hash == _hash_token(token))
                )
            ).scalar_one_or_none()
            if row is None:
                return None
            model = PasswordResetTokenModel.model_validate(row)
            if model.used_at is not None or model.expires_at < int(time.time()):
                return None
            return model

    async def consume(self, token_id: str, db: AsyncSession | None = None) -> bool:
        """Mark a token used. Returns False if it was already consumed."""
        async with get_async_db_context(db) as session:
            result = await session.execute(
                update(PasswordResetToken)
                .where(PasswordResetToken.id == token_id, PasswordResetToken.used_at.is_(None))
                .values(used_at=int(time.time()))
            )
            await session.commit()
            return result.rowcount == 1


PasswordResetTokens = _PasswordResetTokens()  # singleton — module-level instance
