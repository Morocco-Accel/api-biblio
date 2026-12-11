from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, Response, status

from dependencies import ActiveUser, AdminUser, DbSession
from src.schemas.catalogue import ExemplaireCreate, ExemplaireRead, ExemplaireUpdate
from src.services import exemplaire as service

# Any active account can see copies and their status; only admins change them.
router = APIRouter(prefix="/exemplaires", tags=["exemplaires"])


def _introuvable() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Exemplaire introuvable")


@router.get("", response_model=list[ExemplaireRead])
def lister_exemplaires(
    _user: ActiveUser,
    db: DbSession,
    id_livre: Annotated[int | None, Query(ge=1)] = None,
):
    """All copies, or only those of one book when `id_livre` is given."""
    return [ExemplaireRead.model_validate(e) for e in service.lister_exemplaires(db, id_livre)]


@router.get("/{id_exemplaire}", response_model=ExemplaireRead)
def obtenir_exemplaire(id_exemplaire: Annotated[int, Path(ge=1)], _user: ActiveUser, db: DbSession):
    exemplaire = service.obtenir_exemplaire(db, id_exemplaire)
    if exemplaire is None:
        raise _introuvable()
    return ExemplaireRead.model_validate(exemplaire)


@router.post("", response_model=ExemplaireRead, status_code=status.HTTP_201_CREATED)
def creer_exemplaire(data: ExemplaireCreate, _admin: AdminUser, db: DbSession):
    try:
        exemplaire = service.creer_exemplaire(db, data)
    except service.LivreIntrouvable:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Livre introuvable")
    except service.CodeBarreDejaUtilise:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ce code-barres existe déjà")
    return ExemplaireRead.model_validate(exemplaire)


@router.patch("/{id_exemplaire}", response_model=ExemplaireRead)
def modifier_exemplaire(
    id_exemplaire: Annotated[int, Path(ge=1)], data: ExemplaireUpdate, _admin: AdminUser, db: DbSession
):
    exemplaire = service.obtenir_exemplaire(db, id_exemplaire)
    if exemplaire is None:
        raise _introuvable()
    try:
        exemplaire = service.modifier_exemplaire(db, exemplaire, data)
    except service.CodeBarreDejaUtilise:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ce code-barres existe déjà")
    return ExemplaireRead.model_validate(exemplaire)


@router.delete("/{id_exemplaire}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_exemplaire(id_exemplaire: Annotated[int, Path(ge=1)], _admin: AdminUser, db: DbSession):
    exemplaire = service.obtenir_exemplaire(db, id_exemplaire)
    if exemplaire is None:
        raise _introuvable()
    try:
        service.supprimer_exemplaire(db, exemplaire)
    except service.ExemplaireUtilise:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cet exemplaire a déjà été emprunté et ne peut pas être supprimé",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
