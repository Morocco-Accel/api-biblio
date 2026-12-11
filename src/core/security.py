import hashlib
import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from src.core.config import settings

JWT_ALGORITHM = "HS256"
TYPE_ACCESS = "access"
TYPE_REFRESH = "refresh"


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def _encoder_jeton(user_id: int, type_jeton: str, duree: timedelta) -> str:
    maintenant = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "type": type_jeton,
        "iat": maintenant,
        "exp": maintenant + duree,
        # Random id so two refresh tokens issued in the same second still differ.
        "jti": uuid.uuid4().hex,
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=JWT_ALGORITHM)


def create_access_token(user_id: int) -> str:
    return _encoder_jeton(user_id, TYPE_ACCESS, timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))


def create_refresh_token(user_id: int) -> str:
    return _encoder_jeton(user_id, TYPE_REFRESH, timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS))


def decode_token(token: str, type_attendu: str) -> int:
    """Return the user id from a valid token of the expected type.

    Raises jwt.InvalidTokenError for a bad signature, an expired token, or the wrong type
    (so a refresh token can't be used as an access token, and vice versa).
    """
    payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[JWT_ALGORITHM])
    if payload.get("type") != type_attendu:
        raise jwt.InvalidTokenError("wrong token type")
    return int(payload["sub"])


def hash_token(token: str) -> str:
    """Refresh tokens are stored as SHA-256 hashes, so a leaked DB doesn't leak usable tokens."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
