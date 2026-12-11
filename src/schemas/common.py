from decimal import Decimal
from typing import Annotated, ClassVar, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

# Values mirror the enums in src/models. Kept as Literals so schemas don't import SQLAlchemy.
EtatExemplaire = Literal["neuf", "bon", "use", "abime"]
StatutExemplaire = Literal["disponible", "emprunte", "reserve", "perdu"]
StatutPanier = Literal["actif", "valide", "abandonne"]
TypeAction = Literal["reservation", "achat"]
StatutCommande = Literal["en_attente", "payee", "expediee", "livree", "annulee"]
StatutReservation = Literal["en_attente", "prete", "annulee", "honoree"]
Role = Literal["super_admin", "admin", "adherent"]

Money = Annotated[Decimal, Field(ge=0, max_digits=10, decimal_places=2)]


class ReadSchema(BaseModel):
    """Base for response models built from ORM objects."""

    model_config = ConfigDict(from_attributes=True)


class PatchModel(BaseModel):
    """Base for PATCH bodies: only the fields that are sent are changed.

    Fields listed in CHAMPS_OBLIGATOIRES may be left out, but not sent as null,
    because their columns are NOT NULL."""

    CHAMPS_OBLIGATOIRES: ClassVar[frozenset[str]] = frozenset()

    @model_validator(mode="after")
    def _refuser_null_sur_champ_obligatoire(self) -> Self:
        for champ in self.model_fields_set & self.CHAMPS_OBLIGATOIRES:
            if getattr(self, champ) is None:
                raise ValueError(f"{champ} ne peut pas être vide")
        return self
