from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from src.core.roles import ROLE_SUPER_ADMIN, ROLES_ADMINISTRATION
from src.core.security import TYPE_ACCESS, decode_token
from src.db import get_db
from src.models import Utilisateur

# Plain bearer-token box in /docs. Works with the access token from either login endpoint.
bearer_scheme = HTTPBearer(auto_error=False)

DbSession = Annotated[Session, Depends(get_db)]


def get_current_user(
    db: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> Utilisateur:
    """Any valid access token for an active account. Doesn't check the forced password change."""
    erreur = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Jeton invalide ou expiré",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise erreur
    try:
        user_id = decode_token(credentials.credentials, TYPE_ACCESS)
    except jwt.InvalidTokenError:
        raise erreur

    utilisateur = db.get(Utilisateur, user_id)
    if utilisateur is None or not utilisateur.actif:
        raise erreur
    return utilisateur


CurrentUser = Annotated[Utilisateur, Depends(get_current_user)]


def get_current_active_user(utilisateur: CurrentUser) -> Utilisateur:
    """Blocks every route until a temporary password has been replaced (first login)."""
    if utilisateur.doit_changer_mot_de_passe:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Vous devez changer votre mot de passe avant de continuer",
        )
    return utilisateur


ActiveUser = Annotated[Utilisateur, Depends(get_current_active_user)]


def require_admin(utilisateur: ActiveUser) -> Utilisateur:
    """Admin or super_admin: may manage adherents."""
    if utilisateur.role not in ROLES_ADMINISTRATION:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Accès réservé aux administrateurs")
    return utilisateur


AdminUser = Annotated[Utilisateur, Depends(require_admin)]


def require_super_admin(utilisateur: ActiveUser) -> Utilisateur:
    """Only super_admin may create admin accounts."""
    if utilisateur.role != ROLE_SUPER_ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Accès réservé au super administrateur")
    return utilisateur


SuperAdminUser = Annotated[Utilisateur, Depends(require_super_admin)]
