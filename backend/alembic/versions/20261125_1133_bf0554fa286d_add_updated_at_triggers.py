"""add_updated_at_triggers

Revision ID: bf0554fa286d
Revises: a607a7d3c7b0
Create Date: 2026-11-25 11:33:26.484964

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import Text
import app.core.database


# revision identifiers, used by Alembic.
revision: str = 'bf0554fa286d'
down_revision: Union[str, None] = 'a607a7d3c7b0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


UPDATED_AT_TABLES = (
    "categories",
    "customers",
    "products",
    "product_variants",
    "purchase_orders",
    "reports",
    "roles",
    "sales_orders",
    "scheduled_reports",
    "storage_locations",
    "suppliers",
    "users",
)


def upgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            """
            CREATE OR REPLACE FUNCTION public.set_updated_at()
            RETURNS TRIGGER
            LANGUAGE plpgsql
            AS $$
            BEGIN
                NEW.updated_at = now();
                RETURN NEW;
            END;
            $$;
            """
        )
        for table_name in UPDATED_AT_TABLES:
            op.execute(
                f"""
                CREATE TRIGGER trg_{table_name}_set_updated_at
                BEFORE UPDATE ON public."{table_name}"
                FOR EACH ROW
                EXECUTE FUNCTION public.set_updated_at();
                """
            )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        for table_name in UPDATED_AT_TABLES:
            op.execute(
                f'DROP TRIGGER IF EXISTS trg_{table_name}_set_updated_at ON public."{table_name}";'
            )
        op.execute("DROP FUNCTION IF EXISTS public.set_updated_at();")
