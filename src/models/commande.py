from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Numeric, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db import Base
from src.models.enums import StatutCommande, str_enum


class Commande(Base):
    __tablename__ = "commande"
    __table_args__ = (
        CheckConstraint("montant_total >= 0", name="ck_commande_montant"),
    )

    id_commande: Mapped[int] = mapped_column(primary_key=True)
    id_utilisateur: Mapped[int] = mapped_column(ForeignKey("utilisateur.id_utilisateur"))
    date_commande: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    statut: Mapped[StatutCommande] = mapped_column(
        str_enum(StatutCommande), default=StatutCommande.en_attente
    )
    montant_total: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("0"), server_default="0"
    )

    utilisateur: Mapped["Utilisateur"] = relationship(back_populates="commandes")
    lignes: Mapped[list["LigneCommande"]] = relationship(
        back_populates="commande", cascade="all, delete-orphan"
    )
