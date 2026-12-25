from sqlalchemy import exists, func, select
from sqlalchemy.orm import Session

from src.models import Categorie, Livre
from src.schemas.catalogue import CategorieCreate, CategorieUpdate


class CategorieDejaExistante(Exception):
    pass


class CategorieUtilisee(Exception):
    """Books still use this category, so it can't be deleted."""
    pass


def _nom_pris(db: Session, nom_fr: str, sauf: int | None = None) -> bool:
    # Case-insensitive, so "Roman" and "roman" can't coexist.
    stmt = select(Categorie.id_categorie).where(func.lower(Categorie.nom_fr) == nom_fr.lower())
    if sauf is not None:
        stmt = stmt.where(Categorie.id_categorie != sauf)
    return db.scalar(stmt.limit(1)) is not None


def lister_categories(db: Session) -> list[Categorie]:
    return list(db.scalars(select(Categorie).order_by(Categorie.id_categorie)).all())


def obtenir_categorie(db: Session, id_categorie: int) -> Categorie | None:
    return db.get(Categorie, id_categorie)


def creer_categorie(db: Session, data: CategorieCreate) -> Categorie:
    if _nom_pris(db, data.nom_fr):
        raise CategorieDejaExistante()
    categorie = Categorie(nom_fr=data.nom_fr, nom_ar=data.nom_ar)
    db.add(categorie)
    db.commit()
    db.refresh(categorie)
    return categorie


def modifier_categorie(db: Session, categorie: Categorie, data: CategorieUpdate) -> Categorie:
    changements = data.model_dump(exclude_unset=True)
    if "nom_fr" in changements and _nom_pris(db, changements["nom_fr"], sauf=categorie.id_categorie):
        raise CategorieDejaExistante()
    for champ, valeur in changements.items():
        setattr(categorie, champ, valeur)
    db.commit()
    db.refresh(categorie)
    return categorie


def supprimer_categorie(db: Session, categorie: Categorie) -> None:
    if db.scalar(select(exists().where(Livre.id_categorie == categorie.id_categorie))):
        raise CategorieUtilisee()
    db.delete(categorie)
    db.commit()
