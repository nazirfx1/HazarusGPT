"""Deleted-user tombstones.

When an admin deletes a user, a tombstone row preserves their email and
OAuth provider/sub pairs so the same identity cannot silently re-register
through signup or OAuth login. Archive remains the reversible alternative.
"""

from __future__ import annotations

import time
import uuid

from open_webui.internal.db import Base, get_async_db_context
from pydantic import BaseModel, ConfigDict
from sqlalchemy import BigInteger, Column, JSON, String, Text, or_, select
from sqlalchemy.ext.asyncio import AsyncSession


class DeletedUser(Base):
    """Tombstone for a hard-deleted account."""

    __tablename__ = 'deleted_user'

    id = Column(String, primary_key=True)
    email = Column(String, nullable=False)
    name = Column(Text, nullable=True)
    oauth = Column(JSON, nullable=True)
    deleted_by = Column(String, nullable=True)
    created_at = Column(BigInteger, nullable=False)


class DeletedUserModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    name: str | None = None
    oauth: dict | None = None
    deleted_by: str | None = None
    created_at: int


class _DeletedUsers:
    async def record(
        self,
        email: str,
        name: str | None = None,
        oauth: dict | None = None,
        deleted_by: str | None = None,
        db: AsyncSession | None = None,
    ) -> DeletedUserModel | None:
        """Record a tombstone for a deleted user. Merges OAuth subs if one exists."""
        email = (email or '').lower()
        if not email:
            return None
        async with get_async_db_context(db) as session:
            existing = (
                await session.execute(select(DeletedUser).where(DeletedUser.email == email))
            ).scalar_one_or_none()
            now = int(time.time())
            if existing is not None:
                merged = dict(existing.oauth or {})
                for provider, data in (oauth or {}).items():
                    merged[provider] = data
                existing.oauth = merged
                if name:
                    existing.name = name
                await session.commit()
                return DeletedUserModel.model_validate(existing)
            row = DeletedUser(
                id=str(uuid.uuid4()),
                email=email,
                name=name,
                oauth=oauth,
                deleted_by=deleted_by,
                created_at=now,
            )
            session.add(row)
            await session.commit()
            return DeletedUserModel.model_validate(row)

    async def is_blocked(
        self,
        email: str | None = None,
        provider: str | None = None,
        sub: str | None = None,
        db: AsyncSession | None = None,
    ) -> bool:
        """True if the identity matches a deleted-user tombstone."""
        clauses = []
        if email:
            clauses.append(DeletedUser.email == email.lower())
        if provider and sub is not None:
            sub_expr = DeletedUser.oauth[provider]['sub'].as_string()
            clauses.append(sub_expr == str(sub))
        if not clauses:
            return False
        async with get_async_db_context(db) as session:
            row = (
                await session.execute(select(DeletedUser).where(or_(*clauses)).limit(1))
            ).scalar_one_or_none()
            return row is not None

    async def list_all(self, db: AsyncSession | None = None) -> list[DeletedUserModel]:
        async with get_async_db_context(db) as session:
            rows = (await session.execute(select(DeletedUser).order_by(DeletedUser.created_at.desc()))).scalars().all()
            return [DeletedUserModel.model_validate(r) for r in rows]

    async def remove(self, record_id: str, db: AsyncSession | None = None) -> bool:
        """Remove a tombstone, allowing the identity to register again."""
        async with get_async_db_context(db) as session:
            row = (
                await session.execute(select(DeletedUser).where(DeletedUser.id == record_id))
            ).scalar_one_or_none()
            if row is None:
                return False
            await session.delete(row)
            await session.commit()
            return True


DeletedUsers = _DeletedUsers()  # singleton — module-level instance
