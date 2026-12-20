import logging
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


@router.post('/id/{listing_id}/install')
async def install_listing(listing_id: str, team_id: Optional[str] = Query(None), user=Depends(get_verified_user)):
    """Install a published listing for the caller (or a team they own)."""
    listing = await Marketplace.get_listing(listing_id)
    if not listing or listing.status != 'published' or listing.review_status != 'approved':
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)
    if team_id and not await Teams.is_team_owner(team_id, user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ERROR_MESSAGES.ACCESS_PROHIBITED)
    installed = await Marketplace.install(listing_id, user_id=user.id, team_id=team_id)
    return {'installed': installed, 'listing_id': listing_id}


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
