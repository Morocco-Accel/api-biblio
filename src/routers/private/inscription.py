from fastapi import APIRouter, HTTPException, status

from dependencies import DbSession, SuperAdminUser
from src.core.roles import ROLE_ADMIN
from src.schemas.utilisateur import CompteTemporaireCreate, TemporaryAccountRead, UtilisateurRead
from src.services import utilisateur as service

# Same /auth prefix as the public auth router, but these routes need a super_admin token.
router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/inscription/admin",
    response_model=TemporaryAccountRead,
    status_code=status.HTTP_201_CREATED,
)
def inscription_admin(data: CompteTemporaireCreate, _super_admin: SuperAdminUser, db: DbSession):
    """Create an admin account. Only a super_admin may call this. The new admin gets a temporary
    password and must change it at first login."""
    try:
        utilisateur, temporaire = service.creer_compte_temporaire(db, data, ROLE_ADMIN)
    except service.EmailDejaUtilise:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Un compte existe déjà avec cet email")

    return TemporaryAccountRead(
        utilisateur=UtilisateurRead.model_validate(utilisateur),
        mot_de_passe_temporaire=temporaire,
    )
