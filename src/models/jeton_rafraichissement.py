from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, func, text
from sqlalchemy.orm import Mapped, mapped_column

from src.db import Base


class JetonRafraichissement(Base):
    """One row per issued refresh token. Only the SHA-256 hash is stored, never the token."""

    __tablename__ = "jeton_rafraichissement"

    id_jeton: Mapped[int] = mapped_column(primary_key=True)
    id_utilisateur: Mapped[int] = mapped_column(
        ForeignKey("utilisateur.id_utilisateur", ondelete="CASCADE"), index=True
    )
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    date_creation: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    date_expiration: Mapped[datetime] = mapped_column(DateTime)
    revoque: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("0"))
