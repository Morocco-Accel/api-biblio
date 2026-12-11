from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db import Base


class Favori(Base):
    """A book an account marked as favourite. One row per (user, book): the composite key prevents duplicates."""

    __tablename__ = "favori"

    id_utilisateur: Mapped[int] = mapped_column(
        ForeignKey("utilisateur.id_utilisateur", ondelete="CASCADE"), primary_key=True
    )
    id_livre: Mapped[int] = mapped_column(
        ForeignKey("livre.id_livre", ondelete="CASCADE"), primary_key=True
    )
    date_ajout: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    utilisateur: Mapped["Utilisateur"] = relationship(back_populates="favoris")
    livre: Mapped["Livre"] = relationship(back_populates="favoris")
