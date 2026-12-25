"""noms et descriptions bilingues : colonnes _fr (renommées) et _ar (nouvelles)

Les colonnes existantes deviennent les versions françaises (données conservées) ;
les colonnes _ar sont ajoutées vides. Les champs _fr obligatoires gardent leur contrainte NOT NULL.

Revision ID: b7c2e9d4a1f3
Revises: 31f856ae6b83
Create Date: 2026-12-25 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'b7c2e9d4a1f3'
down_revision: Union[str, Sequence[str], None] = '31f856ae6b83'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # livre
    op.alter_column('livre', 'titre', new_column_name='titre_fr',
                    existing_type=sa.String(255), existing_nullable=False)
    op.add_column('livre', sa.Column('titre_ar', sa.String(255), nullable=True))
    op.alter_column('livre', 'description', new_column_name='description_fr',
                    existing_type=sa.Text(), existing_nullable=True)
    op.add_column('livre', sa.Column('description_ar', sa.Text(), nullable=True))

    # categorie
    op.alter_column('categorie', 'nom', new_column_name='nom_fr',
                    existing_type=sa.String(100), existing_nullable=False)
    op.add_column('categorie', sa.Column('nom_ar', sa.String(100), nullable=True))

    # editeur
    op.alter_column('editeur', 'nom', new_column_name='nom_fr',
                    existing_type=sa.String(150), existing_nullable=False)
    op.add_column('editeur', sa.Column('nom_ar', sa.String(150), nullable=True))

    # auteur
    op.alter_column('auteur', 'nom', new_column_name='nom_fr',
                    existing_type=sa.String(100), existing_nullable=False)
    op.alter_column('auteur', 'prenom', new_column_name='prenom_fr',
                    existing_type=sa.String(100), existing_nullable=True)
    op.add_column('auteur', sa.Column('nom_ar', sa.String(100), nullable=True))
    op.add_column('auteur', sa.Column('prenom_ar', sa.String(100), nullable=True))

    # utilisateur
    op.alter_column('utilisateur', 'nom', new_column_name='nom_fr',
                    existing_type=sa.String(100), existing_nullable=False)
    op.alter_column('utilisateur', 'prenom', new_column_name='prenom_fr',
                    existing_type=sa.String(100), existing_nullable=False)
    op.add_column('utilisateur', sa.Column('nom_ar', sa.String(100), nullable=True))
    op.add_column('utilisateur', sa.Column('prenom_ar', sa.String(100), nullable=True))


def downgrade() -> None:
    # utilisateur
    op.drop_column('utilisateur', 'prenom_ar')
    op.drop_column('utilisateur', 'nom_ar')
    op.alter_column('utilisateur', 'prenom_fr', new_column_name='prenom',
                    existing_type=sa.String(100), existing_nullable=False)
    op.alter_column('utilisateur', 'nom_fr', new_column_name='nom',
                    existing_type=sa.String(100), existing_nullable=False)

    # auteur
    op.drop_column('auteur', 'prenom_ar')
    op.drop_column('auteur', 'nom_ar')
    op.alter_column('auteur', 'prenom_fr', new_column_name='prenom',
                    existing_type=sa.String(100), existing_nullable=True)
    op.alter_column('auteur', 'nom_fr', new_column_name='nom',
                    existing_type=sa.String(100), existing_nullable=False)

    # editeur
    op.drop_column('editeur', 'nom_ar')
    op.alter_column('editeur', 'nom_fr', new_column_name='nom',
                    existing_type=sa.String(150), existing_nullable=False)

    # categorie
    op.drop_column('categorie', 'nom_ar')
    op.alter_column('categorie', 'nom_fr', new_column_name='nom',
                    existing_type=sa.String(100), existing_nullable=False)

    # livre
    op.drop_column('livre', 'description_ar')
    op.alter_column('livre', 'description_fr', new_column_name='description',
                    existing_type=sa.Text(), existing_nullable=True)
    op.drop_column('livre', 'titre_ar')
    op.alter_column('livre', 'titre_fr', new_column_name='titre',
                    existing_type=sa.String(255), existing_nullable=False)
