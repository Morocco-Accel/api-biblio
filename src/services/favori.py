from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from src.models import Favori, Livre, Utilisateur


class LivreIntrouvable(Exception):
    pass


class DejaFavori(Exception):
    pass


class FavoriIntrouvable(Exception):
    pass


def lister_favoris(db: Session, utilisateur: Utilisateur) -> list[Favori]:
    """Most recently added first. Only the caller's own favourites are ever read."""
    stmt = (
        select(Favori)
        .options(
            selectinload(Favori.livre).selectinload(Livre.editeur),
            selectinload(Favori.livre).selectinload(Livre.categorie),
            selectinload(Favori.livre).selectinload(Livre.auteurs),
        )
        .where(Favori.id_utilisateur == utilisateur.id_utilisateur)
        .order_by(Favori.date_ajout.desc(), Favori.id_livre.desc())
    )
    return list(db.scalars(stmt).all())


def ajouter_favori(db: Session, utilisateur: Utilisateur, id_livre: int) -> Favori:
    if db.get(Livre, id_livre) is None:
        raise LivreIntrouvable()
    if db.get(Favori, (utilisateur.id_utilisateur, id_livre)) is not None:
        raise DejaFavori()
    favori = Favori(id_utilisateur=utilisateur.id_utilisateur, id_livre=id_livre)
    db.add(favori)
    db.commit()
    db.refresh(favori)
    return favori


def retirer_favori(db: Session, utilisateur: Utilisateur, id_livre: int) -> None:
    favori = db.get(Favori, (utilisateur.id_utilisateur, id_livre))
    if favori is None:
        raise FavoriIntrouvable()
    db.delete(favori)
    db.commit()
