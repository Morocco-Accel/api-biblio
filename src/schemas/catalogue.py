from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, Field

from src.schemas.common import EtatExemplaire, Money, PatchModel, ReadSchema, StatutExemplaire

Isbn = Annotated[str, Field(pattern=r"^\d{10}(\d{3})?$", description="ISBN-10 or ISBN-13, digits only")]


class EditeurCreate(BaseModel):
    nom_fr: str = Field(min_length=1, max_length=150)
    nom_ar: str | None = Field(default=None, max_length=150)
    pays: str | None = Field(default=None, max_length=80)


class EditeurRead(ReadSchema, EditeurCreate):
    id_editeur: int


class EditeurUpdate(PatchModel):
    """Partial update: only fields that are sent are changed."""

    CHAMPS_OBLIGATOIRES = frozenset({"nom_fr"})

    nom_fr: str | None = Field(default=None, min_length=1, max_length=150)
    nom_ar: str | None = Field(default=None, max_length=150)
    pays: str | None = Field(default=None, max_length=80)


class CategorieCreate(BaseModel):
    nom_fr: str = Field(min_length=1, max_length=100)
    nom_ar: str | None = Field(default=None, max_length=100)


class CategorieUpdate(PatchModel):
    """Partial update: only fields that are sent are changed."""

    CHAMPS_OBLIGATOIRES = frozenset({"nom_fr"})

    nom_fr: str | None = Field(default=None, min_length=1, max_length=100)
    nom_ar: str | None = Field(default=None, max_length=100)


class CategorieRead(ReadSchema, CategorieCreate):
    id_categorie: int


class AuteurCreate(BaseModel):
    nom_fr: str = Field(min_length=1, max_length=100)
    nom_ar: str | None = Field(default=None, max_length=100)
    prenom_fr: str | None = Field(default=None, max_length=100)
    prenom_ar: str | None = Field(default=None, max_length=100)
    nationalite: str | None = Field(default=None, max_length=80)


class AuteurUpdate(PatchModel):
    """Partial update: only fields that are sent are changed."""

    CHAMPS_OBLIGATOIRES = frozenset({"nom_fr"})

    nom_fr: str | None = Field(default=None, min_length=1, max_length=100)
    nom_ar: str | None = Field(default=None, max_length=100)
    prenom_fr: str | None = Field(default=None, max_length=100)
    prenom_ar: str | None = Field(default=None, max_length=100)
    nationalite: str | None = Field(default=None, max_length=80)


class AuteurRead(ReadSchema, AuteurCreate):
    id_auteur: int


class LivreCreate(BaseModel):
    isbn: Isbn
    titre_fr: str = Field(min_length=1, max_length=255)
    titre_ar: str | None = Field(default=None, max_length=255)
    description_fr: str | None = None
    description_ar: str | None = None
    quantite_totale: int = Field(default=1, ge=0)
    annee_publication: int | None = Field(default=None, ge=0, le=9999)
    prix_vente: Money | None = None
    stock_vente: int = Field(default=0, ge=0)
    id_editeur: int | None = None
    id_categorie: int | None = None
    auteur_ids: list[int] = Field(default_factory=list)


class LivreUpdate(PatchModel):
    """Partial update: only fields that are sent are changed. `auteur_ids` replaces the whole author list."""

    CHAMPS_OBLIGATOIRES = frozenset({"titre_fr", "quantite_totale", "stock_vente"})

    titre_fr: str | None = Field(default=None, min_length=1, max_length=255)
    titre_ar: str | None = Field(default=None, max_length=255)
    description_fr: str | None = None
    description_ar: str | None = None
    quantite_totale: int | None = Field(default=None, ge=0)
    annee_publication: int | None = Field(default=None, ge=0, le=9999)
    prix_vente: Money | None = None
    stock_vente: int | None = Field(default=None, ge=0)
    id_editeur: int | None = None
    id_categorie: int | None = None
    auteur_ids: list[int] | None = None


class EditeurResume(ReadSchema):
    """Publisher as shown inside a book (no id)."""

    nom_fr: str
    nom_ar: str | None = None
    pays: str | None


class CategorieResume(ReadSchema):
    """Category as shown inside a book (no id)."""

    nom_fr: str
    nom_ar: str | None = None


class AuteurResume(ReadSchema):
    """Author as shown inside a book (no id)."""

    nom_fr: str
    nom_ar: str | None = None
    prenom_fr: str | None
    prenom_ar: str | None = None
    nationalite: str | None


class LivreRead(ReadSchema):
    id_livre: int
    isbn: str
    titre_fr: str
    titre_ar: str | None = None
    description_fr: str | None
    description_ar: str | None = None
    quantite_totale: int
    annee_publication: int | None
    prix_vente: Decimal | None
    stock_vente: int
    editeur: EditeurResume | None
    categorie: CategorieResume | None
    auteurs: list[AuteurResume]
    # Exemplaires au statut « disponible ». Rempli par les routes publiques du catalogue ;
    # None ailleurs (les routes d'administration ne l'utilisent pas).
    nb_exemplaires_disponibles: int | None = None


class LivrePage(BaseModel):
    """One page of the book catalogue."""

    items: list[LivreRead]
    total: int
    page: int
    taille: int
    pages: int


class ExemplaireCreate(BaseModel):
    code_barre: str = Field(min_length=1, max_length=30)
    id_livre: int
    etat: EtatExemplaire = "bon"
    statut: StatutExemplaire = "disponible"


class ExemplaireUpdate(PatchModel):
    """Partial update: only fields that are sent are changed. The book a copy belongs to can't change."""

    CHAMPS_OBLIGATOIRES = frozenset({"code_barre", "etat", "statut"})

    code_barre: str | None = Field(default=None, min_length=1, max_length=30)
    etat: EtatExemplaire | None = None
    statut: StatutExemplaire | None = None


class ExemplaireRead(ReadSchema):
    id_exemplaire: int
    code_barre: str
    etat: EtatExemplaire
    statut: StatutExemplaire
    id_livre: int
