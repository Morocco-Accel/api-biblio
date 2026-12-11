from datetime import datetime
from typing import Self

from pydantic import BaseModel, Field, model_validator

from src.schemas.catalogue import LivreRead
from src.schemas.commande import CommandeRead
from src.schemas.common import PatchModel, ReadSchema, StatutPanier, TypeAction
from src.schemas.emprunt import ReservationRead


class LignePanierCreate(BaseModel):
    id_livre: int = Field(ge=1)
    type_action: TypeAction
    quantite: int = Field(default=1, gt=0)

    @model_validator(mode="after")
    def reservation_is_single_copy(self) -> Self:
        if self.type_action == "reservation" and self.quantite != 1:
            raise ValueError("a reservation is always for exactly one copy")
        return self


class LignePanierUpdate(PatchModel):
    CHAMPS_OBLIGATOIRES = frozenset({"quantite"})

    quantite: int | None = Field(default=None, gt=0)


class LignePanierRead(ReadSchema):
    id_ligne_panier: int
    id_livre: int
    type_action: TypeAction
    quantite: int
    livre: LivreRead


class PanierRead(ReadSchema):
    id_panier: int
    id_utilisateur: int
    statut: StatutPanier
    date_creation: datetime
    lignes: list[LignePanierRead]


class PanierValideRead(BaseModel):
    """Result of validating a cart: the order for the purchases, and reservations for the reserved books."""

    panier: PanierRead
    commande: CommandeRead | None
    reservations: list[ReservationRead]
