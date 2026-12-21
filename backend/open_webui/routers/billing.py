import logging

from fastapi import APIRouter, Depends, HTTPException, Query, status
from open_webui.constants import ERROR_MESSAGES
from open_webui.models.billing import Billing, SubscriptionForm, UsageEventForm
from open_webui.models.teams import Teams
from open_webui.utils.auth import get_admin_user, get_verified_user

log = logging.getLogger(__name__)

router = APIRouter()


@router.get('/plans')
async def get_plans(user=Depends(get_verified_user)):
    """Public plan catalog. Prices are not hardcoded — plans carry quotas only (ADR-006)."""
    await Billing.seed_plans()
    return await Billing.get_plans()


@router.get('/subscription')
async def get_my_subscription(user=Depends(get_verified_user)):
    sub = await Billing.get_subscription('user', user.id)
    plan = await Billing.get_plan(sub.plan_id) if sub else None
    return {'subscription': sub, 'plan': plan}


@router.post('/subscription')
async def set_my_subscription(form_data: SubscriptionForm, user=Depends(get_verified_user)):
    """Self-serve plan change (free tier) or admin assignment. Team subscriptions require team ownership."""
    owner_type = form_data.owner_type
    owner_id = form_data.owner_id or user.id

    if owner_type == 'team':
        # Only team owners may manage the team's subscription.
        if not await Teams.is_team_owner(owner_id, user.id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ERROR_MESSAGES.ACCESS_PROHIBITED)
    elif owner_type == 'tenant':
        # Tenant owners/admins manage the tenant subscription.
        from open_webui.models.tenants import Tenants

        if not await Tenants.is_admin(owner_id, user.id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ERROR_MESSAGES.ACCESS_PROHIBITED)
    elif owner_type != 'user' or owner_id != user.id:
        # Managing someone else's personal subscription requires admin.
        get_admin_user(user)

    plan = await Billing.get_plan(form_data.plan_id)
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)

    form_data.owner_id = owner_id
    return await Billing.upsert_subscription(form_data)


@router.get('/usage')
async def get_my_usage(
    days: int = Query(30, ge=1, le=365),
    user=Depends(get_verified_user),
):
    sub = await Billing.get_subscription('user', user.id)
    return {
        'subscription': sub,
        'usage': await Billing.usage_summary('user', user.id, days=days),
    }


@router.get('/usage/by-model')
async def get_my_usage_by_model(
    days: int = Query(30, ge=1, le=365),
    user=Depends(get_verified_user),
):
    """Per-model usage breakdown (units + tokens) for the Model Hub view."""
    return {'by_model': await Billing.usage_by_model('user', user.id, days=days)}


@router.get('/team/{team_id}/usage')
async def get_team_usage(team_id: str, days: int = Query(30, ge=1, le=365), user=Depends(get_verified_user)):
    """Organization usage overview — team owners and admins."""
    if not await Teams.is_team_owner(team_id, user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ERROR_MESSAGES.ACCESS_PROHIBITED)
    sub = await Billing.get_subscription('team', team_id)
    return {
        'subscription': sub,
        'usage': await Billing.usage_summary('team', team_id, days=days),
    }


@router.get('/admin/usage')
async def admin_usage(
    owner_type: str | None = Query(None),
    owner_id: str | None = Query(None),
    resource: str | None = Query(None),
    days: int = Query(30, ge=1, le=365),
    user=Depends(get_admin_user),
):
    """Admin analytics: usage events filterable by owner (user/team) and resource."""
    return {'events': await Billing.admin_usage(owner_type, owner_id, resource, days=days)}


@router.get('/admin/usage/by-model')
async def admin_usage_by_model(
    days: int = Query(30, ge=1, le=365),
    user=Depends(get_admin_user),
):
    """Admin analytics: per-model usage aggregated across all owners (Model Hub view)."""
    return {'by_model': await Billing.usage_by_model(days=days)}


@router.get('/admin/usage/rollup')
async def admin_usage_rollup(days: int = Query(30, ge=1, le=365), user=Depends(get_admin_user)):
    """Admin analytics: usage totals grouped by owner and resource."""
    return {'rollup': await Billing.usage_rollup(days=days)}


@router.post('/usage')
async def record_usage(form_data: UsageEventForm, user=Depends(get_verified_user)):
    """Internal metering endpoint. Non-admins may only record usage for themselves."""
    owner_id = form_data.owner_id or user.id
    if form_data.owner_type == 'team':
        if not await Teams.is_team_owner(owner_id, user.id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ERROR_MESSAGES.ACCESS_PROHIBITED)
    elif form_data.owner_type == 'tenant':
        from open_webui.models.tenants import Tenants

        if not await Tenants.is_admin(owner_id, user.id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ERROR_MESSAGES.ACCESS_PROHIBITED)
    elif owner_id != user.id:
        get_admin_user(user)

    form_data.owner_id = owner_id
    event = await Billing.record_usage(form_data, actor_id=user.id)
    if event is None:
        # Idempotent replay — return success without duplicating.
        return {'status': 'duplicate'}
    return event
