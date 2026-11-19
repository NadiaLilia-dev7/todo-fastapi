"""contrat dates utc codes etat colonnes snake case

Revision ID: 0ee3d06440b5
Revises: 658d76614555
Create Date: 2026-11-19 19:32:25.553218

Écrite à la main : autogenerate ne sait ni renommer une colonne (il la supprimerait,
avec ses données, puis en créerait une vide), ni convertir les dates existantes,
ni traduire les valeurs d'état.

upgrade :
1. vérifie que les lignes existantes peuvent passer en NOT NULL et que leurs états sont connus ;
2. renomme dateEch, dateCre, dateMaj en date_echeance, date_creation, date_maj ;
3. convertit date_creation et date_maj en timestamp with time zone (minuit UTC du jour enregistré) ;
4. remplace les libellés d'état par des codes stables ;
5. passe titre, etat et les trois dates en NOT NULL (description reste facultative) ;
6. ajoute une contrainte qui refuse tout autre état.
downgrade fait exactement l'inverse.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0ee3d06440b5'
down_revision: Union[str, Sequence[str], None] = '658d76614555'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

COLONNES_OBLIGATOIRES = {
    "titre": sa.String(),
    "etat": sa.String(),
    "date_echeance": sa.Date(),
    "date_creation": sa.DateTime(timezone=True),
    "date_maj": sa.DateTime(timezone=True),
}


def upgrade() -> None:
    """Upgrade schema."""
    connexion = op.get_bind()

    # 1. Vérifications : en cas de problème, rien n'est modifié (la migration est une seule transaction)
    vides = connexion.execute(sa.text(
        'SELECT count(*) FROM tache WHERE titre IS NULL OR etat IS NULL '
        'OR "dateEch" IS NULL OR "dateCre" IS NULL OR "dateMaj" IS NULL'
    )).scalar_one()
    if vides:
        raise RuntimeError(f"Migration arrêtée : {vides} tâche(s) ont un titre, un état ou une date vide.")
    inconnus = connexion.execute(sa.text(
        "SELECT count(*) FROM tache WHERE etat NOT IN ('A faire', 'En Cours', 'Terminée')"
    )).scalar_one()
    if inconnus:
        raise RuntimeError(f"Migration arrêtée : {inconnus} tâche(s) ont un état inconnu.")

    # 2. Renommages (les données restent dans leur colonne)
    op.alter_column("tache", "dateEch", new_column_name="date_echeance")
    op.alter_column("tache", "dateCre", new_column_name="date_creation")
    op.alter_column("tache", "dateMaj", new_column_name="date_maj")

    # 3. date → timestamp with time zone : le jour enregistré devient minuit UTC de ce jour.
    #    Sans AT TIME ZONE 'UTC', PostgreSQL utiliserait le fuseau réglé sur le serveur.
    for colonne in ("date_creation", "date_maj"):
        op.alter_column(
            "tache", colonne,
            type_=sa.DateTime(timezone=True), existing_type=sa.Date(),
            postgresql_using=f"{colonne}::timestamp AT TIME ZONE 'UTC'",
        )

    # 4. Libellés d'état → codes stables
    op.execute(
        "UPDATE tache SET etat = CASE etat "
        "WHEN 'A faire' THEN 'a_faire' WHEN 'En Cours' THEN 'en_cours' WHEN 'Terminée' THEN 'terminee' END"
    )

    # 5. NOT NULL, sauf description
    for colonne, type_colonne in COLONNES_OBLIGATOIRES.items():
        op.alter_column("tache", colonne, existing_type=type_colonne, nullable=False)

    # 6. La base refuse tout autre état
    op.create_check_constraint("ck_tache_etat", "tache", "etat IN ('a_faire', 'en_cours', 'terminee')")


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint("ck_tache_etat", "tache", type_="check")

    for colonne, type_colonne in COLONNES_OBLIGATOIRES.items():
        op.alter_column("tache", colonne, existing_type=type_colonne, nullable=True)

    op.execute(
        "UPDATE tache SET etat = CASE etat "
        "WHEN 'a_faire' THEN 'A faire' WHEN 'en_cours' THEN 'En Cours' WHEN 'terminee' THEN 'Terminée' END"
    )

    for colonne in ("date_creation", "date_maj"):
        op.alter_column(
            "tache", colonne,
            type_=sa.Date(), existing_type=sa.DateTime(timezone=True),
            postgresql_using=f"({colonne} AT TIME ZONE 'UTC')::date",
        )

    op.alter_column("tache", "date_echeance", new_column_name="dateEch")
    op.alter_column("tache", "date_creation", new_column_name="dateCre")
    op.alter_column("tache", "date_maj", new_column_name="dateMaj")
