from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db import Base
from src.models.livre_auteur import livre_auteur


class Auteur(Base):
    __tablename__ = "auteur"

    id_auteur: Mapped[int] = mapped_column(primary_key=True)
    nom_fr: Mapped[str] = mapped_column(String(100))
    nom_ar: Mapped[str | None] = mapped_column(String(100))
    prenom_fr: Mapped[str | None] = mapped_column(String(100))
    prenom_ar: Mapped[str | None] = mapped_column(String(100))
    nationalite: Mapped[str | None] = mapped_column(String(80))

    livres: Mapped[list["Livre"]] = relationship(
        secondary=livre_auteur, back_populates="auteurs"
    )
