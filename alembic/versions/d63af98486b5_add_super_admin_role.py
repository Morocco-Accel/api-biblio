"""add super_admin role

Revision ID: d63af98486b5
Revises: 19513afb0f60
Create Date: 2026-12-04 12:52:04.539795

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd63af98486b5'
down_revision: Union[str, Sequence[str], None] = '19513afb0f60'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # The role list is a CHECK constraint named "role" (created by str_enum). Alembic autogenerate
    # doesn't detect enum value changes, so the constraint is replaced by hand. MySQL 8.0.19+ and MariaDB 10.2.22+ (DROP CONSTRAINT works on both).
    op.execute("ALTER TABLE utilisateur DROP CONSTRAINT role")
    op.execute(
        "ALTER TABLE utilisateur ADD CONSTRAINT role "
        "CHECK (role IN ('super_admin', 'admin', 'adherent'))"
    )


def downgrade() -> None:
    # super_admin accounts can't be represented after the rollback, so they become admins.
    op.execute("UPDATE utilisateur SET role = 'admin' WHERE role = 'super_admin'")
    op.execute("ALTER TABLE utilisateur DROP CONSTRAINT role")
    op.execute(
        "ALTER TABLE utilisateur ADD CONSTRAINT role "
        "CHECK (role IN ('admin', 'adherent'))"
    )
