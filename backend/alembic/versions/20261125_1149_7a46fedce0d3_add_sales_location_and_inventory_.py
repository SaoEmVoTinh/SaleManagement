"""add_sales_location_and_inventory_transfer

Revision ID: 7a46fedce0d3
Revises: a7703fb4e373
Create Date: 2026-11-25 11:49:49.989521

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import Text
import app.core.database


# revision identifiers, used by Alembic.
revision: str = '7a46fedce0d3'
down_revision: Union[str, None] = 'a7703fb4e373'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('inventory_transactions', sa.Column('destination_location_id', app.core.database.GUID(), nullable=True))
    op.add_column('inventory_transactions', sa.Column('unit_cost', sa.Numeric(precision=12, scale=2), nullable=True))
    op.create_index(op.f('ix_inventory_transactions_destination_location_id'), 'inventory_transactions', ['destination_location_id'], unique=False)
    op.create_foreign_key('fk_inventory_transactions_destination_location_id', 'inventory_transactions', 'storage_locations', ['destination_location_id'], ['id'], ondelete='RESTRICT')
    op.create_check_constraint('ck_inventory_transactions_unit_cost_non_negative', 'inventory_transactions', 'unit_cost IS NULL OR unit_cost >= 0')
    op.create_check_constraint(
        'ck_inventory_transactions_transfer_locations',
        'inventory_transactions',
        "transaction_type <> 'TRANSFER' OR (location_id IS NOT NULL AND destination_location_id IS NOT NULL AND destination_location_id <> location_id)",
    )
    op.add_column('sales_orders', sa.Column('location_id', app.core.database.GUID(), nullable=True))
    op.create_index(op.f('ix_sales_orders_location_id'), 'sales_orders', ['location_id'], unique=False)
    op.create_foreign_key('fk_sales_orders_location_id', 'sales_orders', 'storage_locations', ['location_id'], ['id'], ondelete='RESTRICT')


def downgrade() -> None:
    op.drop_constraint('fk_sales_orders_location_id', 'sales_orders', type_='foreignkey')
    op.drop_index(op.f('ix_sales_orders_location_id'), table_name='sales_orders')
    op.drop_column('sales_orders', 'location_id')
    op.drop_constraint('ck_inventory_transactions_transfer_locations', 'inventory_transactions', type_='check')
    op.drop_constraint('ck_inventory_transactions_unit_cost_non_negative', 'inventory_transactions', type_='check')
    op.drop_constraint('fk_inventory_transactions_destination_location_id', 'inventory_transactions', type_='foreignkey')
    op.drop_index(op.f('ix_inventory_transactions_destination_location_id'), table_name='inventory_transactions')
    op.drop_column('inventory_transactions', 'unit_cost')
    op.drop_column('inventory_transactions', 'destination_location_id')
