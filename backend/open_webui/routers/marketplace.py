import logging
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from open_webui.constants import ERROR_MESSAGES
from open_webui.models.marketplace import Marketplace, MarketplaceListingForm
from open_webui.models.teams import Teams
from open_webui.utils.auth import get_admin_user, get_verified_user

log = logging.getLogger(__name__)

router = APIRouter()


@router.get('/')
async def list_listings(
    resource_type: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    q: Optional[str] = Query(None),
    mine: bool = Query(False),
    user=Depends(get_verified_user),
):
    """Browse published, approved listings. `mine=true` shows the caller's own drafts too."""
    return await Marketplace.list_listings(
        resource_type=resource_type,
        category=category,
        q=q,
        include_unpublished=mine,
        publisher_id=user.id if mine else None,
    )


@router.post('/publish', response_model=None)
async def publish_listing(form_data: MarketplaceListingForm, user=Depends(get_verified_user)):
    """Publish a resource to the marketplace as a draft. Publishing for a team requires ownership."""
    if form_data.team_id and not await Teams.is_team_owner(form_data.team_id, user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ERROR_MESSAGES.ACCESS_PROHIBITED)
    return await Marketplace.create_listing(form_data, publisher_id=user.id)


@router.get('/id/{listing_id}')
async def get_listing(listing_id: str, user=Depends(get_verified_user)):
    listing = await Marketplace.get_listing(listing_id)
    if not listing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)
    is_publisher = listing.publisher_id == user.id
    is_admin = user.role == 'admin'
    if listing.status != 'published' and not (is_publisher or is_admin):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)
    return listing


async def _clone_resource(listing, user_id: str, team_id: Optional[str]) -> str:
    """Create the installer's own copy of a listing's resource.

    Deep-clones agent, skill and workflow resources into the installer's account
    (workflows cloned inactive so third-party code never auto-runs). Types without a
    safe per-user clone (model, tool, mcp_server, knowledge_template) fall back to a
    shared reference to the original resource id.
    """
    resource_type = listing.resource_type
    resource_id = listing.resource_id
    try:
        if resource_type == 'agent':
            from open_webui.models.agents import AgentForm, Agents

            src = await Agents.get(resource_id)
            if not src:
                return resource_id
            clone = await Agents.create(
                AgentForm(
                    name=f'{src.name} (imported)',
                    description=src.description,
                    instructions=src.instructions,
                    model_id=src.model_id,
                    tools=src.tools,
                    knowledge_ids=src.knowledge_ids,
                    skill_ids=src.skill_ids,
                    max_steps=src.max_steps,
                    max_cost_micros=src.max_cost_micros,
                    memory_enabled=src.memory_enabled,
                    visibility='private',
                    team_id=team_id,
                ),
                user_id,
            )
            return clone.id

        if resource_type == 'skill':
            from open_webui.models.skills import SkillForm, Skills

            src = await Skills.get_skill_by_id(resource_id)
            if not src or src.content is None:
                return resource_id
            clone = await Skills.insert_new_skill(
                user_id,
                SkillForm(
                    id=f'imported-{uuid.uuid4().hex[:12]}',
                    name=src.name,
                    description=src.description,
                    content=src.content,
                    data=src.data,
                    meta=src.meta,
                    is_active=True,
                ),
            )
            return clone.id if clone else resource_id

        if resource_type == 'workflow':
            from open_webui.models.automations import AutomationData, AutomationForm, Automations
            from open_webui.utils.automations import schedule_next_run

            src = await Automations.get_by_id(resource_id)
            if not src:
                return resource_id
            form = AutomationForm(
                name=f'{src.name} (imported)',
                data=AutomationData(**src.data),
                meta=src.meta,
                is_active=False,  # cloned inactive: owner must review and enable
                expires_at=src.expires_at,
            )
            clone = await Automations.insert(user_id, form, await schedule_next_run(form.data.model_dump()))
            return clone.id
    except Exception:
        log.exception('Marketplace clone failed for %s/%s', resource_type, resource_id)
    return resource_id


@router.post('/id/{listing_id}/install')
async def install_listing(listing_id: str, team_id: Optional[str] = Query(None), user=Depends(get_verified_user)):
    """Install a published listing for the caller (or a team they own)."""
    listing = await Marketplace.get_listing(listing_id)
    if not listing or listing.status != 'published' or listing.review_status != 'approved':
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)
    if team_id and not await Teams.is_team_owner(team_id, user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ERROR_MESSAGES.ACCESS_PROHIBITED)
    installed = await Marketplace.install(listing_id, user_id=user.id, team_id=team_id)
    installed_resource_id = None
    if installed:
        installed_resource_id = await _clone_resource(listing, user.id, team_id)
        await Marketplace.set_installed_resource(listing_id, user.id, team_id, installed_resource_id)
    return {'installed': installed, 'listing_id': listing_id, 'installed_resource_id': installed_resource_id}


@router.delete('/id/{listing_id}/install')
async def uninstall_listing(listing_id: str, team_id: Optional[str] = Query(None), user=Depends(get_verified_user)):
    removed = await Marketplace.uninstall(listing_id, user_id=user.id, team_id=team_id)
    return {'removed': removed}


@router.get('/me/installs')
async def my_installs(user=Depends(get_verified_user)):
    return await Marketplace.list_installs(user.id)


@router.post('/id/{listing_id}/submit')
async def submit_listing(listing_id: str, user=Depends(get_verified_user)):
    """Move a draft listing to 'published' pending review. Third-party code is never auto-executed."""
    listing = await Marketplace.get_listing(listing_id)
    if not listing or listing.publisher_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)
    await Marketplace.set_status(listing_id, 'published')
    return {'status': 'published', 'review_status': listing.review_status}


@router.post('/id/{listing_id}/status')
async def set_listing_status(listing_id: str, status_value: str = Query(..., alias='status'), user=Depends(get_verified_user)):
    """Publisher archives their own listing; admins may set any status."""
    listing = await Marketplace.get_listing(listing_id)
    if not listing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)
    if listing.publisher_id != user.id and user.role != 'admin':
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ERROR_MESSAGES.ACCESS_PROHIBITED)
    if status_value not in ('draft', 'published', 'archived', 'rejected'):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Invalid request.')
    await Marketplace.set_status(listing_id, status_value)
    return {'status': status_value}


@router.get('/admin/review-queue')
async def review_queue(review_status: str = Query('pending'), user=Depends(get_admin_user)):
    """Admin-only: listings awaiting (or past) review."""
    if review_status not in ('pending', 'approved', 'rejected'):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Invalid request.')
    return await Marketplace.list_for_review(review_status)


@router.post('/id/{listing_id}/review')
async def review_listing(listing_id: str, review_status: str = Query(...), user=Depends(get_admin_user)):
    """Admin review gate — listings only become installable when review_status='approved'."""
    if review_status not in ('pending', 'approved', 'rejected'):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Invalid request.')
    ok = await Marketplace.set_review_status(listing_id, review_status)
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)
    return {'review_status': review_status}
