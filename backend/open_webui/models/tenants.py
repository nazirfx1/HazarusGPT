"""Tenant (organization) persistence — Phase 3 SaaS & multi-tenancy.

A tenant is the top-level organization entity, above teams (ADR-003).
Tenancy is enforced in the service/authorization layer; resources opt in
via a nullable ``tenant_id`` (NULL = personal scope). This module provides
the entity + membership only — resource scoping lands per-resource.
"""

import time
import uuid
from typing import Literal, Optional

from open_webui.internal.db import Base, get_async_db_context
from pydantic import BaseModel, ConfigDict
from sqlalchemy import BigInteger, Column, Index, Text, UniqueConstraint, and_, delete, select
from sqlalchemy.ext.asyncio import AsyncSession

TenantRole = Literal['owner', 'admin', 'member']


class Tenant(Base):
    __tablename__ = 'tenant'
    __table_args__ = (Index('ix_tenant_owner', 'owner_id'),)

    id = Column(Text, primary_key=True)
    name = Column(Text, nullable=False)
    # Creating user becomes the first owner member; owner_id is informational.
    owner_id = Column(Text, nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(BigInteger, nullable=False)
    updated_at = Column(BigInteger, nullable=False)


class TenantMember(Base):
    __tablename__ = 'tenant_member'
    __table_args__ = (
        UniqueConstraint('tenant_id', 'user_id', name='uq_tenant_member_tenant_user'),
        Index('ix_tenant_member_user', 'user_id'),
    )

    id = Column(Text, primary_key=True)
    tenant_id = Column(Text, nullable=False)
    user_id = Column(Text, nullable=False)
    role = Column(Text, nullable=False, default='member')  # owner | admin | member
    status = Column(Text, nullable=False, default='joined')  # joined | invited | removed
    created_at = Column(BigInteger, nullable=False)
    updated_at = Column(BigInteger, nullable=False)


class TenantModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    owner_id: str
    description: Optional[str] = None
    created_at: int
    updated_at: int


class TenantMemberModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    tenant_id: str
    user_id: str
    role: str
    status: str
    created_at: int
    updated_at: int


class TenantForm(BaseModel):
    name: str
    description: Optional[str] = None


class TenantMemberForm(BaseModel):
    user_id: str
    role: TenantRole = 'member'


class TenantTable:
    @staticmethod
    def _to_tenant(row: Tenant) -> TenantModel:
        return TenantModel.model_validate(row)

    @staticmethod
    def _to_member(row: TenantMember) -> TenantMemberModel:
        return TenantMemberModel.model_validate(row)

    async def create(self, form: TenantForm, user_id: str, db: AsyncSession | None = None) -> TenantModel:
        async with get_async_db_context(db) as db:
            now = int(time.time())
            row = Tenant(
                id=str(uuid.uuid4()),
                name=form.name,
                owner_id=user_id,
                description=form.description,
                created_at=now,
                updated_at=now,
            )
            db.add(row)
            db.add(
                TenantMember(
                    id=str(uuid.uuid4()),
                    tenant_id=row.id,
                    user_id=user_id,
                    role='owner',
                    status='joined',
                    created_at=now,
                    updated_at=now,
                )
            )
            await db.commit()
            await db.refresh(row)
            return self._to_tenant(row)

    async def get(self, tenant_id: str, db: AsyncSession | None = None) -> Optional[TenantModel]:
        async with get_async_db_context(db) as db:
            row = await db.get(Tenant, tenant_id)
            return self._to_tenant(row) if row else None

    async def list_for_user(self, user_id: str, db: AsyncSession | None = None) -> list[TenantModel]:
        """Tenants the user belongs to (joined members only)."""
        async with get_async_db_context(db) as db:
            rows = (
                await db.execute(
                    select(Tenant)
                    .join(TenantMember, TenantMember.tenant_id == Tenant.id)
                    .where(
                        TenantMember.user_id == user_id,
                        TenantMember.status == 'joined',
                    )
                    .order_by(Tenant.name)
                )
            ).scalars().all()
            return [self._to_tenant(r) for r in rows]

    async def list_all(self, db: AsyncSession | None = None) -> list[TenantModel]:
        """Admin listing."""
        async with get_async_db_context(db) as db:
            rows = (await db.execute(select(Tenant).order_by(Tenant.name))).scalars().all()
            return [self._to_tenant(r) for r in rows]

    async def update(self, tenant_id: str, form: TenantForm, db: AsyncSession | None = None) -> Optional[TenantModel]:
        async with get_async_db_context(db) as db:
            row = await db.get(Tenant, tenant_id)
            if not row:
                return None
            row.name = form.name
            row.description = form.description
            row.updated_at = int(time.time())
            await db.commit()
            await db.refresh(row)
            return self._to_tenant(row)

    async def delete(self, tenant_id: str, db: AsyncSession | None = None) -> bool:
        async with get_async_db_context(db) as db:
            row = await db.get(Tenant, tenant_id)
            if not row:
                return False
            await db.execute(delete(TenantMember).where(TenantMember.tenant_id == tenant_id))
            await db.delete(row)
            await db.commit()
            return True

    # --- membership ---

    async def get_member_role(
        self, tenant_id: str, user_id: str, db: AsyncSession | None = None
    ) -> Optional[str]:
        async with get_async_db_context(db) as db:
            row = (
                await db.execute(
                    select(TenantMember.role).where(
                        TenantMember.tenant_id == tenant_id,
                        TenantMember.user_id == user_id,
                        TenantMember.status == 'joined',
                    )
                )
            ).scalar_one_or_none()
            return row

    async def is_member(self, tenant_id: str, user_id: str, db: AsyncSession | None = None) -> bool:
        return await self.get_member_role(tenant_id, user_id, db=db) is not None

    async def is_admin(self, tenant_id: str, user_id: str, db: AsyncSession | None = None) -> bool:
        return await self.get_member_role(tenant_id, user_id, db=db) in ('owner', 'admin')

    async def list_members(self, tenant_id: str, db: AsyncSession | None = None) -> list[TenantMemberModel]:
        async with get_async_db_context(db) as db:
            rows = (
                await db.execute(
                    select(TenantMember)
                    .where(TenantMember.tenant_id == tenant_id, TenantMember.status != 'removed')
                    .order_by(TenantMember.created_at)
                )
            ).scalars().all()
            return [self._to_member(r) for r in rows]

    async def add_member(
        self, tenant_id: str, user_id: str, role: str = 'member', db: AsyncSession | None = None
    ) -> Optional[TenantMemberModel]:
        if role not in ('owner', 'admin', 'member'):
            raise ValueError('Invalid tenant role')
        async with get_async_db_context(db) as db:
            existing = (
                await db.execute(
                    select(TenantMember).where(
                        TenantMember.tenant_id == tenant_id,
                        TenantMember.user_id == user_id,
                    )
                )
            ).scalar_one_or_none()
            now = int(time.time())
            if existing:
                if existing.status == 'removed':
                    existing.status = 'joined'
                    existing.role = role
                    existing.updated_at = now
                    await db.commit()
                    await db.refresh(existing)
                    return self._to_member(existing)
                return None  # already a member
            row = TenantMember(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                user_id=user_id,
                role=role,
                status='joined',
                created_at=now,
                updated_at=now,
            )
            db.add(row)
            await db.commit()
            await db.refresh(row)
            return self._to_member(row)

    async def remove_member(self, tenant_id: str, user_id: str, db: AsyncSession | None = None) -> bool:
        """Remove a member; owners cannot be removed (transfer ownership first — v1: delete tenant)."""
        async with get_async_db_context(db) as db:
            row = (
                await db.execute(
                    select(TenantMember).where(
                        TenantMember.tenant_id == tenant_id,
                        TenantMember.user_id == user_id,
                        TenantMember.status == 'joined',
                    )
                )
            ).scalar_one_or_none()
            if not row or row.role == 'owner':
                return False
            row.status = 'removed'
            row.updated_at = int(time.time())
            await db.commit()
            return True

    async def tenant_ids_for_user(self, user_id: str, db: AsyncSession | None = None) -> list[str]:
        async with get_async_db_context(db) as db:
            rows = (
                await db.execute(
                    select(TenantMember.tenant_id).where(
                        TenantMember.user_id == user_id,
                        TenantMember.status == 'joined',
                    )
                )
            ).scalars().all()
            return list(rows)


Tenants = TenantTable()
