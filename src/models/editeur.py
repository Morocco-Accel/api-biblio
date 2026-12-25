from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db import Base


class Editeur(Base):
    __tablename__ = "editeur"

    id_editeur: Mapped[int] = mapped_column(primary_key=True)
    nom_fr: Mapped[str] = mapped_column(String(150))
    nom_ar: Mapped[str | None] = mapped_column(String(150))
    pays: Mapped[str | None] = mapped_column(String(80))

    livres: Mapped[list["Livre"]] = relationship(back_populates="editeur")
