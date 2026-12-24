import math
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, status
from sqlalchemy.orm import Session

from dependencies import DbSession
from src.schemas.catalogue import LivrePage, LivreRead
from src.services import catalogue as service

router = APIRouter(prefix="/catalogue", tags=["catalogue"])

TAILLE_PAR_DEFAUT = 12
TAILLE_MAX = 100


def _avec_disponibilite(db: Session, livres) -> list[LivreRead]:
    """Public book read model, with the number of copies available to borrow."""
    dispo = service.compter_disponibles(db, [livre.id_livre for livre in livres])
    return [
        LivreRead.model_validate(livre).model_copy(
            update={"nb_exemplaires_disponibles": dispo[livre.id_livre]}
        )
        for livre in livres
    ]


@router.get("/livres/{id_livre}", response_model=LivreRead)
def obtenir_livre(db: DbSession, id_livre: Annotated[int, Path(ge=1)]):
    """Public book detail: same fields as the list, including publisher, category, authors
    and the number of copies available."""
    livre = service.obtenir_livre(db, id_livre)
    if livre is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Livre introuvable")
    return _avec_disponibilite(db, [livre])[0]


@router.get("/livres", response_model=LivrePage)
def lister_livres(
    db: DbSession,
    prix_min: Annotated[Decimal | None, Query(ge=0, max_digits=10, decimal_places=2)] = None,
    prix_max: Annotated[Decimal | None, Query(ge=0, max_digits=10, decimal_places=2)] = None,
    categorie: Annotated[str | None, Query(max_length=100)] = None,
    auteur: Annotated[str | None, Query(max_length=200)] = None,
    titre: Annotated[str | None, Query(max_length=255)] = None,
    isbn: Annotated[str | None, Query(max_length=17)] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    taille: Annotated[int, Query(ge=1, le=TAILLE_MAX)] = TAILLE_PAR_DEFAUT,
):
    """Public book search. Filters combine with AND. `categorie` and `auteur` match part of a name
    (case-insensitive); `isbn` matches exactly, with or without hyphens."""
    if prix_min is not None and prix_max is not None and prix_min > prix_max:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="prix_min doit être inférieur ou égal à prix_max",
        )

    filtres = service.FiltresLivres(
        prix_min=prix_min,
        prix_max=prix_max,
        categorie=categorie,
        auteur=auteur,
        titre=titre,
        isbn=isbn,
    )
    livres, total = service.rechercher_livres(db, filtres, page=page, taille=taille)
    return LivrePage(
        items=_avec_disponibilite(db, livres),
        total=total,
        page=page,
        taille=taille,
        pages=math.ceil(total / taille) if total else 0,
    )
