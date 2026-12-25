from datetime import date

from sqlalchemy import Boolean, Date, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db import Base
from src.models.enums import Role, str_enum


class Utilisateur(Base):
    __tablename__ = "utilisateur"

    id_utilisateur: Mapped[int] = mapped_column(primary_key=True)
    nom_fr: Mapped[str] = mapped_column(String(100))
    nom_ar: Mapped[str | None] = mapped_column(String(100))
    prenom_fr: Mapped[str] = mapped_column(String(100))
    prenom_ar: Mapped[str | None] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255), unique=True)
    mot_de_passe_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[Role] = mapped_column(str_enum(Role), default=Role.adherent)
    pic_profile: Mapped[str | None] = mapped_column(String(500))
    telephone: Mapped[str | None] = mapped_column(String(20))
    date_inscription: Mapped[date] = mapped_column(
        Date, server_default=text("(CURRENT_DATE)")
    )
    actif: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("1"))
    # Set on accounts created with a temporary password; cleared when the user changes it.
    doit_changer_mot_de_passe: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=text("0")
    )

    emprunts: Mapped[list["Emprunt"]] = relationship(back_populates="utilisateur")
    reservations: Mapped[list["Reservation"]] = relationship(back_populates="utilisateur")
    paniers: Mapped[list["Panier"]] = relationship(back_populates="utilisateur")
    commandes: Mapped[list["Commande"]] = relationship(back_populates="utilisateur")
    favoris: Mapped[list["Favori"]] = relationship(
        back_populates="utilisateur", cascade="all, delete-orphan"
    )
