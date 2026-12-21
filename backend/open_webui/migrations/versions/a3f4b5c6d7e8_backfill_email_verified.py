"""backfill email_verified for existing users

Revision ID: a3f4b5c6d7e8
Revises: f7a8b9c0d1e2
Create Date: 2026-12-23

Accounts that existed before email verification was enforced are
grandfathered in as verified — only new password signups must verify.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = 'a3f4b5c6d7e8'
down_revision: str | None = 'f7a8b9c0d1e2'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    if 'user' not in sa.inspect(bind).get_table_names():
        return
    columns = {c['name'] for c in sa.inspect(bind).get_columns('user')}
    if 'email_verified' not in columns:
        return
    op.execute(sa.text("UPDATE \"user\" SET email_verified = true WHERE email_verified IS NULL"))


def downgrade() -> None:
    pass
