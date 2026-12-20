"""MCP Hub persistence: credential vault, audit log, per-tool toggles."""

import base64
import hashlib
import json
import logging
import time
import uuid
from typing import Literal, Optional

from open_webui.env import WEBUI_SECRET_KEY
from open_webui.internal.db import Base, get_async_db_context
from pydantic import BaseModel
from sqlalchemy import BigInteger, Boolean, Column, Index, Text, UniqueConstraint, delete, select
from sqlalchemy.ext.asyncio import AsyncSession

log = logging.getLogger(__name__)

CredentialAuthType = Literal['headers', 'bearer']


def _fernet():
    """Symmetric encryption for stored secrets, keyed from WEBUI_SECRET_KEY."""
    from cryptography.fernet import Fernet

    key = base64.urlsafe_b64encode(hashlib.sha256(WEBUI_SECRET_KEY.encode()).digest())
    return Fernet(key)


class McpCredential(Base):
    __tablename__ = 'mcp_credential'

    id = Column(Text, primary_key=True)
    user_id = Column(Text, nullable=False)
    name = Column(Text, nullable=False)
    auth_type = Column(Text, nullable=False, default='headers')
    secret = Column(Text, nullable=False)  # Fernet-encrypted JSON
    created_at = Column(BigInteger, nullable=False)


class McpAuditEvent(Base):
    __tablename__ = 'mcp_audit_event'

    id = Column(Text, primary_key=True)
    user_id = Column(Text, nullable=True)
    server_id = Column(Text, nullable=False)
    tool_name = Column(Text, nullable=False)
    status = Column(Text, nullable=False)  # 'ok' | 'error'
    error = Column(Text, nullable=True)
    duration_ms = Column(BigInteger, nullable=True)
    created_at = Column(BigInteger, nullable=False)


class McpToolToggle(Base):
    __tablename__ = 'mcp_tool_toggle'
    __table_args__ = (UniqueConstraint('user_id', 'server_id', 'tool_name', name='uq_mcp_tool_toggle'),)

    id = Column(Text, primary_key=True)
    user_id = Column(Text, nullable=False)
    server_id = Column(Text, nullable=False)
    tool_name = Column(Text, nullable=False)
    enabled = Column(Boolean, nullable=False, default=True)
    created_at = Column(BigInteger, nullable=False)


class McpCredentialForm(BaseModel):
    name: str
    auth_type: CredentialAuthType = 'headers'
    # headers: {"Header-Name": "value", ...}; bearer: {"key": "token"}
    secret: dict


class McpCredentialModel(BaseModel):
    id: str
    user_id: str
    name: str
    auth_type: str
    created_at: int


class McpAuditEventModel(BaseModel):
    id: str
    user_id: Optional[str] = None
    server_id: str
    tool_name: str
    status: str
    error: Optional[str] = None
    duration_ms: Optional[int] = None
    created_at: int


class McpToolToggleForm(BaseModel):
    server_id: str
    tool_name: str
    enabled: bool = True


class McpHubTable:
    # ---- credential vault ----

    @staticmethod
    def _encrypt(payload: dict) -> str:
        return _fernet().encrypt(json.dumps(payload).encode()).decode()

    @staticmethod
    def _decrypt(token: str) -> dict:
        return json.loads(_fernet().decrypt(token.encode()).decode())

    async def create_credential(
        self, user_id: str, form: McpCredentialForm, db: AsyncSession | None = None
    ) -> McpCredentialModel:
        async with get_async_db_context(db) as db:
            row = McpCredential(
                id=str(uuid.uuid4()),
                user_id=user_id,
                name=form.name,
                auth_type=form.auth_type,
                secret=self._encrypt(form.secret),
                created_at=int(time.time()),
            )
            db.add(row)
            await db.commit()
            await db.refresh(row)
            return self._to_credential(row)

    async def list_credentials(self, user_id: str, db: AsyncSession | None = None) -> list[McpCredentialModel]:
        async with get_async_db_context(db) as db:
            rows = (
                (await db.execute(select(McpCredential).where(McpCredential.user_id == user_id))).scalars().all()
            )
            return [self._to_credential(r) for r in rows]

    async def delete_credential(self, credential_id: str, user_id: str, db: AsyncSession | None = None) -> bool:
        async with get_async_db_context(db) as db:
            result = await db.execute(
                delete(McpCredential).where(McpCredential.id == credential_id, McpCredential.user_id == user_id)
            )
            await db.commit()
            return result.rowcount > 0

    async def credential_headers(self, credential_id: str, db: AsyncSession | None = None) -> dict:
        """Decrypt a vault entry into HTTP headers. Returns {} when missing/undecryptable."""
        async with get_async_db_context(db) as db:
            row = await db.get(McpCredential, credential_id)
            if not row:
                return {}
            try:
                secret = self._decrypt(row.secret)
            except Exception:
                log.warning('Failed to decrypt MCP credential %s', credential_id)
                return {}
        if row.auth_type == 'bearer' and secret.get('key'):
            return {'Authorization': f'Bearer {secret["key"]}'}
        return {k: str(v) for k, v in secret.items() if k != 'key'}

    # ---- audit log ----

    async def record_audit(
        self,
        user_id: Optional[str],
        server_id: str,
        tool_name: str,
        status: str,
        error: Optional[str] = None,
        duration_ms: Optional[int] = None,
        db: AsyncSession | None = None,
    ) -> None:
        async with get_async_db_context(db) as db:
            db.add(
                McpAuditEvent(
                    id=str(uuid.uuid4()),
                    user_id=user_id,
                    server_id=server_id,
                    tool_name=tool_name,
                    status=status,
                    error=(error or None) and error[:2000],
                    duration_ms=duration_ms,
                    created_at=int(time.time()),
                )
            )
            await db.commit()

    async def list_audit(
        self,
        user_id: Optional[str] = None,
        server_id: Optional[str] = None,
        tool_name: Optional[str] = None,
        days: int = 30,
        limit: int = 200,
        db: AsyncSession | None = None,
    ) -> list[McpAuditEventModel]:
        async with get_async_db_context(db) as db:
            stmt = select(McpAuditEvent)
            if user_id:
                stmt = stmt.where(McpAuditEvent.user_id == user_id)
            if server_id:
                stmt = stmt.where(McpAuditEvent.server_id == server_id)
            if tool_name:
                stmt = stmt.where(McpAuditEvent.tool_name == tool_name)
            if days:
                stmt = stmt.where(McpAuditEvent.created_at >= int(time.time()) - days * 86400)
            rows = (await db.execute(stmt.order_by(McpAuditEvent.created_at.desc()).limit(limit))).scalars().all()
            return [self._to_audit(r) for r in rows]

    # ---- per-tool toggles ----

    async def set_toggle(
        self, user_id: str, server_id: str, tool_name: str, enabled: bool, db: AsyncSession | None = None
    ) -> bool:
        async with get_async_db_context(db) as db:
            row = await db.scalar(
                select(McpToolToggle).where(
                    McpToolToggle.user_id == user_id,
                    McpToolToggle.server_id == server_id,
                    McpToolToggle.tool_name == tool_name,
                )
            )
            if row:
                row.enabled = enabled
            else:
                db.add(
                    McpToolToggle(
                        id=str(uuid.uuid4()),
                        user_id=user_id,
                        server_id=server_id,
                        tool_name=tool_name,
                        enabled=enabled,
                        created_at=int(time.time()),
                    )
                )
            await db.commit()
            return True

    async def is_tool_enabled(
        self, user_id: str, server_id: str, tool_name: str, db: AsyncSession | None = None
    ) -> bool:
        """Default is enabled; an explicit toggle row wins."""
        async with get_async_db_context(db) as db:
            row = await db.scalar(
                select(McpToolToggle.enabled).where(
                    McpToolToggle.user_id == user_id,
                    McpToolToggle.server_id == server_id,
                    McpToolToggle.tool_name == tool_name,
                )
            )
            return True if row is None else bool(row)

    async def list_toggles(self, user_id: str, server_id: Optional[str] = None, db: AsyncSession | None = None):
        async with get_async_db_context(db) as db:
            stmt = select(McpToolToggle).where(McpToolToggle.user_id == user_id)
            if server_id:
                stmt = stmt.where(McpToolToggle.server_id == server_id)
            rows = (await db.execute(stmt)).scalars().all()
            return [
                {'server_id': r.server_id, 'tool_name': r.tool_name, 'enabled': bool(r.enabled)} for r in rows
            ]

    @staticmethod
    def _to_credential(row: McpCredential) -> McpCredentialModel:
        return McpCredentialModel(
            id=row.id, user_id=row.user_id, name=row.name, auth_type=row.auth_type, created_at=row.created_at
        )

    @staticmethod
    def _to_audit(row: McpAuditEvent) -> McpAuditEventModel:
        return McpAuditEventModel(
            id=row.id,
            user_id=row.user_id,
            server_id=row.server_id,
            tool_name=row.tool_name,
            status=row.status,
            error=row.error,
            duration_ms=row.duration_ms,
            created_at=row.created_at,
        )


McpHub = McpHubTable()
