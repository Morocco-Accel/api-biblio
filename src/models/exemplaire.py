from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db import Base
from src.models.enums import EtatExemplaire, StatutExemplaire, str_enum


class Exemplaire(Base):
    __tablename__ = "exemplaire"

    id_exemplaire: Mapped[int] = mapped_column(primary_key=True)
    code_barre: Mapped[str] = mapped_column(String(30), unique=True)
    etat: Mapped[EtatExemplaire] = mapped_column(
        str_enum(EtatExemplaire), default=EtatExemplaire.bon
    )
    statut: Mapped[StatutExemplaire] = mapped_column(
        str_enum(StatutExemplaire), default=StatutExemplaire.disponible
    )
    id_livre: Mapped[int] = mapped_column(ForeignKey("livre.id_livre", ondelete="CASCADE"))

    livre: Mapped["Livre"] = relationship(back_populates="exemplaires")
    emprunts: Mapped[list["Emprunt"]] = relationship(back_populates="exemplaire")
