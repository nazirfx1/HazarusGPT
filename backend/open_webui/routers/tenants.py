import logging

from fastapi import APIRouter, Depends, HTTPException, Query, status
from open_webui.constants import ERROR_MESSAGES
from open_webui.models.tenants import TenantForm, TenantMemberForm, Tenants
from open_webui.models.users import Users
from open_webui.utils.auth import get_admin_user, get_verified_user

log = logging.getLogger(__name__)

router = APIRouter()


@router.get('/')
async def list_my_tenants(user=Depends(get_verified_user)):
    """Tenants the caller belongs to."""
    return await Tenants.list_for_user(user.id)


@router.get('/all')
async def list_all_tenants(user=Depends(get_verified_user)):
    """Admin: every tenant."""
    get_admin_user(user)
    return await Tenants.list_all()


@router.post('/')
async def create_tenant(form_data: TenantForm, user=Depends(get_verified_user)):
    if not form_data.name or not form_data.name.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Tenant name is required.')
    return await Tenants.create(form_data, user.id)


@router.get('/id/{tenant_id}')
async def get_tenant(tenant_id: str, user=Depends(get_verified_user)):
    tenant = await Tenants.get(tenant_id)
    if not tenant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)
    role = await Tenants.get_member_role(tenant_id, user.id)
    if role is None and user.role != 'admin':
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ERROR_MESSAGES.ACCESS_PROHIBITED)
    members = await Tenants.list_members(tenant_id)
    return {'tenant': tenant, 'members': members, 'my_role': role}


@router.post('/id/{tenant_id}/update')
async def update_tenant(tenant_id: str, form_data: TenantForm, user=Depends(get_verified_user)):
    if not await Tenants.is_admin(tenant_id, user.id) and user.role != 'admin':
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ERROR_MESSAGES.ACCESS_PROHIBITED)
    tenant = await Tenants.update(tenant_id, form_data)
    if not tenant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)
    return tenant


@router.delete('/id/{tenant_id}/delete')
async def delete_tenant(tenant_id: str, user=Depends(get_verified_user)):
    tenant = await Tenants.get(tenant_id)
    if not tenant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)
    if tenant.owner_id != user.id and user.role != 'admin':
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ERROR_MESSAGES.ACCESS_PROHIBITED)
    await Tenants.delete(tenant_id)
    return True


@router.get('/id/{tenant_id}/members')
async def list_members(tenant_id: str, user=Depends(get_verified_user)):
    if not await Tenants.is_member(tenant_id, user.id) and user.role != 'admin':
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ERROR_MESSAGES.ACCESS_PROHIBITED)
    return await Tenants.list_members(tenant_id)


@router.post('/id/{tenant_id}/members')
async def add_member(tenant_id: str, form_data: TenantMemberForm, user=Depends(get_verified_user)):
    """Add a member. Tenant admins may add members/admins; only owners may add owners."""
    role = await Tenants.get_member_role(tenant_id, user.id)
    is_site_admin = user.role == 'admin'
    if not (role in ('owner', 'admin') or is_site_admin):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ERROR_MESSAGES.ACCESS_PROHIBITED)
    if form_data.role == 'owner' and role != 'owner' and not is_site_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ERROR_MESSAGES.ACCESS_PROHIBITED)
    if not await Tenants.get(tenant_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)
    target = await Users.get_user_by_id(form_data.user_id)
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)
    member = await Tenants.add_member(tenant_id, form_data.user_id, role=form_data.role)
    if member is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail='User is already a member.')
    return member


@router.delete('/id/{tenant_id}/members/{user_id}/remove')
async def remove_member(tenant_id: str, user_id: str, user=Depends(get_verified_user)):
    """Remove a member. Tenant admins may remove members; self-removal (leave) is always allowed
    unless the user is the tenant owner."""
    if user_id == user.id:
        # Leaving: allowed for non-owners; the owner must delete or transfer the tenant.
        if not await Tenants.remove_member(tenant_id, user_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail='Tenant owners cannot leave — delete the tenant or transfer ownership first.',
            )
        return True
    if not await Tenants.is_admin(tenant_id, user.id) and user.role != 'admin':
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ERROR_MESSAGES.ACCESS_PROHIBITED)
    if not await Tenants.remove_member(tenant_id, user_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)
    return True
