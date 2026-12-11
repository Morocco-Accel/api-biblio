from datetime import datetime

from sqlalchemy import Computed, DateTime, ForeignKey, Index, Integer, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db import Base
from src.models.enums import StatutPanier, str_enum


class Panier(Base):
    __tablename__ = "panier"
    __table_args__ = (
        # MySQL has no partial indexes. This generated column holds the user ID
        # only for the active cart, and NULL otherwise. The unique index ignores
        # NULLs, so each user can have at most one active cart.
        Index("un_panier_actif_par_utilisateur", "actif_utilisateur", unique=True),
    )

    id_panier: Mapped[int] = mapped_column(primary_key=True)
    id_utilisateur: Mapped[int] = mapped_column(ForeignKey("utilisateur.id_utilisateur"))
    statut: Mapped[StatutPanier] = mapped_column(
        str_enum(StatutPanier), default=StatutPanier.actif
    )
    date_creation: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    actif_utilisateur: Mapped[int | None] = mapped_column(
        Integer,
        Computed(
            "CASE WHEN statut = 'actif' THEN id_utilisateur END",
            persisted=True,
        ),
    )

    utilisateur: Mapped["Utilisateur"] = relationship(back_populates="paniers")
    lignes: Mapped[list["LignePanier"]] = relationship(
        back_populates="panier", cascade="all, delete-orphan"
    )
