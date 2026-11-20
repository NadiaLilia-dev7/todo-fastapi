"""suppression index en double sur la cle primaire

Revision ID: 1a80f926e43c
Revises: 0ee3d06440b5
Create Date: 2026-11-20 19:32:48.025133

La clé primaire id a déjà son propre index (tache_pkey). L'index ix_tache_id, créé par
index=True dans le modèle d'origine, faisait doublon : PostgreSQL devait mettre à jour
deux index à chaque écriture, pour rien. Aucune donnée n'est touchée.
"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = '1a80f926e43c'
down_revision: Union[str, Sequence[str], None] = '0ee3d06440b5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.drop_index("ix_tache_id", table_name="tache")


def downgrade() -> None:
    """Downgrade schema."""
    op.create_index("ix_tache_id", "tache", ["id"], unique=False)
