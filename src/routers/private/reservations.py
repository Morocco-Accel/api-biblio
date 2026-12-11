from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, Response, status

from dependencies import ActiveUser, AdminUser, DbSession
from src.core.roles import est_staff, peut_agir_sur
from src.schemas.emprunt import ReservationCreate, ReservationRead, ReservationUpdate
from src.services import reservation as service

# Accounts reserve books for themselves and can cancel their own reservations.
# Staff see every reservation and move them along (ready, fulfilled).
router = APIRouter(prefix="/reservations", tags=["reservations"])

Id = Annotated[int, Path(ge=1)]


def _charger_visible(db, utilisateur, id_reservation: int):
    reservation = service.obtenir_reservation(db, id_reservation)
    if reservation is None or not peut_agir_sur(
        utilisateur.role, utilisateur.id_utilisateur, reservation.id_utilisateur
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Réservation introuvable")
    return reservation


@router.get("", response_model=list[ReservationRead])
def lister_reservations(
    utilisateur: ActiveUser,
    db: DbSession,
    id_utilisateur: Annotated[int | None, Query(ge=1)] = None,
):
    filtre = id_utilisateur if est_staff(utilisateur.role) else utilisateur.id_utilisateur
    return [ReservationRead.model_validate(r) for r in service.lister_reservations(db, filtre)]


@router.get("/{id_reservation}", response_model=ReservationRead)
def obtenir_reservation(id_reservation: Id, utilisateur: ActiveUser, db: DbSession):
    return ReservationRead.model_validate(_charger_visible(db, utilisateur, id_reservation))


@router.post("", response_model=ReservationRead, status_code=status.HTTP_201_CREATED)
def creer_reservation(data: ReservationCreate, utilisateur: ActiveUser, db: DbSession):
    try:
        reservation = service.creer_reservation(db, utilisateur.id_utilisateur, data.id_livre)
    except service.LivreIntrouvable:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Livre introuvable")
    except service.ReservationDejaActive:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Vous avez déjà une réservation en cours pour ce livre")
    return ReservationRead.model_validate(reservation)


@router.patch("/{id_reservation}", response_model=ReservationRead)
def modifier_reservation(id_reservation: Id, data: ReservationUpdate, _admin: AdminUser, db: DbSession):
    reservation = service.obtenir_reservation(db, id_reservation)
    if reservation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Réservation introuvable")
    try:
        reservation = service.modifier_reservation(db, reservation, data)
    except service.ReservationHonoree:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Cette réservation est déjà honorée")
    return ReservationRead.model_validate(reservation)


@router.delete("/{id_reservation}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_reservation(id_reservation: Id, utilisateur: ActiveUser, db: DbSession):
    reservation = _charger_visible(db, utilisateur, id_reservation)
    try:
        service.supprimer_reservation(db, reservation)
    except service.ReservationHonoree:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Une réservation honorée ne peut pas être supprimée")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
