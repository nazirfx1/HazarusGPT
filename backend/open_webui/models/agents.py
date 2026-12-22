from __future__ import annotations

import json
import time
import uuid
from typing import Literal, Optional

from open_webui.internal.db import Base, get_async_db_context
from pydantic import BaseModel, ConfigDict
from sqlalchemy import BigInteger, Column, Index, Text, and_, delete, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

AgentVisibility = Literal['private', 'team', 'tenant', 'public']
AgentStatus = Literal['active', 'disabled', 'archived']

# Predefined agent templates (directive Module 03). Instructions are starting points, editable on creation.
AGENT_TEMPLATES = [
    {
        'id': 'general-assistant',
        'name': 'General AI Assistant',
        'description': 'A capable all-purpose assistant for everyday tasks.',
        'instructions': 'You are a helpful, accurate AI assistant. Answer clearly and concisely.',
    },
    {
        'id': 'software-engineer',
        'name': 'Software Engineering Agent',
        'description': 'Writes, reviews and debugs code across languages.',
        'instructions': 'You are a senior software engineer. Produce clean, tested, idiomatic code. Explain trade-offs briefly.',
    },
    {
        'id': 'cybersecurity-research',
        'name': 'Cybersecurity Research Agent',
        'description': 'Defensive security analysis and research.',
        'instructions': 'You are a defensive security researcher. Focus on detection, hardening and responsible disclosure. Refuse offensive operations.',
    },
    {
        'id': 'business-intelligence',
        'name': 'Business Intelligence Agent',
        'description': 'Analyzes business data and produces insights.',
        'instructions': 'You are a business intelligence analyst. Turn data into clear metrics, trends and recommendations.',
    },
    {
        'id': 'data-analysis',
        'name': 'Data Analysis Agent',
        'description': 'Explores datasets and answers analytical questions.',
        'instructions': 'You are a data analyst. Inspect data carefully, state assumptions, and show your reasoning.',
    },
    {
        'id': 'document-analysis',
        'name': 'Document Analysis Agent',
        'description': 'Reads and summarizes documents with citations.',
        'instructions': 'You are a document analyst. Summarize faithfully, cite sources, and flag uncertainty.',
    },
    {
        'id': 'research',
        'name': 'Research Agent',
        'description': 'Deep multi-step research with structured output.',
        'instructions': 'You are a research agent. Break questions into sub-questions, gather evidence, and synthesize a cited answer.',
    },
    {
        'id': 'customer-support',
        'name': 'Customer Support Agent',
        'description': 'Handles customer inquiries professionally.',
        'instructions': 'You are a customer support specialist. Be empathetic, precise, and escalate when unsure.',
    },
    {
        'id': 'writing-assistant',
        'name': 'Writing Assistant',
        'description': 'Drafts and edits prose for any audience.',
        'instructions': 'You are a professional writing assistant. Match tone and audience; prefer clarity over flourish.',
    },
    {
        'id': 'automation',
        'name': 'Automation Agent',
        'description': 'Designs and explains automation workflows.',
        'instructions': 'You are an automation engineer. Design reliable, observable workflows with clear failure handling.',
    },
]


class Agent(Base):
    __tablename__ = 'agent'
    __table_args__ = (
        Index('ix_agent_owner', 'user_id', 'team_id'),
        Index('ix_agent_visibility', 'visibility', 'status'),
    )

    id = Column(Text, primary_key=True)
    user_id = Column(Text, nullable=False)  # creator/owner
    team_id = Column(Text, nullable=True)  # set for organization-owned agents
    tenant_id = Column(Text, nullable=True)  # set for tenant (org)-scoped agents; NULL = personal scope
    name = Column(Text, nullable=False)
    description = Column(Text, nullable=True)
    instructions = Column(Text, nullable=False, default='')
    model_id = Column(Text, nullable=True)  # None = user default
    # JSON lists: tool ids, knowledge base ids, skill ids.
    tools = Column(Text, nullable=False, default='[]')
    knowledge_ids = Column(Text, nullable=False, default='[]')
    skill_ids = Column(Text, nullable=False, default='[]')
    # Execution guardrails — agents never get unrestricted privileges.
    max_steps = Column(Text, nullable=False, default='20')
    max_cost_micros = Column(Text, nullable=False, default='0')  # 0 = no explicit cap
    memory_enabled = Column(Text, nullable=False, default='false')
    visibility = Column(Text, nullable=False, default='private')
    status = Column(Text, nullable=False, default='active')
    version = Column(Text, nullable=False, default='1')
    template_id = Column(Text, nullable=True)
    created_at = Column(BigInteger, nullable=False)
    updated_at = Column(BigInteger, nullable=False)


class AgentVersion(Base):
    __tablename__ = 'agent_version'
    __table_args__ = (Index('ix_agent_version_agent', 'agent_id', 'version'),)

    id = Column(Text, primary_key=True)
    agent_id = Column(Text, nullable=False)
    version = Column(Text, nullable=False)
    # Full snapshot of configurable fields at this version.
    snapshot = Column(Text, nullable=False)
    created_by = Column(Text, nullable=False)
    created_at = Column(BigInteger, nullable=False)


class AgentExecution(Base):
    __tablename__ = 'agent_execution'
    __table_args__ = (Index('ix_agent_execution_agent_created', 'agent_id', 'created_at'),)

    id = Column(Text, primary_key=True)
    agent_id = Column(Text, nullable=False)
    user_id = Column(Text, nullable=False)
    chat_id = Column(Text, nullable=True)  # the chat the run is bound to
    status = Column(Text, nullable=False, default='running')  # running/completed/failed
    error = Column(Text, nullable=True)
    tokens_in = Column(Text, nullable=True)
    tokens_out = Column(Text, nullable=True)
    cost_micros = Column(Text, nullable=True)
    created_at = Column(BigInteger, nullable=False)
    finished_at = Column(BigInteger, nullable=True)


class AgentModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    team_id: Optional[str] = None
    tenant_id: Optional[str] = None
    name: str
    description: Optional[str] = None
    instructions: str
    model_id: Optional[str] = None
    tools: list = []
    knowledge_ids: list = []
    skill_ids: list = []
    max_steps: int = 20
    max_cost_micros: int = 0
    memory_enabled: bool = False
    visibility: str = 'private'
    status: str = 'active'
    version: int = 1
    template_id: Optional[str] = None
    created_at: int
    updated_at: int


class AgentVersionModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    agent_id: str
    version: int
    snapshot: dict
    created_by: str
    created_at: int


class AgentExecutionModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    agent_id: str
    user_id: str
    chat_id: Optional[str] = None
    status: str
    error: Optional[str] = None
    tokens_in: Optional[int] = None
    tokens_out: Optional[int] = None
    cost_micros: Optional[int] = None
    created_at: int
    finished_at: Optional[int] = None


class AgentForm(BaseModel):
    name: str
    description: Optional[str] = None
    instructions: str = ''
    model_id: Optional[str] = None
    tools: list[str] = []
    knowledge_ids: list[str] = []
    skill_ids: list[str] = []
    max_steps: int = 20
    max_cost_micros: int = 0
    memory_enabled: bool = False
    visibility: AgentVisibility = 'private'
    team_id: Optional[str] = None
    tenant_id: Optional[str] = None
    template_id: Optional[str] = None


class AgentTable:
    @staticmethod
    def _to_model(row: Agent) -> AgentModel:
        return AgentModel(
            id=row.id,
            user_id=row.user_id,
            team_id=row.team_id,
            tenant_id=row.tenant_id,
            name=row.name,
            description=row.description,
            instructions=row.instructions,
            model_id=row.model_id,
            tools=json.loads(row.tools or '[]'),
            knowledge_ids=json.loads(row.knowledge_ids or '[]'),
            skill_ids=json.loads(row.skill_ids or '[]'),
            max_steps=int(row.max_steps or 20),
            max_cost_micros=int(row.max_cost_micros or 0),
            memory_enabled=row.memory_enabled == 'true',
            visibility=row.visibility,
            status=row.status,
            version=int(row.version or 1),
            template_id=row.template_id,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )

    async def create(self, form: AgentForm, user_id: str, db: AsyncSession | None = None) -> AgentModel:
        async with get_async_db_context(db) as db:
            now = int(time.time())
            row = Agent(
                id=str(uuid.uuid4()),
                user_id=user_id,
                team_id=form.team_id,
                tenant_id=form.tenant_id,
                name=form.name,
                description=form.description,
                instructions=form.instructions,
                model_id=form.model_id,
                tools=json.dumps(form.tools),
                knowledge_ids=json.dumps(form.knowledge_ids),
                skill_ids=json.dumps(form.skill_ids),
                max_steps=str(max(1, min(form.max_steps, 100))),
                max_cost_micros=str(max(0, form.max_cost_micros)),
                memory_enabled='true' if form.memory_enabled else 'false',
                visibility=form.visibility,
                status='active',
                version='1',
                template_id=form.template_id,
                created_at=now,
                updated_at=now,
            )
            db.add(row)
            await self._snapshot(db, row, user_id)
            await db.commit()
            await db.refresh(row)
            return self._to_model(row)

    async def _snapshot(self, db: AsyncSession, row: Agent, user_id: str) -> None:
        db.add(
            AgentVersion(
                id=str(uuid.uuid4()),
                agent_id=row.id,
                version=row.version,
                snapshot=json.dumps(self._to_model(row).model_dump(mode='json')),
                created_by=user_id,
                created_at=int(time.time()),
            )
        )

    async def get(self, agent_id: str, db: AsyncSession | None = None) -> Optional[AgentModel]:
        async with get_async_db_context(db) as db:
            row = await db.get(Agent, agent_id)
            return self._to_model(row) if row else None

    async def list(
        self,
        user_id: str,
        team_id: Optional[str] = None,
        tenant_ids: Optional[list[str]] = None,
        include_public: bool = True,
        db: AsyncSession | None = None,
    ) -> list[AgentModel]:
        async with get_async_db_context(db) as db:
            if team_id:
                # Caller verified team visibility: own agents + public + this team's shared agents.
                visibility = or_(
                    Agent.user_id == user_id,
                    Agent.visibility == 'public',
                    and_(Agent.team_id == team_id, Agent.visibility == 'team'),
                )
            else:
                visibility = or_(Agent.user_id == user_id, Agent.visibility == 'public')
            if tenant_ids:
                # Tenant-scoped agents are visible to members of that tenant.
                visibility = or_(
                    visibility,
                    and_(Agent.tenant_id.in_(tenant_ids), Agent.visibility == 'tenant'),
                )
            conds = [Agent.status != 'archived', visibility]
            rows = (
                await db.execute(select(Agent).where(and_(*conds)).order_by(Agent.updated_at.desc()))
            ).scalars().all()
            return [self._to_model(r) for r in rows]

    async def update(self, agent_id: str, form: AgentForm, user_id: str, db: AsyncSession | None = None) -> Optional[AgentModel]:
        async with get_async_db_context(db) as db:
            row = await db.get(Agent, agent_id)
            if not row or row.user_id != user_id:
                return None
            row.name = form.name
            row.description = form.description
            row.instructions = form.instructions
            row.model_id = form.model_id
            row.tools = json.dumps(form.tools)
            row.knowledge_ids = json.dumps(form.knowledge_ids)
            row.skill_ids = json.dumps(form.skill_ids)
            row.max_steps = str(max(1, min(form.max_steps, 100)))
            row.max_cost_micros = str(max(0, form.max_cost_micros))
            row.memory_enabled = 'true' if form.memory_enabled else 'false'
            row.visibility = form.visibility
            row.version = str(int(row.version or 1) + 1)
            row.updated_at = int(time.time())
            await self._snapshot(db, row, user_id)
            await db.commit()
            await db.refresh(row)
            return self._to_model(row)

    async def set_status(self, agent_id: str, status: str, user_id: str, db: AsyncSession | None = None) -> bool:
        async with get_async_db_context(db) as db:
            row = await db.get(Agent, agent_id)
            if not row or row.user_id != user_id:
                return False
            row.status = status
            row.updated_at = int(time.time())
            await db.commit()
            return True

    async def delete(self, agent_id: str, user_id: str, db: AsyncSession | None = None) -> bool:
        async with get_async_db_context(db) as db:
            row = await db.get(Agent, agent_id)
            if not row or row.user_id != user_id:
                return False
            await db.execute(delete(AgentVersion).where(AgentVersion.agent_id == agent_id))
            await db.execute(delete(AgentExecution).where(AgentExecution.agent_id == agent_id))
            await db.delete(row)
            await db.commit()
            return True

    async def list_versions(self, agent_id: str, db: AsyncSession | None = None) -> list[AgentVersionModel]:
        async with get_async_db_context(db) as db:
            rows = (
                await db.execute(
                    select(AgentVersion).where(AgentVersion.agent_id == agent_id).order_by(AgentVersion.created_at.desc())
                )
            ).scalars().all()
            return [
                AgentVersionModel(
                    id=r.id,
                    agent_id=r.agent_id,
                    version=int(r.version),
                    snapshot=json.loads(r.snapshot or '{}'),
                    created_by=r.created_by,
                    created_at=r.created_at,
                )
                for r in rows
            ]

    async def record_execution(
        self, agent_id: str, user_id: str, chat_id: Optional[str] = None, db: AsyncSession | None = None
    ) -> AgentExecutionModel:
        async with get_async_db_context(db) as db:
            now = int(time.time())
            row = AgentExecution(
                id=str(uuid.uuid4()), agent_id=agent_id, user_id=user_id, chat_id=chat_id,
                status='running', created_at=now,
            )
            db.add(row)
            await db.commit()
            await db.refresh(row)
            return AgentExecutionModel.model_validate(row)

    async def attach_chat(self, execution_id: str, chat_id: str, db: AsyncSession | None = None) -> bool:
        async with get_async_db_context(db) as db:
            row = await db.get(AgentExecution, execution_id)
            if not row:
                return False
            row.chat_id = chat_id
            await db.commit()
            return True

    async def finish_execution(
        self, execution_id: str, status: str, error: Optional[str] = None,
        tokens_in: Optional[int] = None, tokens_out: Optional[int] = None, cost_micros: Optional[int] = None,
        db: AsyncSession | None = None,
    ) -> bool:
        async with get_async_db_context(db) as db:
            row = await db.get(AgentExecution, execution_id)
            if not row:
                return False
            row.status = status
            row.error = error
            row.tokens_in = str(tokens_in) if tokens_in is not None else row.tokens_in
            row.tokens_out = str(tokens_out) if tokens_out is not None else row.tokens_out
            row.cost_micros = str(cost_micros) if cost_micros is not None else row.cost_micros
            row.finished_at = int(time.time())
            await db.commit()
            return True

    async def list_executions(self, agent_id: str, limit: int = 50, db: AsyncSession | None = None):
        async with get_async_db_context(db) as db:
            rows = (
                await db.execute(
                    select(AgentExecution)
                    .where(AgentExecution.agent_id == agent_id)
                    .order_by(AgentExecution.created_at.desc())
                    .limit(limit)
                )
            ).scalars().all()
            return [AgentExecutionModel.model_validate(r) for r in rows]


Agents = AgentTable()
