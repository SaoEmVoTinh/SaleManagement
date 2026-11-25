"""remove_sales_order_item_unit_cost_default

Revision ID: 9dc8d160ba9a
Revises: d41aab6fdeaf
Create Date: 2026-11-25 11:36:12.176119

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import Text
import app.core.database


# revision identifiers, used by Alembic.
revision: str = '9dc8d160ba9a'
down_revision: Union[str, None] = 'd41aab6fdeaf'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column('sales_order_items', 'unit_cost', server_default=None)


def downgrade() -> None:
    op.alter_column('sales_order_items', 'unit_cost', server_default=sa.text('0.00'))
