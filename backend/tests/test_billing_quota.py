"""Quota enforcement tests for the billing module.

DATABASE_URL must be set before any open_webui module is imported, because
open_webui.env reads it at module load time.
"""

import os
import tempfile
import time

os.environ.setdefault('DATABASE_URL', f"sqlite:///{tempfile.mkdtemp()}/quota_test.db")

import pytest
import pytest_asyncio
from sqlalchemy import update

from open_webui.internal.db import Base, async_engine
from open_webui.models.billing import Billing, Plan, SubscriptionForm, UsageEventForm


@pytest_asyncio.fixture
async def billing_db():
    from open_webui.models.billing import Subscription, UsageEvent

    async with async_engine.begin() as conn:
        await conn.run_sync(
            Base.metadata.create_all,
            tables=[Plan.__table__, Subscription.__table__, UsageEvent.__table__],
        )
    await Billing.seed_plans()
    yield
    async with async_engine.begin() as conn:
        for table in (UsageEvent.__table__, Subscription.__table__, Plan.__table__):
            await conn.execute(table.delete())


async def _set_plan_quota(plan_id: str, resource_key: str, limit: int) -> None:
    import json

    from open_webui.internal.db import get_async_db

    async with get_async_db() as session:
        row = await session.get(Plan, plan_id)
        quotas = json.loads(row.quotas or '{}')
        quotas[resource_key] = limit
        await session.execute(update(Plan).where(Plan.id == plan_id).values(quotas=json.dumps(quotas)))
        await session.commit()


async def _record(user_id: str, resource: str, units: int = 1) -> None:
    await Billing.record_usage(
        UsageEventForm(owner_type='user', owner_id=user_id, resource=resource, units=units)
    )


@pytest.mark.asyncio
async def test_under_quota_is_allowed(billing_db):
    await _set_plan_quota('free', 'chat_messages_per_day', 3)
    await _record('u1', 'chat')
    await _record('u1', 'chat')

    allowed, remaining = await Billing.check_quota('u1', 'chat')
    assert allowed is True
    assert remaining == 1


@pytest.mark.asyncio
async def test_at_quota_is_denied(billing_db):
    await _set_plan_quota('free', 'chat_messages_per_day', 2)
    await _record('u1', 'chat')
    await _record('u1', 'chat')

    allowed, remaining = await Billing.check_quota('u1', 'chat')
    assert allowed is False
    assert remaining == 0


@pytest.mark.asyncio
async def test_no_subscription_defaults_to_free_plan(billing_db):
    await _set_plan_quota('free', 'agent_executions_per_day', 1)
    await _record('u2', 'agent_execution')

    allowed, _ = await Billing.check_quota('u2', 'agent_execution')
    assert allowed is False


@pytest.mark.asyncio
async def test_unlimited_plan_never_denies(billing_db):
    await Billing.upsert_subscription(
        SubscriptionForm(owner_type='user', owner_id='u3', plan_id='enterprise')
    )
    for _ in range(5):
        await _record('u3', 'chat')

    allowed, remaining = await Billing.check_quota('u3', 'chat')
    assert allowed is True
    assert remaining is None


@pytest.mark.asyncio
async def test_events_older_than_window_do_not_count(billing_db):
    await _set_plan_quota('free', 'chat_messages_per_day', 1)
    await _record('u4', 'chat')

    from open_webui.internal.db import get_async_db
    from open_webui.models.billing import UsageEvent

    async with get_async_db() as session:
        await session.execute(
            update(UsageEvent)
            .where(UsageEvent.owner_id == 'u4')
            .values(created_at=int(time.time()) - 90000)
        )
        await session.commit()

    allowed, _ = await Billing.check_quota('u4', 'chat')
    assert allowed is True


@pytest.mark.asyncio
async def test_other_users_and_resources_do_not_count(billing_db):
    await _set_plan_quota('free', 'chat_messages_per_day', 1)
    await _record('other', 'chat')
    await _record('u5', 'agent_execution')

    allowed, remaining = await Billing.check_quota('u5', 'chat')
    assert allowed is True
    assert remaining == 1
