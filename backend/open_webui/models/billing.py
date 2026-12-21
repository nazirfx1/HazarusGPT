import time
import uuid
from typing import Literal, Optional

from open_webui.internal.db import Base, get_async_db_context
from pydantic import BaseModel, ConfigDict
from sqlalchemy import BigInteger, Column, Index, Integer, Text, cast, func, select
from sqlalchemy.ext.asyncio import AsyncSession

SubscriptionStatus = Literal['trialing', 'active', 'past_due', 'canceled', 'expired']
UsageResource = Literal['chat', 'agent_execution', 'workflow_execution', 'mcp_call', 'storage_mb', 'api_call']

PLAN_DEFINITIONS = {
    'free': {
        'name': 'Personal Free',
        'quotas': {'chat_messages_per_day': 100, 'agent_executions_per_day': 10, 'storage_mb': 500, 'api_calls_per_day': 1000},
    },
    'pro': {
        'name': 'Personal Pro',
        'quotas': {'chat_messages_per_day': 5000, 'agent_executions_per_day': 500, 'storage_mb': 10240, 'api_calls_per_day': 50000},
    },
    'business': {
        'name': 'Business',
        'quotas': {'chat_messages_per_day': 50000, 'agent_executions_per_day': 5000, 'storage_mb': 102400, 'api_calls_per_day': 500000},
    },
    'enterprise': {
        'name': 'Enterprise',
        'quotas': {'chat_messages_per_day': -1, 'agent_executions_per_day': -1, 'storage_mb': -1, 'api_calls_per_day': -1},
    },
}

# Maps a metered UsageResource to the plan quota key that limits it.
QUOTA_KEY_BY_RESOURCE = {
    'chat': 'chat_messages_per_day',
    'agent_execution': 'agent_executions_per_day',
    'workflow_execution': 'api_calls_per_day',
    'mcp_call': 'api_calls_per_day',
    'api_call': 'api_calls_per_day',
}


class Plan(Base):
    __tablename__ = 'plan'

    id = Column(Text, primary_key=True)  # 'free', 'pro', 'business', 'enterprise'
    name = Column(Text, nullable=False)
    description = Column(Text, nullable=True)
    # Quota map: resource -> limit (-1 = unlimited). Resource keys mirror UsageResource plus chat_messages_per_day.
    quotas = Column(Text, nullable=False, default='{}')  # JSON string for cross-dialect simplicity
    is_public = Column(Text, nullable=False, default='true')
    created_at = Column(BigInteger, nullable=False)
    updated_at = Column(BigInteger, nullable=False)


class Subscription(Base):
    __tablename__ = 'subscription'
    __table_args__ = (Index('ix_subscription_owner', 'owner_type', 'owner_id'),)

    id = Column(Text, primary_key=True)
    # 'user' for personal plans, 'team' for organization billing.
    owner_type = Column(Text, nullable=False)
    owner_id = Column(Text, nullable=False)
    plan_id = Column(Text, nullable=False)
    status = Column(Text, nullable=False, default='active')
    # Payment provider references — provider-agnostic per ADR-006.
    provider = Column(Text, nullable=True)  # 'stripe', 'manual', ...
    provider_subscription_id = Column(Text, nullable=True)
    current_period_start = Column(BigInteger, nullable=True)
    current_period_end = Column(BigInteger, nullable=True)
    cancel_at_period_end = Column(Text, nullable=False, default='false')
    created_at = Column(BigInteger, nullable=False)
    updated_at = Column(BigInteger, nullable=False)


class UsageEvent(Base):
    __tablename__ = 'usage_event'
    __table_args__ = (
        Index('ix_usage_event_owner_created', 'owner_type', 'owner_id', 'created_at'),
        Index('ix_usage_event_resource_created', 'resource', 'created_at'),
    )

    id = Column(Text, primary_key=True)
    # 'user' or 'team' — mirrors Subscription.owner_*
    owner_type = Column(Text, nullable=False)
    owner_id = Column(Text, nullable=False)
    # Actor who triggered the usage (may differ from owner for team billing).
    user_id = Column(Text, nullable=True)
    resource = Column(Text, nullable=False)  # UsageResource
    units = Column(Text, nullable=False, default='1')  # integer count or decimal string
    # Provider cost in micro-units (1e-6 of currency unit) — kept separate from customer charges.
    cost_micros = Column(Text, nullable=False, default='0')
    model = Column(Text, nullable=True)
    # 'metadata' is reserved by SQLAlchemy declarative — map attribute 'meta' to the DB column.
    meta = Column('metadata', Text, nullable=True)
    # Idempotency key for billing events — retries must not double-count.
    idempotency_key = Column(Text, nullable=True, unique=True)
    created_at = Column(BigInteger, nullable=False)


class PlanModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: Optional[str] = None
    quotas: dict = {}
    is_public: bool = True


class SubscriptionModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    owner_type: str
    owner_id: str
    plan_id: str
    status: str
    provider: Optional[str] = None
    current_period_start: Optional[int] = None
    current_period_end: Optional[int] = None
    cancel_at_period_end: bool = False
    created_at: int
    updated_at: int


class UsageEventModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    owner_type: str
    owner_id: str
    user_id: Optional[str] = None
    resource: str
    units: str
    cost_micros: str
    model: Optional[str] = None
    created_at: int


class SubscriptionForm(BaseModel):
    owner_type: str = 'user'
    owner_id: Optional[str] = None  # defaults to requesting user for owner_type='user'
    plan_id: str
    provider: Optional[str] = None
    provider_subscription_id: Optional[str] = None
    status: SubscriptionStatus = 'active'
    current_period_end: Optional[int] = None


class UsageEventForm(BaseModel):
    owner_type: str = 'user'
    owner_id: Optional[str] = None
    resource: UsageResource
    units: int = 1
    cost_micros: int = 0
    model: Optional[str] = None
    metadata: Optional[dict] = None
    idempotency_key: Optional[str] = None


import json


class BillingTable:
    async def seed_plans(self, db: AsyncSession | None = None) -> None:
        """Insert the standard plan catalog if missing. Idempotent."""
        async with get_async_db_context(db) as db:
            now = int(time.time())
            for plan_id, spec in PLAN_DEFINITIONS.items():
                exists = await db.scalar(select(Plan.id).where(Plan.id == plan_id))
                if exists:
                    continue
                db.add(
                    Plan(
                        id=plan_id,
                        name=spec['name'],
                        description=f'HazarusGPT {spec["name"]} plan',
                        quotas=json.dumps(spec['quotas']),
                        is_public='true',
                        created_at=now,
                        updated_at=now,
                    )
                )
            await db.commit()

    async def get_plans(self, db: AsyncSession | None = None) -> list[PlanModel]:
        async with get_async_db_context(db) as db:
            rows = (await db.execute(select(Plan).order_by(Plan.id))).scalars().all()
            return [
                PlanModel(
                    id=r.id,
                    name=r.name,
                    description=r.description,
                    quotas=json.loads(r.quotas or '{}'),
                    is_public=r.is_public == 'true',
                )
                for r in rows
            ]

    async def get_plan(self, plan_id: str, db: AsyncSession | None = None) -> Optional[PlanModel]:
        plans = await self.get_plans(db)
        return next((p for p in plans if p.id == plan_id), None)

    async def get_subscription(
        self, owner_type: str, owner_id: str, db: AsyncSession | None = None
    ) -> Optional[SubscriptionModel]:
        async with get_async_db_context(db) as db:
            row = (
                await db.execute(
                    select(Subscription)
                    .where(
                        Subscription.owner_type == owner_type,
                        Subscription.owner_id == owner_id,
                        Subscription.status.in_(['trialing', 'active', 'past_due']),
                    )
                    .order_by(Subscription.created_at.desc())
                )
            ).scalar_one_or_none()
            return self._to_subscription_model(row) if row else None

    async def upsert_subscription(
        self, form: SubscriptionForm, db: AsyncSession | None = None
    ) -> SubscriptionModel:
        async with get_async_db_context(db) as db:
            now = int(time.time())
            row = (
                await db.execute(
                    select(Subscription).where(
                        Subscription.owner_type == form.owner_type,
                        Subscription.owner_id == (form.owner_id or ''),
                        Subscription.status.in_(['trialing', 'active', 'past_due']),
                    )
                )
            ).scalar_one_or_none()
            if row:
                row.plan_id = form.plan_id
                row.status = form.status
                row.provider = form.provider
                row.provider_subscription_id = form.provider_subscription_id
                row.current_period_end = form.current_period_end
                row.cancel_at_period_end = 'false'
                row.updated_at = now
            else:
                row = Subscription(
                    id=str(uuid.uuid4()),
                    owner_type=form.owner_type,
                    owner_id=form.owner_id or '',
                    plan_id=form.plan_id,
                    status=form.status,
                    provider=form.provider,
                    provider_subscription_id=form.provider_subscription_id,
                    current_period_start=now,
                    current_period_end=form.current_period_end,
                    cancel_at_period_end='false',
                    created_at=now,
                    updated_at=now,
                )
                db.add(row)
            await db.commit()
            await db.refresh(row)
            return self._to_subscription_model(row)

    async def record_usage(
        self, form: UsageEventForm, actor_id: Optional[str] = None, db: AsyncSession | None = None
    ) -> Optional[UsageEventModel]:
        """Record a usage event. Idempotent via idempotency_key — returns None on duplicate."""
        async with get_async_db_context(db) as db:
            if form.idempotency_key:
                dup = await db.scalar(select(UsageEvent.id).where(UsageEvent.idempotency_key == form.idempotency_key))
                if dup:
                    return None
            row = UsageEvent(
                id=str(uuid.uuid4()),
                owner_type=form.owner_type,
                owner_id=form.owner_id or '',
                user_id=actor_id,
                resource=form.resource,
                units=str(form.units),
                cost_micros=str(form.cost_micros),
                model=form.model,
                meta=json.dumps(form.metadata) if form.metadata else None,
                idempotency_key=form.idempotency_key,
                created_at=int(time.time()),
            )
            db.add(row)
            await db.commit()
            await db.refresh(row)
            return UsageEventModel(
                id=row.id,
                owner_type=row.owner_type,
                owner_id=row.owner_id,
                user_id=row.user_id,
                resource=row.resource,
                units=row.units,
                cost_micros=row.cost_micros,
                model=row.model,
                created_at=row.created_at,
            )

    async def usage_by_model(
        self,
        owner_type: str | None = None,
        owner_id: str | None = None,
        days: int = 30,
        db: AsyncSession | None = None,
    ) -> list[dict]:
        """Per-model usage breakdown: units plus token totals parsed from event metadata.
        Owner filters are optional — omitting both aggregates across all owners (admin view)."""
        since = int(time.time()) - days * 86400
        async with get_async_db_context(db) as db:
            stmt = select(UsageEvent).where(
                UsageEvent.created_at >= since,
                UsageEvent.model.is_not(None),
            )
            if owner_type:
                stmt = stmt.where(UsageEvent.owner_type == owner_type)
            if owner_id:
                stmt = stmt.where(UsageEvent.owner_id == owner_id)
            rows = (await db.execute(stmt)).scalars().all()
        agg: dict = {}
        for row in rows:
            key = (row.model, row.resource)
            entry = agg.setdefault(
                key,
                {'model': row.model, 'resource': row.resource, 'units': 0, 'tokens_in': 0, 'tokens_out': 0},
            )
            entry['units'] += int(row.units or 0)
            if row.meta:
                try:
                    tokens = (json.loads(row.meta) or {}).get('tokens') or {}
                    entry['tokens_in'] += int(tokens.get('input_tokens') or 0)
                    entry['tokens_out'] += int(tokens.get('output_tokens') or 0)
                except (TypeError, ValueError):
                    pass
        return sorted(agg.values(), key=lambda e: -e['units'])

    async def resolve_owner(self, user_id: str, db: AsyncSession | None = None) -> tuple[str, str]:
        """Billing owner for a user: their personal subscription wins; otherwise the first
        team they belong to that has a subscription; otherwise the user on the free plan."""
        async with get_async_db_context(db) as db:
            if await self.get_subscription('user', user_id, db):
                return 'user', user_id
            from open_webui.models.teams import Teams

            for team_id in sorted(await Teams.get_team_ids_by_member_id(user_id, db=db)):
                if await self.get_subscription('team', team_id, db):
                    return 'team', team_id
            from open_webui.models.tenants import Tenants

            for tenant_id in sorted(await Tenants.tenant_ids_for_user(user_id, db=db)):
                if await self.get_subscription('tenant', tenant_id, db):
                    return 'tenant', tenant_id
            return 'user', user_id

    async def check_user_quota(
        self, user_id: str, resource: str, window_seconds: int = 86400, db: AsyncSession | None = None
    ) -> tuple[bool, Optional[int]]:
        """Quota check against the user's effective billing owner (personal → team → free)."""
        owner_type, owner_id = await self.resolve_owner(user_id, db)
        return await self.check_quota(owner_id, resource, window_seconds=window_seconds, owner_type=owner_type, db=db)

    async def record_user_usage(
        self,
        user_id: str,
        resource: UsageResource,
        units: int = 1,
        model: Optional[str] = None,
        metadata: Optional[dict] = None,
        db: AsyncSession | None = None,
    ) -> Optional[UsageEventModel]:
        """Record usage against the user's effective billing owner."""
        owner_type, owner_id = await self.resolve_owner(user_id, db)
        return await self.record_usage(
            UsageEventForm(
                owner_type=owner_type,
                owner_id=owner_id,
                resource=resource,
                units=units,
                model=model,
                metadata=metadata,
            ),
            actor_id=user_id,
            db=db,
        )

    async def admin_usage(
        self,
        owner_type: Optional[str] = None,
        owner_id: Optional[str] = None,
        resource: Optional[str] = None,
        days: int = 30,
        limit: int = 500,
        db: AsyncSession | None = None,
    ) -> list[dict]:
        """Admin analytics: raw usage events with optional owner/resource filters."""
        since = int(time.time()) - days * 86400
        async with get_async_db_context(db) as db:
            stmt = select(UsageEvent).where(UsageEvent.created_at >= since)
            if owner_type:
                stmt = stmt.where(UsageEvent.owner_type == owner_type)
            if owner_id:
                stmt = stmt.where(UsageEvent.owner_id == owner_id)
            if resource:
                stmt = stmt.where(UsageEvent.resource == resource)
            rows = (await db.execute(stmt.order_by(UsageEvent.created_at.desc()).limit(limit))).scalars().all()
            return [
                {
                    'id': r.id,
                    'owner_type': r.owner_type,
                    'owner_id': r.owner_id,
                    'user_id': r.user_id,
                    'resource': r.resource,
                    'units': int(r.units or 0),
                    'cost_micros': int(r.cost_micros or 0),
                    'model': r.model,
                    'created_at': r.created_at,
                }
                for r in rows
            ]

    async def usage_rollup(self, days: int = 30, db: AsyncSession | None = None) -> list[dict]:
        """Org analytics: usage totals grouped by owner and resource."""
        since = int(time.time()) - days * 86400
        async with get_async_db_context(db) as db:
            rows = (
                await db.execute(
                    select(
                        UsageEvent.owner_type,
                        UsageEvent.owner_id,
                        UsageEvent.resource,
                        func.coalesce(func.sum(cast(UsageEvent.units, Integer)), 0),
                        func.coalesce(func.sum(cast(UsageEvent.cost_micros, Integer)), 0),
                    )
                    .where(UsageEvent.created_at >= since)
                    .group_by(UsageEvent.owner_type, UsageEvent.owner_id, UsageEvent.resource)
                )
            ).all()
            return [
                {
                    'owner_type': r[0],
                    'owner_id': r[1],
                    'resource': r[2],
                    'units': int(r[3] or 0),
                    'cost_micros': int(r[4] or 0),
                }
                for r in rows
            ]

    async def check_quota(
        self,
        owner_id: str,
        resource: str,
        window_seconds: int = 86400,
        owner_type: str = 'user',
        db: AsyncSession | None = None,
    ) -> tuple[bool, Optional[int]]:
        """Check whether `owner_id` may consume `resource` now.

        Returns (allowed, remaining). remaining is None when unlimited.
        Owners without a subscription are evaluated against the 'free' plan.
        Quota keys are per-day; the window is a rolling `window_seconds`.
        """
        async with get_async_db_context(db) as db:
            sub = await self.get_subscription(owner_type, owner_id, db)
            plan_id = sub.plan_id if sub else 'free'
            plan = await self.get_plan(plan_id, db) or await self.get_plan('free', db)

            key = QUOTA_KEY_BY_RESOURCE.get(resource)
            if plan is None or key is None:
                return True, None
            try:
                limit = int(plan.quotas.get(key, -1))
            except (TypeError, ValueError):
                limit = -1
            if limit < 0:
                return True, None

            since = int(time.time()) - window_seconds
            used = await db.scalar(
                select(func.coalesce(func.sum(cast(UsageEvent.units, Integer)), 0)).where(
                    UsageEvent.owner_type == owner_type,
                    UsageEvent.owner_id == owner_id,
                    UsageEvent.resource == resource,
                    UsageEvent.created_at >= since,
                )
            )
            used = int(used or 0)
            remaining = max(0, limit - used)
            return used < limit, remaining

    async def user_storage_bytes(self, user_id: str, db: AsyncSession | None = None) -> int:
        """Total bytes stored by a user across uploaded files (meta.size)."""
        from open_webui.models.files import File

        async with get_async_db_context(db) as db:
            total = await db.scalar(
                select(func.coalesce(func.sum(cast(File.meta['size'].as_integer(), BigInteger)), 0)).where(
                    File.user_id == user_id
                )
            )
            return int(total or 0)

    async def check_storage_quota(
        self, user_id: str, additional_bytes: int = 0, db: AsyncSession | None = None
    ) -> tuple[bool, Optional[int]]:
        """Check the plan's storage_mb cap — a current-usage limit, not a per-day window.

        Returns (allowed, remaining_bytes); remaining is None when unlimited.
        """
        async with get_async_db_context(db) as db:
            sub = await self.get_subscription('user', user_id, db)
            plan_id = sub.plan_id if sub else 'free'
            plan = await self.get_plan(plan_id, db) or await self.get_plan('free', db)
            if plan is None:
                return True, None
            try:
                limit_mb = int(plan.quotas.get('storage_mb', -1))
            except (TypeError, ValueError):
                limit_mb = -1
            if limit_mb < 0:
                return True, None
            used = await self.user_storage_bytes(user_id, db)
            limit_bytes = limit_mb * 1024 * 1024
            remaining = max(0, limit_bytes - used)
            return used + additional_bytes <= limit_bytes, remaining

    async def usage_summary(
        self, owner_type: str, owner_id: str, days: int = 30, db: AsyncSession | None = None
    ) -> dict:
        """Aggregate usage by resource for the billing period."""
        import datetime

        since = int(time.time()) - days * 86400
        async with get_async_db_context(db) as db:
            rows = (
                await db.execute(
                    select(UsageEvent.resource, func.sum(cast(UsageEvent.units, Integer)).label('total'))
                    .where(
                        UsageEvent.owner_type == owner_type,
                        UsageEvent.owner_id == owner_id,
                        UsageEvent.created_at >= since,
                    )
                    .group_by(UsageEvent.resource)
                )
            ).all()
            return {r.resource: int(r.total or 0) for r in rows}

    @staticmethod
    def _to_subscription_model(row: Subscription) -> SubscriptionModel:
        return SubscriptionModel(
            id=row.id,
            owner_type=row.owner_type,
            owner_id=row.owner_id,
            plan_id=row.plan_id,
            status=row.status,
            provider=row.provider,
            current_period_start=row.current_period_start,
            current_period_end=row.current_period_end,
            cancel_at_period_end=row.cancel_at_period_end == 'true',
            created_at=row.created_at,
            updated_at=row.updated_at,
        )


Billing = BillingTable()
