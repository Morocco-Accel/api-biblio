from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, Integer, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db import Base


class LigneCommande(Base):
    __tablename__ = "ligne_commande"
    __table_args__ = (
        CheckConstraint("quantite > 0", name="ck_ligne_commande_quantite"),
        CheckConstraint("prix_unitaire >= 0", name="ck_ligne_commande_prix"),
    )

    id_ligne_commande: Mapped[int] = mapped_column(primary_key=True)
    id_commande: Mapped[int] = mapped_column(
        ForeignKey("commande.id_commande", ondelete="CASCADE")
    )
    id_livre: Mapped[int] = mapped_column(ForeignKey("livre.id_livre"))
    quantite: Mapped[int] = mapped_column(Integer)
    prix_unitaire: Mapped[Decimal] = mapped_column(Numeric(10, 2))  # price at purchase time

    commande: Mapped["Commande"] = relationship(back_populates="lignes")
    livre: Mapped["Livre"] = relationship(back_populates="lignes_commande")
