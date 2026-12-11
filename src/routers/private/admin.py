import math
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Path, Query, Response, status

from dependencies import AdminUser, DbSession
from src.core.roles import ROLE_ADHERENT, roles_consultables
from src.schemas.common import Role
from src.schemas.utilisateur import (
    CompteTemporaireCreate,
    TemporaryAccountRead,
    UtilisateurAdminUpdate,
    UtilisateurPage,
    UtilisateurRead,
)
from src.services import utilisateur as service

router = APIRouter(prefix="/admin", tags=["admin"])

TAILLE_PAR_DEFAUT = 10
TAILLE_MAX = 100


@router.post(
    "/utilisateurs",
    response_model=TemporaryAccountRead,
    status_code=status.HTTP_201_CREATED,
)
def creer_adherent(data: CompteTemporaireCreate, _admin: AdminUser, db: DbSession):
    """Admins and super_admins create adherent accounts only. Admin accounts need a super_admin
    (see POST /auth/inscription/admin). The temporary password is returned once, in this response."""
    try:
        utilisateur, temporaire = service.creer_compte_temporaire(db, data, ROLE_ADHERENT)
    except service.EmailDejaUtilise:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Un compte existe déjà avec cet email")

    return TemporaryAccountRead(
        utilisateur=UtilisateurRead.model_validate(utilisateur),
        mot_de_passe_temporaire=temporaire,
    )


@router.get("/utilisateurs", response_model=UtilisateurPage)
def lister_utilisateurs(
    admin: AdminUser,
    db: DbSession,
    nom: Annotated[str | None, Query(max_length=100)] = None,
    prenom: Annotated[str | None, Query(max_length=100)] = None,
    email: Annotated[str | None, Query(max_length=255)] = None,
    telephone: Annotated[str | None, Query(max_length=20)] = None,
    statut: Annotated[Literal["actif", "inactif"] | None, Query(alias="status")] = None,
    role: Annotated[Role | None, Query()] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    taille: Annotated[int, Query(ge=1, le=TAILLE_MAX)] = TAILLE_PAR_DEFAUT,
):
    """super_admin: admin and adherent accounts. admin: adherent accounts only.
    Text filters match part of the value (case-insensitive). `status` is `actif` or `inactif`.
    `role` is limited to the roles the caller may see."""
    filtres = service.FiltresUtilisateurs(
        nom=nom,
        prenom=prenom,
        email=email,
        telephone=telephone,
        actif=None if statut is None else statut == "actif",
        role=role,
    )
    utilisateurs, total = service.rechercher_utilisateurs(
        db, roles_consultables(admin.role), filtres, page=page, taille=taille
    )
    return UtilisateurPage(
        items=[UtilisateurRead.model_validate(u) for u in utilisateurs],
        total=total,
        page=page,
        taille=taille,
        pages=math.ceil(total / taille) if total else 0,
    )


@router.delete("/utilisateurs/{id_utilisateur}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_utilisateur(id_utilisateur: Annotated[int, Path(ge=1)], admin: AdminUser, db: DbSession):
    """Same visibility as the list: super_admin may delete admin and adherent accounts, admin only adherent.
    Accounts with loans, reservations, carts or orders are refused with 409 to keep that history."""
    try:
        supprime = service.supprimer_utilisateur(db, id_utilisateur, roles_consultables(admin.role))
    except service.UtilisateurAvecHistorique:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ce compte a un historique (emprunts, réservations, paniers ou commandes) et ne peut pas être supprimé",
        )
    if not supprime:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Utilisateur introuvable")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/utilisateurs/{id_utilisateur}", response_model=UtilisateurRead)
def obtenir_utilisateur(id_utilisateur: Annotated[int, Path(ge=1)], admin: AdminUser, db: DbSession):
    """Same visibility as the list. An account the caller may not see returns 404, not 403,
    so the response doesn't reveal that it exists."""
    utilisateur = service.obtenir_utilisateur(db, id_utilisateur, roles_consultables(admin.role))
    if utilisateur is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Utilisateur introuvable")
    return UtilisateurRead.model_validate(utilisateur)


@router.patch("/utilisateurs/{id_utilisateur}", response_model=UtilisateurRead)
def modifier_utilisateur(
    id_utilisateur: Annotated[int, Path(ge=1)], data: UtilisateurAdminUpdate, admin: AdminUser, db: DbSession
):
    """Same visibility as the list (404 otherwise). Changing `role` needs a super_admin, and nobody
    can change their own role or status. Only the fields sent are changed."""
    utilisateur = service.obtenir_utilisateur(db, id_utilisateur, roles_consultables(admin.role))
    if utilisateur is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Utilisateur introuvable")
    try:
        utilisateur = service.modifier_utilisateur_admin(db, utilisateur, data, admin)
    except service.ModificationInterdite as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=e.message)
    return UtilisateurRead.model_validate(utilisateur)
