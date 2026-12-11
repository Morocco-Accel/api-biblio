from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, Response, status

from dependencies import ActiveUser, AdminUser, DbSession
from src.core.roles import est_staff, peut_agir_sur
from src.schemas.emprunt import AmendeCreate, AmendeRead, AmendeUpdate
from src.services import amende as service

# Staff manage fines. Adherents can read the fines on their own loans.
router = APIRouter(prefix="/amendes", tags=["amendes"])

Id = Annotated[int, Path(ge=1)]


def _charger_visible(db, utilisateur, id_amende: int):
    amende = service.obtenir_amende(db, id_amende)
    if amende is None or not peut_agir_sur(
        utilisateur.role, utilisateur.id_utilisateur, amende.emprunt.id_utilisateur
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Amende introuvable")
    return amende


@router.get("", response_model=list[AmendeRead])
def lister_amendes(
    utilisateur: ActiveUser,
    db: DbSession,
    id_utilisateur: Annotated[int | None, Query(ge=1)] = None,
    id_emprunt: Annotated[int | None, Query(ge=1)] = None,
    payee: bool | None = None,
):
    filtre = id_utilisateur if est_staff(utilisateur.role) else utilisateur.id_utilisateur
    return [AmendeRead.model_validate(a) for a in service.lister_amendes(db, filtre, id_emprunt, payee)]


@router.get("/{id_amende}", response_model=AmendeRead)
def obtenir_amende(id_amende: Id, utilisateur: ActiveUser, db: DbSession):
    return AmendeRead.model_validate(_charger_visible(db, utilisateur, id_amende))


@router.post("", response_model=AmendeRead, status_code=status.HTTP_201_CREATED)
def creer_amende(data: AmendeCreate, _admin: AdminUser, db: DbSession):
    try:
        amende = service.creer_amende(db, data)
    except service.EmpruntIntrouvable:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Emprunt introuvable")
    return AmendeRead.model_validate(amende)


@router.patch("/{id_amende}", response_model=AmendeRead)
def modifier_amende(id_amende: Id, data: AmendeUpdate, _admin: AdminUser, db: DbSession):
    amende = service.obtenir_amende(db, id_amende)
    if amende is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Amende introuvable")
    return AmendeRead.model_validate(service.modifier_amende(db, amende, data))


@router.delete("/{id_amende}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_amende(id_amende: Id, _admin: AdminUser, db: DbSession):
    amende = service.obtenir_amende(db, id_amende)
    if amende is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Amende introuvable")
    service.supprimer_amende(db, amende)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
