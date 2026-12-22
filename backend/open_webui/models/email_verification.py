"""Email verification token model and data-access layer."""

from __future__ import annotations

import hashlib
import secrets
import time
import uuid

from open_webui.internal.db import Base, get_async_db_context
from pydantic import BaseModel, ConfigDict
from sqlalchemy import BigInteger, Column, String, Text, select, update
from sqlalchemy.ext.asyncio import AsyncSession

VERIFICATION_TOKEN_TTL_SECONDS = 60 * 60 * 24  # 24 hours


class EmailVerificationToken(Base):
    """Single-use, expiring token authorizing an email verification."""

    __tablename__ = 'email_verification_token'

    id = Column(String, primary_key=True)
    user_id = Column(String, nullable=False)
    token_hash = Column(Text, nullable=False, unique=True)
    expires_at = Column(BigInteger, nullable=False)
    used_at = Column(BigInteger, nullable=True)
    created_at = Column(BigInteger, nullable=False)


class EmailVerificationTokenModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    expires_at: int
    used_at: int | None = None
    created_at: int


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class _EmailVerificationTokens:
    """CRUD for email verification tokens. Raw tokens are never stored."""

    async def create(self, user_id: str, db: AsyncSession | None = None) -> str:
        """Create a verification token for a user; returns the raw token (shown once)."""
        raw = secrets.token_urlsafe(32)
        now = int(time.time())
        async with get_async_db_context(db) as session:
            await session.execute(
                update(EmailVerificationToken)
                .where(EmailVerificationToken.user_id == user_id, EmailVerificationToken.used_at.is_(None))
                .values(used_at=now)
            )
            session.add(
                EmailVerificationToken(
                    id=str(uuid.uuid4()),
                    user_id=user_id,
                    token_hash=_hash_token(raw),
                    expires_at=now + VERIFICATION_TOKEN_TTL_SECONDS,
                    used_at=None,
                    created_at=now,
                )
            )
            await session.commit()
        return raw

    async def get_valid(self, token: str, db: AsyncSession | None = None) -> EmailVerificationTokenModel | None:
        """Return the token row if it exists, is unused, and unexpired."""
        if not token:
            return None
        async with get_async_db_context(db) as session:
            row = (
                await session.execute(
                    select(EmailVerificationToken).where(EmailVerificationToken.token_hash == _hash_token(token))
                )
            ).scalar_one_or_none()
            if row is None:
                return None
            model = EmailVerificationTokenModel.model_validate(row)
            if model.used_at is not None or model.expires_at < int(time.time()):
                return None
            return model

    async def get_by_token(self, token: str, db: AsyncSession | None = None) -> EmailVerificationTokenModel | None:
        """Return the token row regardless of state (used/expired included)."""
        if not token:
            return None
        async with get_async_db_context(db) as session:
            row = (
                await session.execute(
                    select(EmailVerificationToken).where(EmailVerificationToken.token_hash == _hash_token(token))
                )
            ).scalar_one_or_none()
            return EmailVerificationTokenModel.model_validate(row) if row else None

    async def consume(self, token_id: str, db: AsyncSession | None = None) -> bool:
        """Mark a token used. Returns False if it was already consumed."""
        async with get_async_db_context(db) as session:
            result = await session.execute(
                update(EmailVerificationToken)
                .where(EmailVerificationToken.id == token_id, EmailVerificationToken.used_at.is_(None))
                .values(used_at=int(time.time()))
            )
            await session.commit()
            return result.rowcount == 1


EmailVerificationTokens = _EmailVerificationTokens()  # singleton — module-level instance
