from sqlalchemy import CheckConstraint, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db import Base
from src.models.enums import TypeAction, str_enum


class LignePanier(Base):
    __tablename__ = "ligne_panier"
    __table_args__ = (
        CheckConstraint("quantite > 0", name="ck_ligne_panier_quantite"),
        # A reservation is always for one copy
        CheckConstraint(
            "type_action = 'achat' OR quantite = 1",
            name="ck_ligne_panier_reservation_qte",
        ),
        UniqueConstraint("id_panier", "id_livre", name="uq_ligne_panier_livre"),
    )

    id_ligne_panier: Mapped[int] = mapped_column(primary_key=True)
    id_panier: Mapped[int] = mapped_column(
        ForeignKey("panier.id_panier", ondelete="CASCADE")
    )
    id_livre: Mapped[int] = mapped_column(ForeignKey("livre.id_livre"))
    type_action: Mapped[TypeAction] = mapped_column(str_enum(TypeAction))
    quantite: Mapped[int] = mapped_column(Integer, default=1, server_default="1")

    panier: Mapped["Panier"] = relationship(back_populates="lignes")
    livre: Mapped["Livre"] = relationship(back_populates="lignes_panier")
