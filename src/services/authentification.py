from datetime import datetime, timedelta, timezone

import jwt
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from src.core.config import settings
from src.core.security import create_access_token, create_refresh_token, decode_token, hash_token
from src.models import JetonRafraichissement, Utilisateur


class JetonInvalide(Exception):
    pass


def _maintenant_utc() -> datetime:
    # The DB columns are naive datetimes holding UTC.
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _trouver_jeton(db: Session, refresh_token: str) -> JetonRafraichissement | None:
    return db.scalar(
        select(JetonRafraichissement).where(JetonRafraichissement.token_hash == hash_token(refresh_token))
    )


def emettre_paire(db: Session, utilisateur: Utilisateur) -> tuple[str, str]:
    """Issue a new access + refresh token pair and store the refresh token's hash."""
    refresh = create_refresh_token(utilisateur.id_utilisateur)
    db.add(
        JetonRafraichissement(
            id_utilisateur=utilisateur.id_utilisateur,
            token_hash=hash_token(refresh),
            date_expiration=_maintenant_utc() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        )
    )
    db.commit()
    return create_access_token(utilisateur.id_utilisateur), refresh


def rafraichir(db: Session, refresh_token: str) -> tuple[Utilisateur, str, str]:
    """Exchange a valid refresh token for a new pair. The old refresh token is revoked (rotation)."""
    try:
        user_id = decode_token(refresh_token, "refresh")
    except jwt.InvalidTokenError:
        raise JetonInvalide()

    stored = _trouver_jeton(db, refresh_token)
    if stored is None or stored.id_utilisateur != user_id:
        raise JetonInvalide()

    if stored.revoque:
        # A rotated or logged-out token was presented again. Treat it as theft:
        # revoke every session of this user so the attacker's copy is dead too.
        db.execute(
            update(JetonRafraichissement)
            .where(JetonRafraichissement.id_utilisateur == user_id)
            .values(revoque=True)
        )
        db.commit()
        raise JetonInvalide()

    if stored.date_expiration < _maintenant_utc():
        raise JetonInvalide()

    utilisateur = db.get(Utilisateur, user_id)
    if utilisateur is None or not utilisateur.actif:
        raise JetonInvalide()

    stored.revoque = True
    db.commit()
    access, nouveau_refresh = emettre_paire(db, utilisateur)
    return utilisateur, access, nouveau_refresh


def revoquer(db: Session, refresh_token: str) -> None:
    """Logout. Unknown or already-revoked tokens are ignored."""
    stored = _trouver_jeton(db, refresh_token)
    if stored is not None and not stored.revoque:
        stored.revoque = True
        db.commit()
