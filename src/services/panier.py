from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from src.models import Livre, LignePanier, Panier, Reservation
from src.models.enums import StatutPanier, StatutReservation
from src.schemas.panier import LignePanierCreate, LignePanierUpdate
from src.services import commande as service_commande
from src.services.commande import LigneDejaPresente
from src.services.reservation import ReservationDejaActive


class PanierActifExistant(Exception):
    pass


class PanierNonActif(Exception):
    """Only an active cart can be changed or validated."""
    pass


class PanierValide(Exception):
    """A validated cart is kept as a record and can't be deleted."""
    pass


class PanierVide(Exception):
    pass


class LivreIntrouvable(Exception):
    pass


class LigneIntrouvable(Exception):
    pass


class ReservationQuantite(Exception):
    pass


def _charger(db: Session, id_panier: int) -> Panier | None:
    return db.scalar(
        select(Panier)
        .options(selectinload(Panier.lignes).selectinload(LignePanier.livre).selectinload(Livre.auteurs))
        .where(Panier.id_panier == id_panier)
    )


def obtenir_panier(db: Session, id_panier: int) -> Panier | None:
    return _charger(db, id_panier)


def panier_actif(db: Session, id_utilisateur: int) -> Panier | None:
    # Only one active cart per account (enforced by the database too).
    actif = db.scalar(
        select(Panier.id_panier).where(
            Panier.id_utilisateur == id_utilisateur, Panier.statut == StatutPanier.actif
        )
    )
    return _charger(db, actif) if actif is not None else None


def lister_paniers(db: Session, id_utilisateur: int | None) -> list[Panier]:
    stmt = select(Panier.id_panier).order_by(Panier.id_panier.desc())
    if id_utilisateur is not None:
        stmt = stmt.where(Panier.id_utilisateur == id_utilisateur)
    return [_charger(db, i) for i in db.scalars(stmt).all()]


def creer_panier(db: Session, id_utilisateur: int) -> Panier:
    if panier_actif(db, id_utilisateur) is not None:
        raise PanierActifExistant()
    panier = Panier(id_utilisateur=id_utilisateur)
    db.add(panier)
    db.commit()
    return _charger(db, panier.id_panier)


def _exiger_actif(panier: Panier) -> None:
    if panier.statut != StatutPanier.actif:
        raise PanierNonActif()


def supprimer_panier(db: Session, panier: Panier) -> None:
    if panier.statut == StatutPanier.valide:
        raise PanierValide()
    db.delete(panier)
    db.commit()


def ajouter_ligne(db: Session, panier: Panier, data: LignePanierCreate) -> LignePanier:
    _exiger_actif(panier)
    if db.get(Livre, data.id_livre) is None:
        raise LivreIntrouvable()
    if any(l.id_livre == data.id_livre for l in panier.lignes):
        raise LigneDejaPresente()
    ligne = LignePanier(
        id_panier=panier.id_panier,
        id_livre=data.id_livre,
        type_action=data.type_action,
        quantite=data.quantite,
    )
    db.add(ligne)
    db.commit()
    return ligne


def trouver_ligne(panier: Panier, id_ligne: int) -> LignePanier:
    for ligne in panier.lignes:
        if ligne.id_ligne_panier == id_ligne:
            return ligne
    raise LigneIntrouvable()


def modifier_ligne(db: Session, panier: Panier, ligne: LignePanier, data: LignePanierUpdate) -> LignePanier:
    _exiger_actif(panier)
    if data.quantite is not None:
        if ligne.type_action == "reservation" and data.quantite != 1:
            raise ReservationQuantite()
        ligne.quantite = data.quantite
    db.commit()
    return ligne


def supprimer_ligne(db: Session, panier: Panier, ligne: LignePanier) -> None:
    _exiger_actif(panier)
    panier.lignes.remove(ligne)
    db.commit()


def valider_panier(db: Session, panier: Panier) -> tuple[Panier, int | None, list[Reservation]]:
    """Turns the cart into records: purchases become one order, reservations become reservations.
    Returns the cart, the new order's id (or None), and the new reservations.
    Every check runs before anything is written, and everything is committed together."""
    _exiger_actif(panier)
    if not panier.lignes:
        raise PanierVide()

    achats = [(l.id_livre, l.quantite) for l in panier.lignes if l.type_action == "achat"]
    reservations_lignes = [l for l in panier.lignes if l.type_action == "reservation"]

    if achats:
        service_commande.verifier_lignes(db, achats)
    for ligne in reservations_lignes:
        deja = db.scalar(
            select(Reservation.id_reservation).where(
                Reservation.id_utilisateur == panier.id_utilisateur,
                Reservation.id_livre == ligne.id_livre,
                Reservation.statut.in_([StatutReservation.en_attente, StatutReservation.prete]),
            ).limit(1)
        )
        if deja is not None:
            raise ReservationDejaActive()

    commande = None
    if achats:
        commande = service_commande.creer_commande(db, panier.id_utilisateur, achats, commit=False)
    reservations = []
    for ligne in reservations_lignes:
        reservation = Reservation(id_utilisateur=panier.id_utilisateur, id_livre=ligne.id_livre)
        db.add(reservation)
        reservations.append(reservation)
    panier.statut = StatutPanier.valide
    db.commit()
    return _charger(db, panier.id_panier), (commande.id_commande if commande else None), reservations
