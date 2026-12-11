"""add favori

Revision ID: 31f856ae6b83
Revises: d63af98486b5
Create Date: 2026-12-08 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '31f856ae6b83'
down_revision: Union[str, Sequence[str], None] = 'd63af98486b5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('favori',
    sa.Column('id_utilisateur', sa.Integer(), nullable=False),
    sa.Column('id_livre', sa.Integer(), nullable=False),
    sa.Column('date_ajout', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    sa.ForeignKeyConstraint(['id_livre'], ['livre.id_livre'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['id_utilisateur'], ['utilisateur.id_utilisateur'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id_utilisateur', 'id_livre')
    )


def downgrade() -> None:
    op.drop_table('favori')
