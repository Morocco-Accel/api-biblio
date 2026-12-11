from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db import Base


class Categorie(Base):
    __tablename__ = "categorie"

    id_categorie: Mapped[int] = mapped_column(primary_key=True)
    nom: Mapped[str] = mapped_column(String(100), unique=True)

    livres: Mapped[list["Livre"]] = relationship(back_populates="categorie")
