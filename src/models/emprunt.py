from datetime import date

from sqlalchemy import CheckConstraint, Computed, Date, ForeignKey, Index, Integer, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db import Base


class Emprunt(Base):
    __tablename__ = "emprunt"
    __table_args__ = (
        CheckConstraint("date_retour_prevue >= date_emprunt", name="ck_emprunt_dates"),
        # Only one active loan per copy. The generated column is NULL once returned,
        # and the unique index ignores NULLs.
        Index("one_active_loan_per_copy", "exemplaire_actif", unique=True),
    )

    id_emprunt: Mapped[int] = mapped_column(primary_key=True)
    id_utilisateur: Mapped[int] = mapped_column(ForeignKey("utilisateur.id_utilisateur"))
    id_exemplaire: Mapped[int] = mapped_column(ForeignKey("exemplaire.id_exemplaire"))
    date_emprunt: Mapped[date] = mapped_column(Date, server_default=text("(CURRENT_DATE)"))
    date_retour_prevue: Mapped[date] = mapped_column(Date)
    date_retour_effective: Mapped[date | None] = mapped_column(Date)
    exemplaire_actif: Mapped[int | None] = mapped_column(
        Integer,
        Computed(
            "CASE WHEN date_retour_effective IS NULL THEN id_exemplaire END",
            persisted=True,
        ),
    )

    utilisateur: Mapped["Utilisateur"] = relationship(back_populates="emprunts")
    exemplaire: Mapped["Exemplaire"] = relationship(back_populates="emprunts")
    amendes: Mapped[list["Amende"]] = relationship(back_populates="emprunt")
