"""add_check_constraints

Revision ID: 4455052b7bf4
Revises: 9dc8d160ba9a
Create Date: 2026-11-25 11:38:01.766321

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import Text
import app.core.database


# revision identifiers, used by Alembic.
revision: str = '4455052b7bf4'
down_revision: Union[str, None] = '9dc8d160ba9a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


CHECK_CONSTRAINTS = [
    ("inventory", "ck_inventory_qty_on_hand_non_negative", "quantity_on_hand >= 0"),
    ("inventory", "ck_inventory_qty_reserved_non_negative", "quantity_reserved >= 0"),
    ("inventory", "ck_inventory_qty_reserved_lte_on_hand", "quantity_reserved <= quantity_on_hand"),
    ("products", "ck_products_cost_price_non_negative", "cost_price >= 0"),
    ("products", "ck_products_selling_price_non_negative", "selling_price >= 0"),
    ("products", "ck_products_tax_rate_range", "tax_rate >= 0 AND tax_rate <= 1"),
    ("products", "ck_products_soft_delete_consistency", "is_deleted = (deleted_at IS NOT NULL)"),
    ("sales_order_items", "ck_sales_order_items_qty_positive", "quantity > 0"),
    ("sales_order_items", "ck_sales_order_items_discount_pct_range", "discount_pct >= 0 AND discount_pct <= 1"),
    ("sales_order_items", "ck_sales_order_items_tax_rate_range", "tax_rate >= 0 AND tax_rate <= 1"),
    ("return_items", "ck_return_items_qty_positive", "quantity > 0"),
    ("purchase_order_items", "ck_purchase_order_items_qty_ordered_positive", "quantity_ordered > 0"),
    ("purchase_order_items", "ck_purchase_order_items_qty_received_non_negative", "quantity_received >= 0"),
    ("purchase_order_items", "ck_purchase_order_items_qty_received_lte_ordered", "quantity_received <= quantity_ordered"),
    ("users", "ck_users_soft_delete_consistency", "is_deleted = (deleted_at IS NOT NULL)"),
    ("suppliers", "ck_suppliers_soft_delete_consistency", "is_deleted = (deleted_at IS NOT NULL)"),
    ("customers", "ck_customers_soft_delete_consistency", "is_deleted = (deleted_at IS NOT NULL)"),
]


def upgrade() -> None:
    is_pg = op.get_bind().dialect.name == "postgresql"
    for table_name, con_name, expr in CHECK_CONSTRAINTS:
        if is_pg:
            op.execute(f'ALTER TABLE public."{table_name}" ADD CONSTRAINT "{con_name}" CHECK ({expr}) NOT VALID')
            op.execute(f'ALTER TABLE public."{table_name}" VALIDATE CONSTRAINT "{con_name}"')
        else:
            op.create_check_constraint(con_name, table_name, expr)


def downgrade() -> None:
    is_pg = op.get_bind().dialect.name == "postgresql"
    for table_name, con_name, _ in reversed(CHECK_CONSTRAINTS):
        if is_pg:
            op.execute(f'ALTER TABLE public."{table_name}" DROP CONSTRAINT IF EXISTS "{con_name}"')
        else:
            op.drop_constraint(con_name, table_name, type_="check")
