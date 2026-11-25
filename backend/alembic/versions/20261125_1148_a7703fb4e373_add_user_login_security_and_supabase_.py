"""add_user_login_security_and_supabase_auth_id

Revision ID: a7703fb4e373
Revises: a039c7ad7447
Create Date: 2026-11-25 11:48:58.248642

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import Text
import app.core.database


# revision identifiers, used by Alembic.
revision: str = 'a7703fb4e373'
down_revision: Union[str, None] = 'a039c7ad7447'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('users', sa.Column('last_login_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('users', sa.Column('failed_login_attempts', sa.Integer(), server_default=sa.text('0'), nullable=False))
    op.add_column('users', sa.Column('locked_until', sa.DateTime(timezone=True), nullable=True))
    op.add_column('users', sa.Column('supabase_auth_id', app.core.database.GUID(), nullable=True))
    op.create_unique_constraint('uq_users_supabase_auth_id', 'users', ['supabase_auth_id'])
    op.create_check_constraint('ck_users_failed_login_attempts_non_negative', 'users', 'failed_login_attempts >= 0')


def downgrade() -> None:
    op.drop_constraint('ck_users_failed_login_attempts_non_negative', 'users', type_='check')
    op.drop_constraint('uq_users_supabase_auth_id', 'users', type_='unique')
    op.drop_column('users', 'supabase_auth_id')
    op.drop_column('users', 'locked_until')
    op.drop_column('users', 'failed_login_attempts')
    op.drop_column('users', 'last_login_at')
