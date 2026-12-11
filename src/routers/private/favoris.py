from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Response, status

from dependencies import ActiveUser, DbSession
from src.schemas.favori import FavoriCreate, FavoriRead
from src.services import favori as service

# Each account manages only its own favourites. The user is taken from the token, never from the URL.
router = APIRouter(prefix="/favoris", tags=["favoris"])


@router.get("", response_model=list[FavoriRead])
def lister_favoris(utilisateur: ActiveUser, db: DbSession):
    return [FavoriRead.model_validate(f) for f in service.lister_favoris(db, utilisateur)]


@router.post("", response_model=FavoriRead, status_code=status.HTTP_201_CREATED)
def ajouter_favori(data: FavoriCreate, utilisateur: ActiveUser, db: DbSession):
    try:
        favori = service.ajouter_favori(db, utilisateur, data.id_livre)
    except service.LivreIntrouvable:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Livre introuvable")
    except service.DejaFavori:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ce livre est déjà dans vos favoris")
    return FavoriRead.model_validate(favori)


@router.delete("/{id_livre}", status_code=status.HTTP_204_NO_CONTENT)
def retirer_favori(id_livre: Annotated[int, Path(ge=1)], utilisateur: ActiveUser, db: DbSession):
    try:
        service.retirer_favori(db, utilisateur, id_livre)
    except service.FavoriIntrouvable:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ce livre n'est pas dans vos favoris")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
