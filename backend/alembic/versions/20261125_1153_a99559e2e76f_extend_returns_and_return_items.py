"""extend_returns_and_return_items

Revision ID: a99559e2e76f
Revises: 989e23805126
Create Date: 2026-11-25 11:53:15.083958

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import Text
import app.core.database


# revision identifiers, used by Alembic.
revision: str = 'a99559e2e76f'
down_revision: Union[str, None] = '989e23805126'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('return_items', sa.Column('original_item_id', app.core.database.GUID(), nullable=True))
    op.add_column('return_items', sa.Column('location_id', app.core.database.GUID(), nullable=True))
    op.create_index(op.f('ix_return_items_location_id'), 'return_items', ['location_id'], unique=False)
    op.create_index(op.f('ix_return_items_original_item_id'), 'return_items', ['original_item_id'], unique=False)
    op.create_foreign_key('fk_return_items_location_id', 'return_items', 'storage_locations', ['location_id'], ['id'], ondelete='RESTRICT')
    op.create_foreign_key('fk_return_items_original_item_id', 'return_items', 'sales_order_items', ['original_item_id'], ['id'], ondelete='RESTRICT')
    op.add_column('returns', sa.Column('approved_by', app.core.database.GUID(), nullable=True))
    op.add_column('returns', sa.Column('refund_method', sa.Enum('CASH', 'CREDIT_CARD', 'DEBIT_CARD', 'BANK_TRANSFER', 'LOYALTY_POINTS', 'MIXED', name='payment_method'), nullable=True))
    op.add_column('returns', sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False))
    op.create_index(op.f('ix_returns_approved_by'), 'returns', ['approved_by'], unique=False)
    op.create_foreign_key('fk_returns_approved_by', 'returns', 'users', ['approved_by'], ['id'], ondelete='SET NULL')
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            """
            CREATE TRIGGER trg_returns_set_updated_at
            BEFORE UPDATE ON public."returns"
            FOR EACH ROW
            EXECUTE FUNCTION public.set_updated_at();
            """
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute('DROP TRIGGER IF EXISTS trg_returns_set_updated_at ON public."returns";')
    op.drop_constraint('fk_returns_approved_by', 'returns', type_='foreignkey')
    op.drop_index(op.f('ix_returns_approved_by'), table_name='returns')
    op.drop_column('returns', 'updated_at')
    op.drop_column('returns', 'refund_method')
    op.drop_column('returns', 'approved_by')
    op.drop_constraint('fk_return_items_original_item_id', 'return_items', type_='foreignkey')
    op.drop_constraint('fk_return_items_location_id', 'return_items', type_='foreignkey')
    op.drop_index(op.f('ix_return_items_original_item_id'), table_name='return_items')
    op.drop_index(op.f('ix_return_items_location_id'), table_name='return_items')
    op.drop_column('return_items', 'location_id')
    op.drop_column('return_items', 'original_item_id')
