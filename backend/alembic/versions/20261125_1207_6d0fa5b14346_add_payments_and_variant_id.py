"""add_payments_and_variant_id

Revision ID: 6d0fa5b14346
Revises: a99559e2e76f
Create Date: 2026-11-25 12:07:12.903038

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import Text
from sqlalchemy.dialects import postgresql
import app.core.database


# revision identifiers, used by Alembic.
revision: str = '6d0fa5b14346'
down_revision: Union[str, None] = 'a99559e2e76f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    is_pg = op.get_bind().dialect.name == "postgresql"
    method_type = (
        postgresql.ENUM('CASH', 'CREDIT_CARD', 'DEBIT_CARD', 'BANK_TRANSFER', 'LOYALTY_POINTS', 'MIXED', name='payment_method', create_type=False)
        if is_pg
        else sa.Enum('CASH', 'CREDIT_CARD', 'DEBIT_CARD', 'BANK_TRANSFER', 'LOYALTY_POINTS', 'MIXED', name='payment_method')
    )
    op.create_table('payments',
    sa.Column('order_id', app.core.database.GUID(), nullable=False),
    sa.Column('method', method_type, nullable=False),
    sa.Column('amount', sa.Numeric(precision=12, scale=2), nullable=False),
    sa.Column('reference', sa.String(length=100), nullable=True),
    sa.Column('status', sa.String(length=20), server_default=sa.text("'CAPTURED'"), nullable=False),
    sa.Column('paid_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('created_by', app.core.database.GUID(), nullable=True),
    sa.Column('id', app.core.database.GUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.CheckConstraint('amount > 0', name='ck_payments_amount_positive'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['order_id'], ['sales_orders.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_payments_created_by'), 'payments', ['created_by'], unique=False)
    op.create_index(op.f('ix_payments_order_id'), 'payments', ['order_id'], unique=False)
    op.create_index(op.f('ix_payments_paid_at'), 'payments', ['paid_at'], unique=False)
    if is_pg:
        op.execute('ALTER TABLE public."payments" ENABLE ROW LEVEL SECURITY')
        op.execute(
            """
            INSERT INTO public.payments (order_id, method, amount, reference, status, paid_at, created_by)
            SELECT id, payment_method, total_amount, payment_reference, 'CAPTURED', created_at, cashier_id
            FROM public.sales_orders
            WHERE total_amount > 0
            """
        )
    op.add_column('inventory', sa.Column('variant_id', app.core.database.GUID(), nullable=True))
    op.drop_constraint('uq_inventory_product_location', 'inventory', type_='unique')
    op.create_index(op.f('ix_inventory_variant_id'), 'inventory', ['variant_id'], unique=False)
    op.create_index('uq_inventory_prod_loc_no_variant', 'inventory', ['product_id', 'location_id'], unique=True, postgresql_where=sa.text('variant_id IS NULL'), sqlite_where=sa.text('variant_id IS NULL'))
    op.create_index('uq_inventory_prod_loc_variant', 'inventory', ['product_id', 'location_id', 'variant_id'], unique=True, postgresql_where=sa.text('variant_id IS NOT NULL'), sqlite_where=sa.text('variant_id IS NOT NULL'))
    op.create_foreign_key('fk_inventory_variant_id', 'inventory', 'product_variants', ['variant_id'], ['id'], ondelete='RESTRICT')
    op.add_column('purchase_order_items', sa.Column('variant_id', app.core.database.GUID(), nullable=True))
    op.create_index(op.f('ix_purchase_order_items_variant_id'), 'purchase_order_items', ['variant_id'], unique=False)
    op.create_foreign_key('fk_purchase_order_items_variant_id', 'purchase_order_items', 'product_variants', ['variant_id'], ['id'], ondelete='RESTRICT')
    op.add_column('sales_order_items', sa.Column('variant_id', app.core.database.GUID(), nullable=True))
    op.create_index(op.f('ix_sales_order_items_variant_id'), 'sales_order_items', ['variant_id'], unique=False)
    op.create_foreign_key('fk_sales_order_items_variant_id', 'sales_order_items', 'product_variants', ['variant_id'], ['id'], ondelete='RESTRICT')


def downgrade() -> None:
    op.drop_constraint('fk_sales_order_items_variant_id', 'sales_order_items', type_='foreignkey')
    op.drop_index(op.f('ix_sales_order_items_variant_id'), table_name='sales_order_items')
    op.drop_column('sales_order_items', 'variant_id')
    op.drop_constraint('fk_purchase_order_items_variant_id', 'purchase_order_items', type_='foreignkey')
    op.drop_index(op.f('ix_purchase_order_items_variant_id'), table_name='purchase_order_items')
    op.drop_column('purchase_order_items', 'variant_id')
    op.drop_constraint('fk_inventory_variant_id', 'inventory', type_='foreignkey')
    op.drop_index('uq_inventory_prod_loc_variant', table_name='inventory', postgresql_where=sa.text('variant_id IS NOT NULL'), sqlite_where=sa.text('variant_id IS NOT NULL'))
    op.drop_index('uq_inventory_prod_loc_no_variant', table_name='inventory', postgresql_where=sa.text('variant_id IS NULL'), sqlite_where=sa.text('variant_id IS NULL'))
    op.drop_index(op.f('ix_inventory_variant_id'), table_name='inventory')
    op.create_unique_constraint('uq_inventory_product_location', 'inventory', ['product_id', 'location_id'])
    op.drop_column('inventory', 'variant_id')
    op.drop_index(op.f('ix_payments_paid_at'), table_name='payments')
    op.drop_index(op.f('ix_payments_order_id'), table_name='payments')
    op.drop_index(op.f('ix_payments_created_by'), table_name='payments')
    op.drop_table('payments')
