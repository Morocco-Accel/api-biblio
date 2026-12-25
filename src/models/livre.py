from decimal import Decimal
from typing import Optional

from sqlalchemy import CheckConstraint, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db import Base
from src.models.livre_auteur import livre_auteur


class Livre(Base):
    __tablename__ = "livre"
    __table_args__ = (
        CheckConstraint("quantite_totale >= 0", name="ck_livre_quantite_totale"),
        CheckConstraint("prix_vente >= 0", name="ck_livre_prix_vente"),
        CheckConstraint("stock_vente >= 0", name="ck_livre_stock_vente"),
    )

    id_livre: Mapped[int] = mapped_column(primary_key=True)
    isbn: Mapped[str] = mapped_column(String(13), unique=True)
    titre_fr: Mapped[str] = mapped_column(String(255))
    titre_ar: Mapped[str | None] = mapped_column(String(255))
    description_fr: Mapped[str | None] = mapped_column(Text)
    description_ar: Mapped[str | None] = mapped_column(Text)
    quantite_totale: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    annee_publication: Mapped[int | None] = mapped_column(Integer)
    prix_vente: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    stock_vente: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    id_editeur: Mapped[int | None] = mapped_column(ForeignKey("editeur.id_editeur"))
    id_categorie: Mapped[int | None] = mapped_column(ForeignKey("categorie.id_categorie"))

    editeur: Mapped[Optional["Editeur"]] = relationship(back_populates="livres")
    categorie: Mapped[Optional["Categorie"]] = relationship(back_populates="livres")
    auteurs: Mapped[list["Auteur"]] = relationship(
        secondary=livre_auteur, back_populates="livres"
    )
    exemplaires: Mapped[list["Exemplaire"]] = relationship(
        back_populates="livre", cascade="all, delete-orphan"
    )
    reservations: Mapped[list["Reservation"]] = relationship(back_populates="livre")
    lignes_panier: Mapped[list["LignePanier"]] = relationship(back_populates="livre")
    lignes_commande: Mapped[list["LigneCommande"]] = relationship(back_populates="livre")
    favoris: Mapped[list["Favori"]] = relationship(
        back_populates="livre", cascade="all, delete-orphan"
    )
