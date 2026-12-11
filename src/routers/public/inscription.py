from fastapi import APIRouter, HTTPException, status

from dependencies import DbSession
from src.schemas.utilisateur import UtilisateurCreate, UtilisateurRead
from src.services import utilisateur as service

router = APIRouter(prefix="/auth", tags=["inscription"])


@router.post("/inscription/adherent", response_model=UtilisateurRead, status_code=status.HTTP_201_CREATED)
def inscription_adherent(data: UtilisateurCreate, db: DbSession):
    """Public self-registration. Admin accounts are created by a super_admin, not here."""
    try:
        return service.inscrire_adherent(db, data)
    except service.EmailDejaUtilise:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Un compte existe déjà avec cet email")
