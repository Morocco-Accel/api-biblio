from sqlalchemy import Column, ForeignKey, Integer, Table

from src.db import Base

# Many-to-many association between livre and auteur.
livre_auteur = Table(
    "livre_auteur",
    Base.metadata,
    Column("id_livre", Integer, ForeignKey("livre.id_livre", ondelete="CASCADE"), primary_key=True),
    Column("id_auteur", Integer, ForeignKey("auteur.id_auteur", ondelete="CASCADE"), primary_key=True),
)
