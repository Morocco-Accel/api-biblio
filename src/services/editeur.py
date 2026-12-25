from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from src.models import Editeur, Livre
from src.schemas.catalogue import EditeurCreate, EditeurUpdate


class EditeurUtilise(Exception):
    """Books still point to this publisher, so it can't be deleted."""
    pass


def lister_editeurs(db: Session) -> list[Editeur]:
    return list(db.scalars(select(Editeur).order_by(Editeur.id_editeur)).all())


def obtenir_editeur(db: Session, id_editeur: int) -> Editeur | None:
    return db.get(Editeur, id_editeur)


def creer_editeur(db: Session, data: EditeurCreate) -> Editeur:
    editeur = Editeur(nom_fr=data.nom_fr, nom_ar=data.nom_ar, pays=data.pays)
    db.add(editeur)
    db.commit()
    db.refresh(editeur)
    return editeur


def modifier_editeur(db: Session, editeur: Editeur, data: EditeurUpdate) -> Editeur:
    for champ, valeur in data.model_dump(exclude_unset=True).items():
        setattr(editeur, champ, valeur)
    db.commit()
    db.refresh(editeur)
    return editeur


def supprimer_editeur(db: Session, editeur: Editeur) -> None:
    if db.scalar(select(exists().where(Livre.id_editeur == editeur.id_editeur))):
        raise EditeurUtilise()
    db.delete(editeur)
    db.commit()
