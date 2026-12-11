from datetime import date, datetime
from decimal import Decimal
from typing import Self

from pydantic import BaseModel, Field, model_validator

from src.schemas.common import Money, PatchModel, ReadSchema, StatutReservation


class EmpruntCreate(BaseModel):
    id_utilisateur: int
    id_exemplaire: int
    date_emprunt: date = Field(default_factory=date.today)
    date_retour_prevue: date

    @model_validator(mode="after")
    def return_not_before_loan(self) -> Self:
        if self.date_retour_prevue < self.date_emprunt:
            raise ValueError("date_retour_prevue must be on or after date_emprunt")
        return self


class EmpruntUpdate(PatchModel):
    """Only the planned return date can change. Once a loan is returned it is closed."""

    CHAMPS_OBLIGATOIRES = frozenset({"date_retour_prevue"})

    date_retour_prevue: date | None = None


class EmpruntReturn(BaseModel):
    date_retour_effective: date


class AmendeCreate(BaseModel):
    id_emprunt: int
    montant: Money


class AmendeUpdate(PatchModel):
    CHAMPS_OBLIGATOIRES = frozenset({"montant", "payee"})

    montant: Money | None = None
    payee: bool | None = None


class AmendeRead(ReadSchema):
    id_amende: int
    id_emprunt: int
    montant: Decimal
    payee: bool


class EmpruntRead(ReadSchema):
    id_emprunt: int
    id_utilisateur: int
    id_exemplaire: int
    date_emprunt: date
    date_retour_prevue: date
    date_retour_effective: date | None
    amendes: list[AmendeRead]


class ReservationCreate(BaseModel):
    id_livre: int = Field(ge=1)


class ReservationUpdate(PatchModel):
    CHAMPS_OBLIGATOIRES = frozenset({"statut"})

    statut: StatutReservation | None = None


class ReservationRead(ReadSchema):
    id_reservation: int
    id_utilisateur: int
    id_livre: int
    date_reservation: datetime
    statut: StatutReservation
