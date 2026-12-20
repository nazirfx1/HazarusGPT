"""MCP Hub API: credential vault, audit log, per-tool toggles, tool status."""

import asyncio
import logging
import time

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from open_webui.constants import ERROR_MESSAGES
from open_webui.models.mcp_hub import (
    McpCredentialForm,
    McpHub,
    McpToolToggleForm,
)
from open_webui.utils.auth import get_admin_user, get_verified_user

log = logging.getLogger(__name__)

router = APIRouter()


# ---- credential vault ----


@router.get('/credentials')
async def list_credentials(user=Depends(get_verified_user)):
    """List the caller's vault entries. Secrets are never returned."""
    return await McpHub.list_credentials(user.id)


@router.post('/credentials')
async def create_credential(form_data: McpCredentialForm, user=Depends(get_verified_user)):
    return await McpHub.create_credential(user.id, form_data)


@router.delete('/credentials/{credential_id}')
async def delete_credential(credential_id: str, user=Depends(get_verified_user)):
    removed = await McpHub.delete_credential(credential_id, user.id)
    if not removed:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)
    return {'removed': True}


# ---- audit log ----


@router.get('/audit')
async def list_audit(
    user_id: str | None = Query(None),
    server_id: str | None = Query(None),
    tool_name: str | None = Query(None),
    days: int = Query(30, ge=1, le=365),
    user=Depends(get_verified_user),
):
    """Audit trail of MCP tool calls. Admins may filter across users; others see only their own."""
    if user.role == 'admin':
        scope_user = user_id
    else:
        scope_user = user.id
    return await McpHub.list_audit(
        user_id=scope_user, server_id=server_id, tool_name=tool_name, days=days
    )


# ---- per-tool toggles ----


@router.get('/toggles')
async def list_toggles(server_id: str | None = Query(None), user=Depends(get_verified_user)):
    return await McpHub.list_toggles(user.id, server_id=server_id)


@router.post('/toggles')
async def set_toggle(form_data: McpToolToggleForm, user=Depends(get_verified_user)):
    await McpHub.set_toggle(user.id, form_data.server_id, form_data.tool_name, form_data.enabled)
    return {'server_id': form_data.server_id, 'tool_name': form_data.tool_name, 'enabled': form_data.enabled}


@router.get('/tools/{server_id}/status')
async def tool_status(request: Request, server_id: str, user=Depends(get_verified_user)):
    """Live tool specs for an MCP server merged with the caller's toggle state."""
    from open_webui.utils.tools import connect_mcp_server

    try:
        async with asyncio.timeout(15):
            connected = await connect_mcp_server(request, server_id, user, {})
            if not connected:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)
            client, specs = connected
            try:
                toggles = {
                    t['tool_name']: t['enabled']
                    for t in await McpHub.list_toggles(user.id, server_id=server_id)
                }
                return {
                    'tools': [
                        {
                            'name': spec['name'],
                            'description': spec.get('description', ''),
                            'enabled': toggles.get(spec['name'], True),
                        }
                        for spec in specs
                    ]
                }
            finally:
                await client.disconnect()
    except HTTPException:
        raise
    except TimeoutError:
        raise HTTPException(status_code=status.HTTP_504_GATEWAY_TIMEOUT, detail='Tool discovery timed out')
    except Exception:
        log.exception('Failed to load MCP tool status for %s', server_id)
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail='Unable to load tools')
