from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, Response, status

from dependencies import ActiveUser, AdminUser, DbSession
from src.core.roles import est_staff, peut_agir_sur
from src.schemas.emprunt import EmpruntCreate, EmpruntRead, EmpruntReturn, EmpruntUpdate
from src.services import emprunt as service

# Staff manage loans. Adherents can read their own loans.
router = APIRouter(prefix="/emprunts", tags=["emprunts"])

Id = Annotated[int, Path(ge=1)]


def _charger_visible(db, utilisateur, id_emprunt: int):
    emprunt = service.obtenir_emprunt(db, id_emprunt)
    if emprunt is None or not peut_agir_sur(utilisateur.role, utilisateur.id_utilisateur, emprunt.id_utilisateur):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Emprunt introuvable")
    return emprunt


@router.get("", response_model=list[EmpruntRead])
def lister_emprunts(
    utilisateur: ActiveUser,
    db: DbSession,
    id_utilisateur: Annotated[int | None, Query(ge=1)] = None,
):
    """Staff see every loan and can filter by account. Other accounts see only their own loans."""
    filtre = id_utilisateur if est_staff(utilisateur.role) else utilisateur.id_utilisateur
    return [EmpruntRead.model_validate(e) for e in service.lister_emprunts(db, filtre)]


@router.get("/{id_emprunt}", response_model=EmpruntRead)
def obtenir_emprunt(id_emprunt: Id, utilisateur: ActiveUser, db: DbSession):
    return EmpruntRead.model_validate(_charger_visible(db, utilisateur, id_emprunt))


@router.post("", response_model=EmpruntRead, status_code=status.HTTP_201_CREATED)
def creer_emprunt(data: EmpruntCreate, _admin: AdminUser, db: DbSession):
    try:
        emprunt = service.creer_emprunt(db, data)
    except service.UtilisateurIntrouvable:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Utilisateur introuvable ou désactivé")
    except service.ExemplaireIntrouvable:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Exemplaire introuvable")
    except service.ExemplaireIndisponible:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Cet exemplaire n'est pas disponible")
    return EmpruntRead.model_validate(emprunt)


@router.patch("/{id_emprunt}", response_model=EmpruntRead)
def modifier_emprunt(id_emprunt: Id, data: EmpruntUpdate, _admin: AdminUser, db: DbSession):
    emprunt = service.obtenir_emprunt(db, id_emprunt)
    if emprunt is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Emprunt introuvable")
    try:
        emprunt = service.modifier_emprunt(db, emprunt, data)
    except service.EmpruntTermine:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Cet emprunt est déjà clôturé")
    except service.DateInvalide as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=e.message)
    return EmpruntRead.model_validate(emprunt)


@router.post("/{id_emprunt}/retour", response_model=EmpruntRead)
def retourner_emprunt(id_emprunt: Id, data: EmpruntReturn, _admin: AdminUser, db: DbSession):
    """Closes the loan and frees the copy. Late returns don't create a fine automatically: add one with POST /amendes."""
    emprunt = service.obtenir_emprunt(db, id_emprunt)
    if emprunt is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Emprunt introuvable")
    try:
        emprunt = service.retourner_emprunt(db, emprunt, data)
    except service.EmpruntTermine:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Cet emprunt est déjà clôturé")
    except service.DateInvalide as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=e.message)
    return EmpruntRead.model_validate(emprunt)


@router.delete("/{id_emprunt}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_emprunt(id_emprunt: Id, _admin: AdminUser, db: DbSession):
    emprunt = service.obtenir_emprunt(db, id_emprunt)
    if emprunt is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Emprunt introuvable")
    try:
        service.supprimer_emprunt(db, emprunt)
    except service.EmpruntAvecAmendes:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Cet emprunt a des amendes et ne peut pas être supprimé")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
