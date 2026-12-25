from sqlalchemy import exists, select
from sqlalchemy.orm import Session, selectinload

from src.models import (
    Auteur,
    Categorie,
    Editeur,
    Emprunt,
    Exemplaire,
    LigneCommande,
    LignePanier,
    Livre,
    Reservation,
)
from src.schemas.catalogue import LivreCreate, LivreUpdate


class IsbnDejaUtilise(Exception):
    pass


class ReferenceIntrouvable(Exception):
    """A publisher, category or author id in the request doesn't exist."""

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class LivreUtilise(Exception):
    """The book has loans, reservations, cart or order lines, so it can't be deleted without losing that history."""
    pass


def _charger_livre(db: Session, id_livre: int) -> Livre | None:
    # Same eager loading as the public catalogue, so the response has the same shape.
    return db.scalar(
        select(Livre)
        .options(
            selectinload(Livre.editeur),
            selectinload(Livre.categorie),
            selectinload(Livre.auteurs),
        )
        .where(Livre.id_livre == id_livre)
    )


def obtenir_livre(db: Session, id_livre: int) -> Livre | None:
    return _charger_livre(db, id_livre)


def _verifier_references(
    db: Session,
    *,
    id_editeur: int | None = None,
    id_categorie: int | None = None,
    auteur_ids: list[int] | None = None,
) -> None:
    if id_editeur is not None and db.get(Editeur, id_editeur) is None:
        raise ReferenceIntrouvable("Éditeur introuvable")
    if id_categorie is not None and db.get(Categorie, id_categorie) is None:
        raise ReferenceIntrouvable("Catégorie introuvable")
    if auteur_ids:
        trouves = set(db.scalars(select(Auteur.id_auteur).where(Auteur.id_auteur.in_(auteur_ids))).all())
        if trouves != set(auteur_ids):
            raise ReferenceIntrouvable("Un ou plusieurs auteurs sont introuvables")


def _charger_auteurs(db: Session, auteur_ids: list[int]) -> list[Auteur]:
    if not auteur_ids:
        return []
    return list(db.scalars(select(Auteur).where(Auteur.id_auteur.in_(auteur_ids))).all())


def _isbn_pris(db: Session, isbn: str, sauf: int | None = None) -> bool:
    stmt = select(Livre.id_livre).where(Livre.isbn == isbn)
    if sauf is not None:
        stmt = stmt.where(Livre.id_livre != sauf)
    return db.scalar(stmt.limit(1)) is not None


def creer_livre(db: Session, data: LivreCreate) -> Livre:
    if _isbn_pris(db, data.isbn):
        raise IsbnDejaUtilise()
    _verifier_references(
        db, id_editeur=data.id_editeur, id_categorie=data.id_categorie, auteur_ids=data.auteur_ids
    )

    livre = Livre(
        isbn=data.isbn,
        titre_fr=data.titre_fr,
        titre_ar=data.titre_ar,
        description_fr=data.description_fr,
        description_ar=data.description_ar,
        quantite_totale=data.quantite_totale,
        annee_publication=data.annee_publication,
        prix_vente=data.prix_vente,
        stock_vente=data.stock_vente,
        id_editeur=data.id_editeur,
        id_categorie=data.id_categorie,
        auteurs=_charger_auteurs(db, data.auteur_ids),
    )
    db.add(livre)
    db.commit()
    return _charger_livre(db, livre.id_livre)


def modifier_livre(db: Session, livre: Livre, data: LivreUpdate) -> Livre:
    changements = data.model_dump(exclude_unset=True)
    auteur_ids = changements.pop("auteur_ids", None)
    _verifier_references(
        db,
        id_editeur=changements.get("id_editeur"),
        id_categorie=changements.get("id_categorie"),
        auteur_ids=auteur_ids,
    )

    for champ, valeur in changements.items():
        setattr(livre, champ, valeur)
    if auteur_ids is not None:
        livre.auteurs = _charger_auteurs(db, auteur_ids)

    db.commit()
    return _charger_livre(db, livre.id_livre)


def supprimer_livre(db: Session, livre: Livre) -> None:
    """Refuses when any history points to the book. Copies, favourites and author links are removed with it."""
    emprunte = db.scalar(
        select(
            exists().where(
                Emprunt.id_exemplaire.in_(
                    select(Exemplaire.id_exemplaire).where(Exemplaire.id_livre == livre.id_livre)
                )
            )
        )
    )
    historique = (
        emprunte
        or db.scalar(select(exists().where(Reservation.id_livre == livre.id_livre)))
        or db.scalar(select(exists().where(LignePanier.id_livre == livre.id_livre)))
        or db.scalar(select(exists().where(LigneCommande.id_livre == livre.id_livre)))
    )
    if historique:
        raise LivreUtilise()
    db.delete(livre)
    db.commit()
