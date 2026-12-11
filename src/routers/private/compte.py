from fastapi import APIRouter, HTTPException, Response, status

from dependencies import CurrentUser, DbSession
from src.schemas.utilisateur import PasswordChange, UtilisateurRead, UtilisateurUpdate
from src.services import utilisateur as service

# Uses CurrentUser (not ActiveUser) so a user with a temporary password can still
# see their status, update their profile, and change their password.
router = APIRouter(prefix="/compte", tags=["compte"])


@router.get("/moi", response_model=UtilisateurRead)
def moi(utilisateur: CurrentUser):
    return utilisateur


@router.patch("/moi", response_model=UtilisateurRead)
def modifier_moi(data: UtilisateurUpdate, utilisateur: CurrentUser, db: DbSession):
    return service.modifier_compte(db, utilisateur, data)


@router.delete("/moi", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_moi(utilisateur: CurrentUser, db: DbSession):
    """Deletes the caller's own account. Refused with 409 when it has loans, reservations, carts or orders."""
    try:
        service.supprimer_compte(db, utilisateur)
    except service.ModificationInterdite as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=e.message)
    except service.UtilisateurAvecHistorique:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ce compte a un historique (emprunts, réservations, paniers ou commandes) et ne peut pas être supprimé",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/changer-mot-de-passe", response_model=UtilisateurRead)
def changer_mot_de_passe(data: PasswordChange, utilisateur: CurrentUser, db: DbSession):
    try:
        return service.changer_mot_de_passe(db, utilisateur, data)
    except service.MotDePasseActuelIncorrect:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Mot de passe actuel incorrect")
