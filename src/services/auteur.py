from sqlalchemy import select
from sqlalchemy.orm import Session

from src.models import Auteur
from src.schemas.catalogue import AuteurCreate, AuteurUpdate


def lister_auteurs(db: Session) -> list[Auteur]:
    return list(db.scalars(select(Auteur).order_by(Auteur.id_auteur)).all())


def obtenir_auteur(db: Session, id_auteur: int) -> Auteur | None:
    return db.get(Auteur, id_auteur)


def creer_auteur(db: Session, data: AuteurCreate) -> Auteur:
    auteur = Auteur(nom_fr=data.nom_fr, nom_ar=data.nom_ar, prenom_fr=data.prenom_fr, prenom_ar=data.prenom_ar, nationalite=data.nationalite)
    db.add(auteur)
    db.commit()
    db.refresh(auteur)
    return auteur


def modifier_auteur(db: Session, auteur: Auteur, data: AuteurUpdate) -> Auteur:
    for champ, valeur in data.model_dump(exclude_unset=True).items():
        setattr(auteur, champ, valeur)
    db.commit()
    db.refresh(auteur)
    return auteur


def supprimer_auteur(db: Session, auteur: Auteur) -> None:
    # Links in livre_auteur are removed with the author (ON DELETE CASCADE / ORM secondary cleanup).
    db.delete(auteur)
    db.commit()
