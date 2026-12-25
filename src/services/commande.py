from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from src.models import Commande, LigneCommande, Livre


class LivreIntrouvable(Exception):
    pass


class LivrePrixManquant(Exception):
    """The book has no price, so it can't be sold."""
    pass


class StockInsuffisant(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class LigneDejaPresente(Exception):
    pass


class LigneIntrouvable(Exception):
    pass


class CommandeNonModifiable(Exception):
    """Lines can only change while the order is still en_attente."""
    pass


class CommandeNonSupprimable(Exception):
    """Only cancelled orders can be deleted."""
    pass


class ActionInterdite(Exception):
    """The caller isn't allowed to do this (wrong role)."""

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class TransitionImpossible(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


# Allowed status changes. livree and annulee are final.
TRANSITIONS: dict[str, frozenset[str]] = {
    "en_attente": frozenset({"payee", "annulee"}),
    "payee": frozenset({"expediee", "annulee"}),
    "expediee": frozenset({"livree"}),
    "livree": frozenset(),
    "annulee": frozenset(),
}


def _valeur(statut) -> str:
    return getattr(statut, "value", statut)


def _charger(db: Session, id_commande: int) -> Commande | None:
    return db.scalar(
        select(Commande)
        .options(selectinload(Commande.lignes).selectinload(LigneCommande.livre).selectinload(Livre.auteurs))
        .where(Commande.id_commande == id_commande)
    )


def obtenir_commande(db: Session, id_commande: int) -> Commande | None:
    return _charger(db, id_commande)


def lister_commandes(db: Session, id_utilisateur: int | None) -> list[Commande]:
    stmt = select(Commande.id_commande).order_by(Commande.id_commande.desc())
    if id_utilisateur is not None:
        stmt = stmt.where(Commande.id_utilisateur == id_utilisateur)
    ids = list(db.scalars(stmt).all())
    return [_charger(db, i) for i in ids]


def _livre_vendable(db: Session, id_livre: int, quantite: int) -> Livre:
    livre = db.get(Livre, id_livre)
    if livre is None:
        raise LivreIntrouvable()
    if livre.prix_vente is None:
        raise LivrePrixManquant()
    if livre.stock_vente < quantite:
        raise StockInsuffisant(f"Stock insuffisant pour « {livre.titre_fr} » (disponible : {livre.stock_vente})")
    return livre


def verifier_lignes(db: Session, lignes: list[tuple[int, int]]) -> None:
    """Checks an order's lines without writing anything. Raises on the first problem."""
    ids = [id_livre for id_livre, _ in lignes]
    if len(set(ids)) != len(ids):
        raise LigneDejaPresente()
    for id_livre, quantite in lignes:
        _livre_vendable(db, id_livre, quantite)


def _recalculer(commande: Commande) -> None:
    commande.montant_total = sum(
        (ligne.prix_unitaire * ligne.quantite for ligne in commande.lignes), Decimal("0")
    )


def creer_commande(db: Session, id_utilisateur: int, lignes: list[tuple[int, int]], commit: bool = True) -> Commande:
    """Places an order: copies the book prices, decrements stock. With commit=False the caller
    commits (used when a cart validation writes several things at once)."""
    verifier_lignes(db, lignes)
    commande = Commande(id_utilisateur=id_utilisateur)
    for id_livre, quantite in lignes:
        livre = db.get(Livre, id_livre)
        livre.stock_vente -= quantite
        commande.lignes.append(
            LigneCommande(id_livre=id_livre, quantite=quantite, prix_unitaire=livre.prix_vente)
        )
    _recalculer(commande)
    db.add(commande)
    if commit:
        db.commit()
    else:
        db.flush()
    return commande


def modifier_statut(db: Session, commande: Commande, nouveau: str, est_staff: bool) -> Commande:
    actuel = _valeur(commande.statut)
    if nouveau == actuel:
        return commande
    if not est_staff:
        if nouveau != "annulee":
            raise ActionInterdite("Seul un administrateur peut faire avancer la commande")
        if actuel != "en_attente":
            raise ActionInterdite("Vous ne pouvez annuler qu'une commande en attente")
    if nouveau not in TRANSITIONS[actuel]:
        raise TransitionImpossible(f"Passage de « {actuel} » à « {nouveau} » impossible")

    if nouveau == "annulee":
        # Cancelling gives the copies back to stock.
        for ligne in commande.lignes:
            ligne.livre.stock_vente += ligne.quantite
    commande.statut = nouveau
    db.commit()
    return commande


def supprimer_commande(db: Session, commande: Commande) -> None:
    if _valeur(commande.statut) != "annulee":
        raise CommandeNonSupprimable()
    db.delete(commande)
    db.commit()


def _exiger_en_attente(commande: Commande) -> None:
    if _valeur(commande.statut) != "en_attente":
        raise CommandeNonModifiable()


def trouver_ligne(commande: Commande, id_ligne: int) -> LigneCommande:
    for ligne in commande.lignes:
        if ligne.id_ligne_commande == id_ligne:
            return ligne
    raise LigneIntrouvable()


def ajouter_ligne(db: Session, commande: Commande, id_livre: int, quantite: int) -> LigneCommande:
    _exiger_en_attente(commande)
    if any(l.id_livre == id_livre for l in commande.lignes):
        raise LigneDejaPresente()
    livre = _livre_vendable(db, id_livre, quantite)
    livre.stock_vente -= quantite
    ligne = LigneCommande(id_livre=id_livre, quantite=quantite, prix_unitaire=livre.prix_vente)
    commande.lignes.append(ligne)
    _recalculer(commande)
    db.commit()
    return ligne


def modifier_ligne(db: Session, commande: Commande, ligne: LigneCommande, quantite: int) -> LigneCommande:
    _exiger_en_attente(commande)
    delta = quantite - ligne.quantite
    if delta > 0 and ligne.livre.stock_vente < delta:
        raise StockInsuffisant(
            f"Stock insuffisant pour « {ligne.livre.titre_fr} » (disponible : {ligne.livre.stock_vente})"
        )
    ligne.livre.stock_vente -= delta
    ligne.quantite = quantite
    _recalculer(commande)
    db.commit()
    return ligne


def supprimer_ligne(db: Session, commande: Commande, ligne: LigneCommande) -> None:
    _exiger_en_attente(commande)
    ligne.livre.stock_vente += ligne.quantite
    commande.lignes.remove(ligne)
    _recalculer(commande)
    db.commit()
