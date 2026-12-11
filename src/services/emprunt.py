from sqlalchemy import exists, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from src.models import Amende, Emprunt, Exemplaire, Utilisateur
from src.models.enums import StatutExemplaire
from src.schemas.emprunt import EmpruntCreate, EmpruntReturn, EmpruntUpdate


class UtilisateurIntrouvable(Exception):
    """Unknown account, or one that is deactivated."""
    pass


class ExemplaireIntrouvable(Exception):
    pass


class ExemplaireIndisponible(Exception):
    pass


class EmpruntTermine(Exception):
    """The loan was already returned, so it can't change anymore."""
    pass


class EmpruntAvecAmendes(Exception):
    pass


class DateInvalide(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


def _charger(db: Session, id_emprunt: int) -> Emprunt | None:
    return db.scalar(
        select(Emprunt).options(selectinload(Emprunt.amendes)).where(Emprunt.id_emprunt == id_emprunt)
    )


def obtenir_emprunt(db: Session, id_emprunt: int) -> Emprunt | None:
    return _charger(db, id_emprunt)


def lister_emprunts(db: Session, id_utilisateur: int | None) -> list[Emprunt]:
    stmt = select(Emprunt.id_emprunt).order_by(Emprunt.id_emprunt)
    if id_utilisateur is not None:
        stmt = stmt.where(Emprunt.id_utilisateur == id_utilisateur)
    return [_charger(db, i) for i in db.scalars(stmt).all()]


def creer_emprunt(db: Session, data: EmpruntCreate) -> Emprunt:
    utilisateur = db.get(Utilisateur, data.id_utilisateur)
    if utilisateur is None or not utilisateur.actif:
        raise UtilisateurIntrouvable()
    exemplaire = db.get(Exemplaire, data.id_exemplaire)
    if exemplaire is None:
        raise ExemplaireIntrouvable()
    if exemplaire.statut != StatutExemplaire.disponible:
        raise ExemplaireIndisponible()

    emprunt = Emprunt(
        id_utilisateur=data.id_utilisateur,
        id_exemplaire=data.id_exemplaire,
        date_emprunt=data.date_emprunt,
        date_retour_prevue=data.date_retour_prevue,
    )
    exemplaire.statut = StatutExemplaire.emprunte
    db.add(emprunt)
    try:
        db.commit()
    except IntegrityError:
        # The unique index on active loans caught a concurrent loan of the same copy.
        db.rollback()
        raise ExemplaireIndisponible()
    return _charger(db, emprunt.id_emprunt)


def modifier_emprunt(db: Session, emprunt: Emprunt, data: EmpruntUpdate) -> Emprunt:
    if emprunt.date_retour_effective is not None:
        raise EmpruntTermine()
    nouvelle = data.date_retour_prevue
    if nouvelle is not None and nouvelle < emprunt.date_emprunt:
        raise DateInvalide("La date de retour prévue doit être après la date d'emprunt")
    if nouvelle is not None:
        emprunt.date_retour_prevue = nouvelle
    db.commit()
    return _charger(db, emprunt.id_emprunt)


def retourner_emprunt(db: Session, emprunt: Emprunt, data: EmpruntReturn) -> Emprunt:
    if emprunt.date_retour_effective is not None:
        raise EmpruntTermine()
    if data.date_retour_effective < emprunt.date_emprunt:
        raise DateInvalide("La date de retour ne peut pas précéder la date d'emprunt")
    emprunt.date_retour_effective = data.date_retour_effective
    exemplaire = emprunt.exemplaire
    if exemplaire.statut == StatutExemplaire.emprunte:
        exemplaire.statut = StatutExemplaire.disponible
    db.commit()
    return _charger(db, emprunt.id_emprunt)


def supprimer_emprunt(db: Session, emprunt: Emprunt) -> None:
    """Refused while the loan has fines, so they aren't left pointing to nothing. Deleting an open
    loan frees its copy."""
    if db.scalar(select(exists().where(Amende.id_emprunt == emprunt.id_emprunt))):
        raise EmpruntAvecAmendes()
    if emprunt.date_retour_effective is None and emprunt.exemplaire.statut == StatutExemplaire.emprunte:
        emprunt.exemplaire.statut = StatutExemplaire.disponible
    db.delete(emprunt)
    db.commit()
