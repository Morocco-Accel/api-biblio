from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from src.models import Livre, Reservation
from src.models.enums import StatutReservation
from src.schemas.emprunt import ReservationUpdate


class LivreIntrouvable(Exception):
    pass


class ReservationDejaActive(Exception):
    """The account already has a waiting or ready reservation for this book."""
    pass


class ReservationHonoree(Exception):
    """A fulfilled reservation is final: it can't change or be deleted."""
    pass


def obtenir_reservation(db: Session, id_reservation: int) -> Reservation | None:
    return db.get(Reservation, id_reservation)


def lister_reservations(db: Session, id_utilisateur: int | None) -> list[Reservation]:
    stmt = select(Reservation).order_by(Reservation.id_reservation)
    if id_utilisateur is not None:
        stmt = stmt.where(Reservation.id_utilisateur == id_utilisateur)
    return list(db.scalars(stmt).all())


def creer_reservation(db: Session, id_utilisateur: int, id_livre: int) -> Reservation:
    if db.get(Livre, id_livre) is None:
        raise LivreIntrouvable()
    deja = db.scalar(
        select(
            exists().where(
                Reservation.id_utilisateur == id_utilisateur,
                Reservation.id_livre == id_livre,
                Reservation.statut.in_([StatutReservation.en_attente, StatutReservation.prete]),
            )
        )
    )
    if deja:
        raise ReservationDejaActive()
    reservation = Reservation(id_utilisateur=id_utilisateur, id_livre=id_livre)
    db.add(reservation)
    db.commit()
    db.refresh(reservation)
    return reservation


def modifier_reservation(db: Session, reservation: Reservation, data: ReservationUpdate) -> Reservation:
    if reservation.statut == StatutReservation.honoree:
        raise ReservationHonoree()
    if data.statut is not None:
        reservation.statut = data.statut
    db.commit()
    db.refresh(reservation)
    return reservation


def supprimer_reservation(db: Session, reservation: Reservation) -> None:
    if reservation.statut == StatutReservation.honoree:
        raise ReservationHonoree()
    db.delete(reservation)
    db.commit()
