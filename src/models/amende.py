from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Numeric, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db import Base


class Amende(Base):
    __tablename__ = "amende"
    __table_args__ = (
        CheckConstraint("montant >= 0", name="ck_amende_montant"),
    )

    id_amende: Mapped[int] = mapped_column(primary_key=True)
    id_emprunt: Mapped[int] = mapped_column(ForeignKey("emprunt.id_emprunt"))
    montant: Mapped[Decimal] = mapped_column(Numeric(8, 2))
    payee: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("0"))

    emprunt: Mapped["Emprunt"] = relationship(back_populates="amendes")
