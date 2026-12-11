from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Response, status

from dependencies import AdminUser, DbSession
from src.schemas.catalogue import LivreCreate, LivreRead, LivreUpdate
from src.services import livre as service

# Reads are public (see public/catalogue.py). Writes need an admin, so they live in private/.
# GET /catalogue/livres and POST /catalogue/livres share a path but not a method.
router = APIRouter(prefix="/catalogue/livres", tags=["catalogue"])


@router.post("", response_model=LivreRead, status_code=status.HTTP_201_CREATED)
def creer_livre(data: LivreCreate, _admin: AdminUser, db: DbSession):
    try:
        livre = service.creer_livre(db, data)
    except service.IsbnDejaUtilise:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Un livre existe déjà avec cet ISBN")
    except service.ReferenceIntrouvable as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=e.message)
    return LivreRead.model_validate(livre)


@router.patch("/{id_livre}", response_model=LivreRead)
def modifier_livre(
    id_livre: Annotated[int, Path(ge=1)], data: LivreUpdate, _admin: AdminUser, db: DbSession
):
    livre = service.obtenir_livre(db, id_livre)
    if livre is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Livre introuvable")
    try:
        livre = service.modifier_livre(db, livre, data)
    except service.ReferenceIntrouvable as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=e.message)
    return LivreRead.model_validate(livre)


@router.delete("/{id_livre}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_livre(id_livre: Annotated[int, Path(ge=1)], _admin: AdminUser, db: DbSession):
    livre = service.obtenir_livre(db, id_livre)
    if livre is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Livre introuvable")
    try:
        service.supprimer_livre(db, livre)
    except service.LivreUtilise:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ce livre a un historique (emprunts, réservations, paniers ou commandes) et ne peut pas être supprimé",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
