"""enable_rls_on_warehouse_tables

Revision ID: 0f5721648376
Revises: 83640f077923
Create Date: 2026-11-25 10:55:58.118008

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import Text
import app.core.database


# revision identifiers, used by Alembic.
revision: str = '0f5721648376'
down_revision: Union[str, None] = '83640f077923'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


WAREHOUSE_TABLES = (
    "dw_dim_date",
    "dw_dim_product",
    "dw_dim_customer",
    "dw_fact_sales",
    "dw_fact_inventory_snapshot",
    "dw_mart_daily_sales",
    "dw_mart_product_performance",
    "dw_mart_customer_ltv",
    "dw_pipeline_runs",
)


def upgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        for table_name in WAREHOUSE_TABLES:
            op.execute(f'ALTER TABLE public."{table_name}" ENABLE ROW LEVEL SECURITY')


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        for table_name in WAREHOUSE_TABLES:
            op.execute(f'ALTER TABLE public."{table_name}" DISABLE ROW LEVEL SECURITY')
