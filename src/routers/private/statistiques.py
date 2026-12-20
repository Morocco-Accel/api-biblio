from datetime import date

from fastapi import APIRouter

from dependencies import AdminUser, DbSession
from src.schemas.statistiques import (
    EmpruntsDuMois,
    EmpruntsEnCours,
    EtatFonds,
    EtatFondsItem,
    LivreLePlusEmprunte,
)
from src.services import statistiques as service

# Dashboard figures. Admin and super_admin only (AdminUser); adherents get 403.
router = APIRouter(prefix="/statistiques", tags=["statistiques"])


@router.get("/emprunts-en-cours", response_model=EmpruntsEnCours)
def emprunts_en_cours(_admin: AdminUser, db: DbSession):
    """Loans not yet returned, and how many of them are past their planned return date."""
    en_cours, en_retard = service.emprunts_en_cours(db, date.today())
    return EmpruntsEnCours(en_cours=en_cours, en_retard=en_retard)


@router.get("/emprunts-par-mois", response_model=list[EmpruntsDuMois])
def emprunts_par_mois(_admin: AdminUser, db: DbSession):
    """Loans started in each of the last 12 months (current month included), oldest first."""
    return [EmpruntsDuMois(mois=mois, nombre=n) for mois, n in service.emprunts_par_mois(db, date.today())]


@router.get("/etat-du-fonds", response_model=EtatFonds)
def etat_du_fonds(_admin: AdminUser, db: DbSession):
    """Copies by status (disponible, emprunte, reserve, perdu), with each share of the total."""
    lignes = service.etat_du_fonds(db)
    total = sum(n for _, n in lignes)
    items = [
        EtatFondsItem(
            statut=statut,
            nombre=n,
            pourcentage=round(n * 100 / total) if total else 0,
        )
        for statut, n in lignes
    ]
    return EtatFonds(total=total, items=items)


@router.get("/livres-les-plus-empruntes", response_model=list[LivreLePlusEmprunte])
def livres_les_plus_empruntes(_admin: AdminUser, db: DbSession):
    """Top 5 books by number of loans, all time."""
    return [
        LivreLePlusEmprunte(id_livre=id_livre, titre=titre, nombre_emprunts=n)
        for id_livre, titre, n in service.livres_les_plus_empruntes(db)
    ]
