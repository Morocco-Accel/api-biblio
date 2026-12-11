from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db import Base
from src.models.enums import StatutReservation, str_enum


class Reservation(Base):
    __tablename__ = "reservation"

    id_reservation: Mapped[int] = mapped_column(primary_key=True)
    id_utilisateur: Mapped[int] = mapped_column(ForeignKey("utilisateur.id_utilisateur"))
    id_livre: Mapped[int] = mapped_column(ForeignKey("livre.id_livre"))
    date_reservation: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    statut: Mapped[StatutReservation] = mapped_column(
        str_enum(StatutReservation), default=StatutReservation.en_attente
    )

    utilisateur: Mapped["Utilisateur"] = relationship(back_populates="reservations")
    livre: Mapped["Livre"] = relationship(back_populates="reservations")
