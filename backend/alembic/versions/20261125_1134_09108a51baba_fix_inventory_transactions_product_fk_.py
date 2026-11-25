"""fix_inventory_transactions_product_fk_restrict

Revision ID: 09108a51baba
Revises: f57f06834a6c
Create Date: 2026-11-25 11:34:15.733408

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import Text
import app.core.database


# revision identifiers, used by Alembic.
revision: str = '09108a51baba'
down_revision: Union[str, None] = 'f57f06834a6c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint('inventory_transactions_product_id_fkey', 'inventory_transactions', type_='foreignkey')
    op.create_foreign_key('inventory_transactions_product_id_fkey', 'inventory_transactions', 'products', ['product_id'], ['id'], ondelete='RESTRICT')


def downgrade() -> None:
    op.drop_constraint('inventory_transactions_product_id_fkey', 'inventory_transactions', type_='foreignkey')
    op.create_foreign_key('inventory_transactions_product_id_fkey', 'inventory_transactions', 'products', ['product_id'], ['id'], ondelete='CASCADE')
