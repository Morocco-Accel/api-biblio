from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Response, status

from dependencies import ActiveUser, AdminUser, DbSession
from src.schemas.catalogue import CategorieCreate, CategorieRead, CategorieUpdate
from src.services import categorie as service

# Any active account can read categories; only admins and super_admins change them.
router = APIRouter(prefix="/categories", tags=["categories"])


@router.get("", response_model=list[CategorieRead])
def lister_categories(_user: ActiveUser, db: DbSession):
    return [CategorieRead.model_validate(c) for c in service.lister_categories(db)]


@router.get("/{id_categorie}", response_model=CategorieRead)
def obtenir_categorie(id_categorie: Annotated[int, Path(ge=1)], _user: ActiveUser, db: DbSession):
    categorie = service.obtenir_categorie(db, id_categorie)
    if categorie is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Catégorie introuvable")
    return CategorieRead.model_validate(categorie)


@router.post("", response_model=CategorieRead, status_code=status.HTTP_201_CREATED)
def creer_categorie(data: CategorieCreate, _admin: AdminUser, db: DbSession):
    try:
        categorie = service.creer_categorie(db, data)
    except service.CategorieDejaExistante:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Cette catégorie existe déjà")
    return CategorieRead.model_validate(categorie)


@router.patch("/{id_categorie}", response_model=CategorieRead)
def modifier_categorie(
    id_categorie: Annotated[int, Path(ge=1)], data: CategorieUpdate, _admin: AdminUser, db: DbSession
):
    categorie = service.obtenir_categorie(db, id_categorie)
    if categorie is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Catégorie introuvable")
    try:
        categorie = service.modifier_categorie(db, categorie, data)
    except service.CategorieDejaExistante:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Cette catégorie existe déjà")
    return CategorieRead.model_validate(categorie)


@router.delete("/{id_categorie}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_categorie(id_categorie: Annotated[int, Path(ge=1)], _admin: AdminUser, db: DbSession):
    categorie = service.obtenir_categorie(db, id_categorie)
    if categorie is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Catégorie introuvable")
    try:
        service.supprimer_categorie(db, categorie)
    except service.CategorieUtilisee:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cette catégorie est utilisée par des livres et ne peut pas être supprimée",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
