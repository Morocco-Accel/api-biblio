from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from src.models import Emprunt, Exemplaire, Livre
from src.schemas.catalogue import ExemplaireCreate, ExemplaireUpdate


class CodeBarreDejaUtilise(Exception):
    pass


class LivreIntrouvable(Exception):
    pass


class ExemplaireUtilise(Exception):
    """The copy has been lent at least once, so it can't be deleted without losing that loan history."""
    pass


def _code_barre_pris(db: Session, code_barre: str, sauf: int | None = None) -> bool:
    stmt = select(Exemplaire.id_exemplaire).where(Exemplaire.code_barre == code_barre)
    if sauf is not None:
        stmt = stmt.where(Exemplaire.id_exemplaire != sauf)
    return db.scalar(stmt.limit(1)) is not None


def lister_exemplaires(db: Session, id_livre: int | None = None) -> list[Exemplaire]:
    stmt = select(Exemplaire).order_by(Exemplaire.id_exemplaire)
    if id_livre is not None:
        stmt = stmt.where(Exemplaire.id_livre == id_livre)
    return list(db.scalars(stmt).all())


def obtenir_exemplaire(db: Session, id_exemplaire: int) -> Exemplaire | None:
    return db.get(Exemplaire, id_exemplaire)


def creer_exemplaire(db: Session, data: ExemplaireCreate) -> Exemplaire:
    if db.get(Livre, data.id_livre) is None:
        raise LivreIntrouvable()
    if _code_barre_pris(db, data.code_barre):
        raise CodeBarreDejaUtilise()
    exemplaire = Exemplaire(
        code_barre=data.code_barre,
        id_livre=data.id_livre,
        etat=data.etat,
        statut=data.statut,
    )
    db.add(exemplaire)
    db.commit()
    db.refresh(exemplaire)
    return exemplaire


def modifier_exemplaire(db: Session, exemplaire: Exemplaire, data: ExemplaireUpdate) -> Exemplaire:
    changements = data.model_dump(exclude_unset=True)
    if "code_barre" in changements and _code_barre_pris(
        db, changements["code_barre"], sauf=exemplaire.id_exemplaire
    ):
        raise CodeBarreDejaUtilise()
    for champ, valeur in changements.items():
        setattr(exemplaire, champ, valeur)
    db.commit()
    db.refresh(exemplaire)
    return exemplaire


def supprimer_exemplaire(db: Session, exemplaire: Exemplaire) -> None:
    if db.scalar(select(exists().where(Emprunt.id_exemplaire == exemplaire.id_exemplaire))):
        raise ExemplaireUtilise()
    db.delete(exemplaire)
    db.commit()
