from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from src.schemas.catalogue import LivreRead
from src.schemas.common import PatchModel, ReadSchema, StatutCommande


class LigneCommandeCreate(BaseModel):
    """The price is never sent by the client: it is copied from the book when the order is placed."""

    id_livre: int = Field(ge=1)
    quantite: int = Field(default=1, gt=0)


class LigneCommandeUpdate(PatchModel):
    CHAMPS_OBLIGATOIRES = frozenset({"quantite"})

    quantite: int | None = Field(default=None, gt=0)


class LigneCommandeRead(ReadSchema):
    id_ligne_commande: int
    id_livre: int
    quantite: int
    prix_unitaire: Decimal
    livre: LivreRead


class CommandeCreate(BaseModel):
    lignes: list[LigneCommandeCreate] = Field(min_length=1)


class CommandeUpdate(PatchModel):
    CHAMPS_OBLIGATOIRES = frozenset({"statut"})

    statut: StatutCommande | None = None


class CommandeRead(ReadSchema):
    id_commande: int
    id_utilisateur: int
    date_commande: datetime
    statut: StatutCommande
    montant_total: Decimal
    lignes: list[LigneCommandeRead]
