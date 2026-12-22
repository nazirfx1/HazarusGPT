import time
import uuid
from typing import Literal, Optional

from open_webui.internal.db import Base, get_async_db_context
from pydantic import BaseModel, ConfigDict
from sqlalchemy import BigInteger, Column, Index, Integer, Text, UniqueConstraint, and_, cast, delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

ListingStatus = Literal['draft', 'published', 'archived', 'rejected']
ResourceType = Literal['agent', 'workflow', 'mcp_server', 'knowledge_template', 'model', 'tool', 'skill']


class MarketplaceListing(Base):
    __tablename__ = 'marketplace_listing'
    __table_args__ = (Index('ix_marketplace_listing_status_type', 'status', 'resource_type'),)

    id = Column(Text, primary_key=True)
    resource_type = Column(Text, nullable=False)
    resource_id = Column(Text, nullable=False)  # id of the underlying resource
    publisher_id = Column(Text, nullable=False)  # user id
    team_id = Column(Text, nullable=True)  # set when published by/for an organization
    name = Column(Text, nullable=False)
    description = Column(Text, nullable=True)
    category = Column(Text, nullable=True)
    version = Column(Text, nullable=False, default='1.0.0')
    status = Column(Text, nullable=False, default='draft')
    # Security review state — third-party code is never auto-executed.
    review_status = Column(Text, nullable=False, default='pending')  # pending/approved/rejected
    downloads = Column(Text, nullable=False, default='0')
    created_at = Column(BigInteger, nullable=False)
    updated_at = Column(BigInteger, nullable=False)


class MarketplaceInstall(Base):
    __tablename__ = 'marketplace_install'
    __table_args__ = (
        UniqueConstraint('listing_id', 'user_id', 'team_id', name='uq_marketplace_install'),
        Index('ix_marketplace_install_listing', 'listing_id'),
    )

    id = Column(Text, primary_key=True)
    listing_id = Column(Text, nullable=False)
    user_id = Column(Text, nullable=False)
    team_id = Column(Text, nullable=True)
    # The concrete resource instance created for this installer (may equal resource_id for shared resources).
    installed_resource_id = Column(Text, nullable=True)
    created_at = Column(BigInteger, nullable=False)


class MarketplaceListingModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    resource_type: str
    resource_id: str
    publisher_id: str
    team_id: Optional[str] = None
    name: str
    description: Optional[str] = None
    category: Optional[str] = None
    version: str
    status: str
    review_status: str
    downloads: int
    created_at: int
    updated_at: int


class MarketplaceInstallModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    listing_id: str
    user_id: str
    team_id: Optional[str] = None
    installed_resource_id: Optional[str] = None
    created_at: int


class MarketplaceListingForm(BaseModel):
    resource_type: ResourceType
    resource_id: str
    name: str
    description: Optional[str] = None
    category: Optional[str] = None
    version: str = '1.0.0'
    team_id: Optional[str] = None


class MarketplaceTable:
    async def create_listing(self, form: MarketplaceListingForm, publisher_id: str, db: AsyncSession | None = None):
        async with get_async_db_context(db) as db:
            now = int(time.time())
            row = MarketplaceListing(
                id=str(uuid.uuid4()),
                resource_type=form.resource_type,
                resource_id=form.resource_id,
                publisher_id=publisher_id,
                team_id=form.team_id,
                name=form.name,
                description=form.description,
                category=form.category,
                version=form.version,
                status='draft',
                review_status='pending',
                downloads='0',
                created_at=now,
                updated_at=now,
            )
            db.add(row)
            await db.commit()
            await db.refresh(row)
            return self._to_listing(row)

    async def get_listing(self, listing_id: str, db: AsyncSession | None = None):
        async with get_async_db_context(db) as db:
            row = await db.get(MarketplaceListing, listing_id)
            return self._to_listing(row) if row else None

    async def list_listings(
        self,
        resource_type: Optional[str] = None,
        category: Optional[str] = None,
        q: Optional[str] = None,
        include_unpublished: bool = False,
        publisher_id: Optional[str] = None,
        db: AsyncSession | None = None,
    ):
        async with get_async_db_context(db) as db:
            stmt = select(MarketplaceListing).order_by(MarketplaceListing.downloads.desc(), MarketplaceListing.created_at.desc())
            if not include_unpublished:
                stmt = stmt.where(
                    MarketplaceListing.status == 'published',
                    MarketplaceListing.review_status == 'approved',
                )
            if resource_type:
                stmt = stmt.where(MarketplaceListing.resource_type == resource_type)
            if category:
                stmt = stmt.where(MarketplaceListing.category == category)
            if publisher_id:
                stmt = stmt.where(MarketplaceListing.publisher_id == publisher_id)
            if q:
                like = f'%{q}%'
                stmt = stmt.where(or_(MarketplaceListing.name.ilike(like), MarketplaceListing.description.ilike(like)))
            rows = (await db.execute(stmt)).scalars().all()
            return [self._to_listing(r) for r in rows]

    async def list_for_review(self, review_status: str = 'pending', db: AsyncSession | None = None):
        """Admin review queue: all listings with the given review_status, regardless of publish status."""
        async with get_async_db_context(db) as db:
            rows = (
                (
                    await db.execute(
                        select(MarketplaceListing)
                        .where(MarketplaceListing.review_status == review_status)
                        .order_by(MarketplaceListing.created_at.desc())
                    )
                )
                .scalars()
                .all()
            )
            return [self._to_listing(r) for r in rows]

    async def set_status(self, listing_id: str, status: str, db: AsyncSession | None = None) -> bool:
        async with get_async_db_context(db) as db:
            row = await db.get(MarketplaceListing, listing_id)
            if not row:
                return False
            row.status = status
            row.updated_at = int(time.time())
            await db.commit()
            return True

    async def set_review_status(self, listing_id: str, review_status: str, db: AsyncSession | None = None) -> bool:
        async with get_async_db_context(db) as db:
            row = await db.get(MarketplaceListing, listing_id)
            if not row:
                return False
            row.review_status = review_status
            row.updated_at = int(time.time())
            await db.commit()
            return True

    async def install(self, listing_id: str, user_id: str, team_id: Optional[str] = None, db: AsyncSession | None = None):
        """Record an install. Idempotent per (listing, user, team) — enforced by an explicit
        existence check because the unique constraint treats NULL team_id values as distinct."""
        from sqlalchemy.exc import IntegrityError

        async with get_async_db_context(db) as db:
            conds = [
                MarketplaceInstall.listing_id == listing_id,
                MarketplaceInstall.user_id == user_id,
                MarketplaceInstall.team_id == team_id if team_id else MarketplaceInstall.team_id.is_(None),
            ]
            existing = await db.scalar(select(MarketplaceInstall.id).where(and_(*conds)))
            if existing:
                return False
            now = int(time.time())
            try:
                async with db.begin_nested():
                    db.add(
                        MarketplaceInstall(
                            id=str(uuid.uuid4()),
                            listing_id=listing_id,
                            user_id=user_id,
                            team_id=team_id,
                            created_at=now,
                        )
                    )
            except IntegrityError:
                return False
            await db.execute(
                MarketplaceListing.__table__.update()
                .where(MarketplaceListing.id == listing_id)
                .values(downloads=cast(MarketplaceListing.downloads, Integer) + 1)
            )
            await db.commit()
            return True

    async def set_installed_resource(
        self, listing_id: str, user_id: str, team_id: Optional[str], installed_resource_id: str, db: AsyncSession | None = None
    ) -> bool:
        async with get_async_db_context(db) as db:
            conds = [
                MarketplaceInstall.listing_id == listing_id,
                MarketplaceInstall.user_id == user_id,
                MarketplaceInstall.team_id == team_id if team_id else MarketplaceInstall.team_id.is_(None),
            ]
            result = await db.execute(
                MarketplaceInstall.__table__.update().where(and_(*conds)).values(installed_resource_id=installed_resource_id)
            )
            await db.commit()
            return result.rowcount > 0

    async def uninstall(self, listing_id: str, user_id: str, team_id: Optional[str] = None, db: AsyncSession | None = None) -> bool:
        async with get_async_db_context(db) as db:
            conds = [MarketplaceInstall.listing_id == listing_id, MarketplaceInstall.user_id == user_id]
            conds.append(MarketplaceInstall.team_id == team_id if team_id else MarketplaceInstall.team_id.is_(None))
            result = await db.execute(delete(MarketplaceInstall).where(and_(*conds)))
            await db.commit()
            return result.rowcount > 0

    async def list_installs(self, user_id: str, db: AsyncSession | None = None):
        async with get_async_db_context(db) as db:
            rows = (
                await db.execute(
                    select(MarketplaceInstall)
                    .where(MarketplaceInstall.user_id == user_id)
                    .order_by(MarketplaceInstall.created_at.desc())
                )
            ).scalars().all()
            return [MarketplaceInstallModel.model_validate(r) for r in rows]

    @staticmethod
    def _to_listing(row: MarketplaceListing) -> MarketplaceListingModel:
        return MarketplaceListingModel(
            id=row.id,
            resource_type=row.resource_type,
            resource_id=row.resource_id,
            publisher_id=row.publisher_id,
            team_id=row.team_id,
            name=row.name,
            description=row.description,
            category=row.category,
            version=row.version,
            status=row.status,
            review_status=row.review_status,
            downloads=int(row.downloads or 0),
            created_at=row.created_at,
            updated_at=row.updated_at,
        )


Marketplace = MarketplaceTable()
