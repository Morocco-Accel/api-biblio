from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from src.models import Auteur, Categorie, Exemplaire, Livre
from src.models.enums import StatutExemplaire


@dataclass(frozen=True)
class FiltresLivres:
    """Every field is optional; an unset field doesn't restrict the search."""

    prix_min: Decimal | None = None
    prix_max: Decimal | None = None
    categorie: str | None = None
    auteur: str | None = None
    titre: str | None = None
    isbn: str | None = None


def _appliquer_filtres(stmt, filtres: FiltresLivres):
    if filtres.prix_min is not None:
        stmt = stmt.where(Livre.prix_vente >= filtres.prix_min)
    if filtres.prix_max is not None:
        stmt = stmt.where(Livre.prix_vente <= filtres.prix_max)
    if filtres.categorie:
        stmt = stmt.where(Livre.categorie.has(or_(Categorie.nom_fr.icontains(filtres.categorie, autoescape=True), Categorie.nom_ar.icontains(filtres.categorie, autoescape=True))))
    if filtres.auteur:
        # EXISTS subquery: a book with several matching authors is still returned once.
        motif = filtres.auteur
        stmt = stmt.where(
            Livre.auteurs.any(
                or_(
                    Auteur.nom_fr.icontains(motif, autoescape=True),
                    Auteur.nom_ar.icontains(motif, autoescape=True),
                    Auteur.prenom_fr.icontains(motif, autoescape=True),
                    Auteur.prenom_ar.icontains(motif, autoescape=True),
                )
            )
        )
    if filtres.titre:
        stmt = stmt.where(or_(Livre.titre_fr.icontains(filtres.titre, autoescape=True), Livre.titre_ar.icontains(filtres.titre, autoescape=True)))
    if filtres.isbn:
        # Hyphens and spaces are common in printed ISBNs; the table stores digits only.
        isbn = filtres.isbn.replace("-", "").replace(" ", "")
        stmt = stmt.where(Livre.isbn == isbn)
    return stmt


def obtenir_livre(db: Session, id_livre: int) -> Livre | None:
    """One book with publisher, category and authors loaded, or None if it doesn't exist."""
    stmt = (
        select(Livre)
        .options(
            selectinload(Livre.editeur),
            selectinload(Livre.categorie),
            selectinload(Livre.auteurs),
        )
        .where(Livre.id_livre == id_livre)
    )
    return db.scalar(stmt)


def compter_disponibles(db: Session, ids_livres: list[int]) -> dict[int, int]:
    """Exemplaires au statut « disponible » pour chaque livre demandé (0 si aucun)."""
    if not ids_livres:
        return {}
    lignes = db.execute(
        select(Exemplaire.id_livre, func.count(Exemplaire.id_exemplaire))
        .where(
            Exemplaire.id_livre.in_(ids_livres),
            Exemplaire.statut == StatutExemplaire.disponible,
        )
        .group_by(Exemplaire.id_livre)
    ).all()
    compte = dict(lignes)
    return {id_livre: compte.get(id_livre, 0) for id_livre in ids_livres}


def rechercher_livres(
    db: Session, filtres: FiltresLivres, page: int, taille: int
) -> tuple[list[Livre], int]:
    """Returns one page of books (with publisher, category and authors loaded) and the total count."""
    total = db.scalar(_appliquer_filtres(select(func.count()).select_from(Livre), filtres))

    stmt = _appliquer_filtres(
        select(Livre)
        .options(
            selectinload(Livre.editeur),
            selectinload(Livre.categorie),
            selectinload(Livre.auteurs),
        )
        .order_by(Livre.id_livre),
        filtres,
    )
    stmt = stmt.offset((page - 1) * taille).limit(taille)
    return list(db.scalars(stmt).all()), total
