"""enable_rls_on_alembic_version

Revision ID: f57f06834a6c
Revises: bf0554fa286d
Create Date: 2026-11-25 11:33:44.845546

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import Text
import app.core.database


# revision identifiers, used by Alembic.
revision: str = 'f57f06834a6c'
down_revision: Union[str, None] = 'bf0554fa286d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute('ALTER TABLE public."alembic_version" ENABLE ROW LEVEL SECURITY')


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute('ALTER TABLE public."alembic_version" DISABLE ROW LEVEL SECURITY')
