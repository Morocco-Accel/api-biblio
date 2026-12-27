"""Applique les migrations Alembic jusqu'à la dernière révision au démarrage de l'application.

Appelé depuis le lifespan de main.py, avant l'amorçage du super admin. Une migration en échec
arrête le démarrage : le déploiement échoue au lieu de tourner sur un schéma incohérent.
"""

from pathlib import Path

from alembic import command
from alembic.config import Config

RACINE = Path(__file__).resolve().parents[2]


def appliquer_migrations() -> None:
    config = Config(str(RACINE / "alembic.ini"))
    config.set_main_option("script_location", str(RACINE / "alembic"))
    command.upgrade(config, "head")
