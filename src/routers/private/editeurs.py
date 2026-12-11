from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Response, status

from dependencies import ActiveUser, AdminUser, DbSession
from src.schemas.catalogue import EditeurCreate, EditeurRead, EditeurUpdate
from src.services import editeur as service

# Any active account can read publishers; only admins and super_admins change them.
router = APIRouter(prefix="/editeurs", tags=["editeurs"])


@router.get("", response_model=list[EditeurRead])
def lister_editeurs(_user: ActiveUser, db: DbSession):
    return [EditeurRead.model_validate(e) for e in service.lister_editeurs(db)]


@router.get("/{id_editeur}", response_model=EditeurRead)
def obtenir_editeur(id_editeur: Annotated[int, Path(ge=1)], _user: ActiveUser, db: DbSession):
    editeur = service.obtenir_editeur(db, id_editeur)
    if editeur is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Éditeur introuvable")
    return EditeurRead.model_validate(editeur)


@router.post("", response_model=EditeurRead, status_code=status.HTTP_201_CREATED)
def creer_editeur(data: EditeurCreate, _admin: AdminUser, db: DbSession):
    return EditeurRead.model_validate(service.creer_editeur(db, data))


@router.patch("/{id_editeur}", response_model=EditeurRead)
def modifier_editeur(
    id_editeur: Annotated[int, Path(ge=1)], data: EditeurUpdate, _admin: AdminUser, db: DbSession
):
    editeur = service.obtenir_editeur(db, id_editeur)
    if editeur is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Éditeur introuvable")
    return EditeurRead.model_validate(service.modifier_editeur(db, editeur, data))


@router.delete("/{id_editeur}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_editeur(id_editeur: Annotated[int, Path(ge=1)], _admin: AdminUser, db: DbSession):
    editeur = service.obtenir_editeur(db, id_editeur)
    if editeur is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Éditeur introuvable")
    try:
        service.supprimer_editeur(db, editeur)
    except service.EditeurUtilise:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cet éditeur est utilisé par des livres et ne peut pas être supprimé",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
