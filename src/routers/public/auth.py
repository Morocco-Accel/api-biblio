from fastapi import APIRouter, HTTPException, Response, status

from dependencies import DbSession
from src.core.roles import ROLE_ADHERENT, ROLE_ADMIN, ROLE_SUPER_ADMIN
from src.models import Utilisateur
from src.schemas.auth import LoginRequest, RefreshRequest, TokenResponse
from src.services import authentification as jetons
from src.services import utilisateur as service

router = APIRouter(prefix="/auth", tags=["auth"])

ROLES_LOGIN_ADHERENT = frozenset({ROLE_ADHERENT})
ROLES_LOGIN_ADMIN = frozenset({ROLE_ADMIN, ROLE_SUPER_ADMIN})


def _connexion(data: LoginRequest, db, roles_autorises: frozenset[str]) -> TokenResponse:
    try:
        utilisateur: Utilisateur = service.authentifier(db, data.email, data.password, roles_autorises)
    except service.IdentifiantsInvalides:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email ou mot de passe incorrect",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except service.CompteDesactive:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Compte désactivé")
    except service.RoleNonAutorise:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Ce compte ne peut pas se connecter par cet espace",
        )

    access, refresh = jetons.emettre_paire(db, utilisateur)
    return TokenResponse(access_token=access, refresh_token=refresh)


@router.post("/adherent/login", response_model=TokenResponse)
def login_adherent(data: LoginRequest, db: DbSession):
    """Login for adherent accounts only. Admin accounts get 403 here even with the right password."""
    return _connexion(data, db, ROLES_LOGIN_ADHERENT)


@router.post("/admin/login", response_model=TokenResponse)
def login_admin(data: LoginRequest, db: DbSession):
    """Login for admin and super_admin accounts. Adherent accounts get 403 here even with the right password."""
    return _connexion(data, db, ROLES_LOGIN_ADMIN)


@router.post("/refresh", response_model=TokenResponse)
def refresh(data: RefreshRequest, db: DbSession):
    try:
        utilisateur, access, nouveau_refresh = jetons.rafraichir(db, data.refresh_token)
    except jetons.JetonInvalide:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session invalide ou expirée, reconnectez-vous",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return TokenResponse(access_token=access, refresh_token=nouveau_refresh)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(data: RefreshRequest, db: DbSession):
    jetons.revoquer(db, data.refresh_token)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
