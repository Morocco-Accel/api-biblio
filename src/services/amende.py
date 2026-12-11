from sqlalchemy import select
from sqlalchemy.orm import Session

from src.models import Amende, Emprunt
from src.schemas.emprunt import AmendeCreate, AmendeUpdate


class EmpruntIntrouvable(Exception):
    pass


def obtenir_amende(db: Session, id_amende: int) -> Amende | None:
    return db.get(Amende, id_amende)


def lister_amendes(
    db: Session, id_utilisateur: int | None, id_emprunt: int | None, payee: bool | None
) -> list[Amende]:
    stmt = select(Amende).join(Emprunt, Amende.id_emprunt == Emprunt.id_emprunt).order_by(Amende.id_amende)
    if id_utilisateur is not None:
        stmt = stmt.where(Emprunt.id_utilisateur == id_utilisateur)
    if id_emprunt is not None:
        stmt = stmt.where(Amende.id_emprunt == id_emprunt)
    if payee is not None:
        stmt = stmt.where(Amende.payee == payee)
    return list(db.scalars(stmt).all())


def creer_amende(db: Session, data: AmendeCreate) -> Amende:
    if db.get(Emprunt, data.id_emprunt) is None:
        raise EmpruntIntrouvable()
    amende = Amende(id_emprunt=data.id_emprunt, montant=data.montant)
    db.add(amende)
    db.commit()
    db.refresh(amende)
    return amende


def modifier_amende(db: Session, amende: Amende, data: AmendeUpdate) -> Amende:
    for champ, valeur in data.model_dump(exclude_unset=True).items():
        setattr(amende, champ, valeur)
    db.commit()
    db.refresh(amende)
    return amende


def supprimer_amende(db: Session, amende: Amende) -> None:
    db.delete(amende)
    db.commit()
