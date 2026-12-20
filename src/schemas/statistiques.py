from pydantic import BaseModel

from src.schemas.common import StatutExemplaire


class EmpruntsDuMois(BaseModel):
    mois: str  # "YYYY-MM"
    nombre: int


class EtatFondsItem(BaseModel):
    statut: StatutExemplaire
    nombre: int
    pourcentage: int  # share of all copies, rounded to the nearest whole percent


class EtatFonds(BaseModel):
    total: int
    items: list[EtatFondsItem]


class LivreLePlusEmprunte(BaseModel):
    id_livre: int
    titre: str
    nombre_emprunts: int


class EmpruntsEnCours(BaseModel):
    en_cours: int
    en_retard: int
