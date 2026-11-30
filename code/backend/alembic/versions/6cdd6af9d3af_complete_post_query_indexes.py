"""complete post query indexes

Revision ID: 6cdd6af9d3af
Revises: e32c91690dac
Create Date: 2026-11-30 11:47:38.085329

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '6cdd6af9d3af'
down_revision: Union[str, Sequence[str], None] = 'e32c91690dac'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_index('ix_posts_destination_id_created_at', 'posts', ['destination_id', 'created_at'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_posts_destination_id_created_at', table_name='posts')
