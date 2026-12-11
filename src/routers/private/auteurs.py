from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Response, status

from dependencies import ActiveUser, AdminUser, DbSession
from src.schemas.catalogue import AuteurCreate, AuteurRead, AuteurUpdate
from src.services import auteur as service

# Any active account can read authors; only admins and super_admins change them.
router = APIRouter(prefix="/auteurs", tags=["auteurs"])


@router.get("", response_model=list[AuteurRead])
def lister_auteurs(_user: ActiveUser, db: DbSession):
    return [AuteurRead.model_validate(a) for a in service.lister_auteurs(db)]


@router.get("/{id_auteur}", response_model=AuteurRead)
def obtenir_auteur(id_auteur: Annotated[int, Path(ge=1)], _user: ActiveUser, db: DbSession):
    auteur = service.obtenir_auteur(db, id_auteur)
    if auteur is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Auteur introuvable")
    return AuteurRead.model_validate(auteur)


@router.post("", response_model=AuteurRead, status_code=status.HTTP_201_CREATED)
def creer_auteur(data: AuteurCreate, _admin: AdminUser, db: DbSession):
    return AuteurRead.model_validate(service.creer_auteur(db, data))


@router.patch("/{id_auteur}", response_model=AuteurRead)
def modifier_auteur(id_auteur: Annotated[int, Path(ge=1)], data: AuteurUpdate, _admin: AdminUser, db: DbSession):
    auteur = service.obtenir_auteur(db, id_auteur)
    if auteur is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Auteur introuvable")
    return AuteurRead.model_validate(service.modifier_auteur(db, auteur, data))


@router.delete("/{id_auteur}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_auteur(id_auteur: Annotated[int, Path(ge=1)], _admin: AdminUser, db: DbSession):
    auteur = service.obtenir_auteur(db, id_auteur)
    if auteur is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Auteur introuvable")
    service.supprimer_auteur(db, auteur)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
