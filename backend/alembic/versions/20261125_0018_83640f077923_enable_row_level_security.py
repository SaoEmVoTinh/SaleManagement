"""enable row level security

Revision ID: 83640f077923
Revises: 50b06fdb927e
Create Date: 2026-11-25 00:18:19.354028

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = '83640f077923'
down_revision: Union[str, None] = '50b06fdb927e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


APPLICATION_TABLES = (
    "categories",
    "customers",
    "roles",
    "storage_locations",
    "suppliers",
    "products",
    "users",
    "audit_logs",
    "customer_interactions",
    "inventory",
    "inventory_transactions",
    "product_variants",
    "purchase_orders",
    "reports",
    "sales_orders",
    "purchase_order_items",
    "returns",
    "sales_order_items",
    "scheduled_reports",
    "return_items",
)


def upgrade() -> None:
    for table_name in APPLICATION_TABLES:
        op.execute(
            f'ALTER TABLE public."{table_name}" ENABLE ROW LEVEL SECURITY'
        )


def downgrade() -> None:
    for table_name in APPLICATION_TABLES:
        op.execute(
            f'ALTER TABLE public."{table_name}" DISABLE ROW LEVEL SECURITY'
        )
