import asyncio
import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel
from open_webui.constants import ERROR_MESSAGES
from open_webui.models.agents import AGENT_TEMPLATES, AgentForm, Agents
from open_webui.models.billing import Billing
from open_webui.models.chats import ChatForm, Chats
from open_webui.models.teams import Teams
from open_webui.models.tenants import Tenants
from open_webui.utils.auth import get_verified_user

log = logging.getLogger(__name__)

router = APIRouter()


async def _can_access(agent, user) -> bool:
    """Owner always; public agents to all; team-visibility agents to team members."""
    if agent.user_id == user.id or agent.visibility == 'public':
        return True
    return (
        agent.visibility == 'team'
        and bool(agent.team_id)
        and await Teams.can_see_team(agent.team_id, user.id)
    ) or (
        agent.visibility == 'tenant'
        and bool(agent.tenant_id)
        and await Tenants.is_member(agent.tenant_id, user.id)
    )


@router.get('/templates')
async def list_templates(user=Depends(get_verified_user)):
    return AGENT_TEMPLATES


@router.get('/')
async def list_agents(
    team_id: str | None = Query(None),
    user=Depends(get_verified_user),
):
    if team_id and not await Teams.can_see_team(team_id, user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ERROR_MESSAGES.ACCESS_PROHIBITED)
    tenant_ids = await Tenants.tenant_ids_for_user(user.id)
    return await Agents.list(user.id, team_id=team_id, tenant_ids=tenant_ids)


@router.post('/')
async def create_agent(form_data: AgentForm, user=Depends(get_verified_user)):
    if form_data.team_id and not await Teams.is_team_owner(form_data.team_id, user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ERROR_MESSAGES.ACCESS_PROHIBITED)
    if form_data.tenant_id and not await Tenants.is_member(form_data.tenant_id, user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ERROR_MESSAGES.ACCESS_PROHIBITED)
    if form_data.visibility == 'team' and not form_data.team_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Team visibility requires team_id.')
    if form_data.visibility == 'tenant' and not form_data.tenant_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Tenant visibility requires tenant_id.')
    return await Agents.create(form_data, user.id)


@router.get('/id/{agent_id}')
async def get_agent(agent_id: str, user=Depends(get_verified_user)):
    agent = await Agents.get(agent_id)
    if not agent or agent.status == 'archived':
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)
    if not await _can_access(agent, user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ERROR_MESSAGES.ACCESS_PROHIBITED)
    return agent


@router.post('/id/{agent_id}/update')
async def update_agent(agent_id: str, form_data: AgentForm, user=Depends(get_verified_user)):
    agent = await Agents.update(agent_id, form_data, user.id)
    if not agent:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)
    return agent


@router.post('/id/{agent_id}/status')
async def set_agent_status(agent_id: str, status_value: str = Query(..., alias='status'), user=Depends(get_verified_user)):
    if status_value not in ('active', 'disabled', 'archived'):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Invalid status.')
    if not await Agents.set_status(agent_id, status_value, user.id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)
    return {'status': status_value}


@router.delete('/id/{agent_id}/delete')
async def delete_agent(agent_id: str, user=Depends(get_verified_user)):
    if not await Agents.delete(agent_id, user.id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)
    return True


@router.get('/id/{agent_id}/versions')
async def list_agent_versions(agent_id: str, user=Depends(get_verified_user)):
    agent = await Agents.get(agent_id)
    if not agent or not await _can_access(agent, user):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)
    return await Agents.list_versions(agent_id)


@router.get('/id/{agent_id}/executions')
async def list_agent_executions(agent_id: str, limit: int = Query(50, ge=1, le=200), user=Depends(get_verified_user)):
    agent = await Agents.get(agent_id)
    if not agent or not await _can_access(agent, user):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)
    return await Agents.list_executions(agent_id, limit=limit)


class AgentExecuteForm(BaseModel):
    task: str | None = None


async def _run_agent_task(
    app, source_request: Request, agent, chat_id: str, execution_id: str, user, task: str
) -> None:
    """Drive the agent's chat through the full completion pipeline (tools included),
    the same way automations run chats server-side."""
    from open_webui.utils.subagents import build_internal_request

    request = await build_internal_request(app, '/api/v1/agents/internal', source=source_request)
    request.state.token = None
    request.state.enable_api_keys = False

    assistant_message_id = str(uuid.uuid4())
    user_message_id = str(uuid.uuid4())
    form_data = {
        'model': agent.model_id,
        'messages': [
            {'role': 'system', 'content': agent.instructions or 'You are a helpful AI agent.'},
            {'role': 'user', 'content': task},
        ],
        'stream': True,
        'chat_id': chat_id,
        'id': assistant_message_id,
        'parent_id': None,
        'user_message': {
            'id': user_message_id,
            'parentId': None,
            'role': 'user',
            'content': task,
        },
        'session_id': chat_id,
        'tool_ids': agent.tools or [],
        'background_tasks': {},
    }
    try:
        await app.state.CHAT_COMPLETION_HANDLER(request, form_data, user=user)
    except Exception:
        log.exception('Agent run failed for execution chat %s', chat_id)
        await Agents.finish_execution(execution_id, 'failed', error='pipeline_error')


@router.post('/id/{agent_id}/execute')
async def execute_agent(
    agent_id: str,
    request: Request,
    form_data: AgentExecuteForm | None = None,
    user=Depends(get_verified_user),
):
    """Start an agent run: creates an execution record and a chat seeded with the agent's
    instructions, model, tools and knowledge bindings. The user continues in the normal chat UI;
    the agent's guardrails (max_steps, cost cap) are recorded on the execution."""
    agent = await Agents.get(agent_id)
    if not agent or agent.status != 'active':
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)
    if not await _can_access(agent, user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ERROR_MESSAGES.ACCESS_PROHIBITED)

    if user.role != 'admin':
        allowed, _ = await Billing.check_user_quota(user.id, 'agent_execution')
        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail='Daily agent execution quota exceeded for your plan.',
            )

    execution = await Agents.record_execution(agent.id, user.id)

    chat_id = str(uuid.uuid4())
    chat = {
        'history': {'messages': {}, 'currentId': None},
        'messages': [],
        'models': [agent.model_id] if agent.model_id else [],
        'params': {},
        'tool_ids': agent.tools or [],
        'agent': {
            'id': agent.id,
            'name': agent.name,
            'instructions': agent.instructions,
            'tools': agent.tools,
            'knowledge_ids': agent.knowledge_ids,
            'skill_ids': agent.skill_ids,
            'max_steps': agent.max_steps,
            'max_cost_micros': agent.max_cost_micros,
            'execution_id': execution.id,
        },
    }
    created = await Chats.insert_new_chat(chat_id, user.id, ChatForm(chat=chat))
    if not created:
        await Agents.finish_execution(execution.id, 'failed', error='chat_creation_failed')
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail='Failed to create agent chat.')

    await Agents.attach_chat(execution.id, chat_id)

    try:
        await Billing.record_user_usage(
            user.id,
            'agent_execution',
            units=1,
            model=agent.model_id,
            metadata={'agent_id': agent.id, 'execution_id': execution.id},
        )
    except Exception:
        logging.getLogger(__name__).warning('Failed to record agent usage', exc_info=True)

    task = (form_data.task if form_data else None) or None
    if task and agent.model_id:
        asyncio.create_task(
            _run_agent_task(request.app, request, agent, chat_id, execution.id, user, task)
        )

    return {'execution': execution, 'chat_id': chat_id, 'task_queued': bool(task and agent.model_id)}
