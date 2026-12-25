from collections import Counter
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.models import Emprunt, Exemplaire, Livre
from src.models.enums import StatutExemplaire

NOMBRE_MOIS = 12
NOMBRE_LIVRES_TOP = 5


def _premier_du_mois(d: date) -> date:
    return d.replace(day=1)


def _decaler_mois(premier: date, n: int) -> date:
    """First day of the month `n` months away from `premier` (which is a first day). `n` may be negative."""
    annee, mois_index = divmod(premier.month - 1 + n, 12)
    return date(premier.year + annee, mois_index + 1, 1)


def emprunts_par_mois(db: Session, aujourdhui: date) -> list[tuple[str, int]]:
    """Loans started in each of the last 12 months, including the current one, oldest first.
    Months without loans are returned with 0. Each entry is ("YYYY-MM", count)."""
    mois_courant = _premier_du_mois(aujourdhui)
    debut = _decaler_mois(mois_courant, -(NOMBRE_MOIS - 1))
    fin = _decaler_mois(mois_courant, 1)  # exclusive

    dates = db.scalars(
        select(Emprunt.date_emprunt).where(Emprunt.date_emprunt >= debut, Emprunt.date_emprunt < fin)
    ).all()
    compte = Counter((d.year, d.month) for d in dates)

    resultat = []
    for i in range(NOMBRE_MOIS):
        premier = _decaler_mois(debut, i)
        resultat.append((f"{premier.year:04d}-{premier.month:02d}", compte.get((premier.year, premier.month), 0)))
    return resultat


def etat_du_fonds(db: Session) -> list[tuple[str, int]]:
    """Number of copies in each status, in the enum's order. Statuses with no copies are returned with 0."""
    lignes = db.execute(
        select(Exemplaire.statut, func.count(Exemplaire.id_exemplaire)).group_by(Exemplaire.statut)
    ).all()
    compte = {getattr(statut, "value", statut): nombre for statut, nombre in lignes}
    return [(statut.value, compte.get(statut.value, 0)) for statut in StatutExemplaire]


def livres_les_plus_empruntes(db: Session) -> list[tuple[int, str, int]]:
    """Top books by number of loans, all time. Each entry is (id_livre, titre, nombre_emprunts).
    Ties are broken by id_livre so the order is stable."""
    nombre = func.count(Emprunt.id_emprunt)
    lignes = db.execute(
        select(Livre.id_livre, Livre.titre_fr, nombre)
        .join(Exemplaire, Exemplaire.id_livre == Livre.id_livre)
        .join(Emprunt, Emprunt.id_exemplaire == Exemplaire.id_exemplaire)
        .group_by(Livre.id_livre, Livre.titre_fr)
        .order_by(nombre.desc(), Livre.id_livre)
        .limit(NOMBRE_LIVRES_TOP)
    ).all()
    return [(id_livre, titre, n) for id_livre, titre, n in lignes]


def emprunts_en_cours(db: Session, aujourdhui: date) -> tuple[int, int]:
    """(open loans, open loans past their planned return date). A loan is open while
    date_retour_effective is NULL. Late means the planned date is before today."""
    en_cours = Emprunt.date_retour_effective.is_(None)
    total = db.scalar(select(func.count(Emprunt.id_emprunt)).where(en_cours)) or 0
    retard = db.scalar(
        select(func.count(Emprunt.id_emprunt)).where(en_cours, Emprunt.date_retour_prevue < aujourdhui)
    ) or 0
    return total, retard
