from datetime import date

from pydantic import BaseModel, EmailStr, Field, field_validator

from src.schemas.common import PatchModel, ReadSchema, Role


def _within_bcrypt_limit(value: str) -> str:
    # bcrypt silently truncates past 72 bytes; reject instead of truncating.
    if len(value.encode("utf-8")) > 72:
        raise ValueError("password must be at most 72 bytes")
    return value


class UtilisateurCreate(BaseModel):
    """Self-registration (inscription). Always creates an adherent."""

    nom_fr: str = Field(min_length=1, max_length=100)
    nom_ar: str | None = Field(default=None, max_length=100)
    prenom_fr: str = Field(min_length=1, max_length=100)
    prenom_ar: str | None = Field(default=None, max_length=100)
    email: EmailStr = Field(max_length=255)
    mot_de_passe: str = Field(min_length=8, max_length=72)
    telephone: str | None = Field(default=None, max_length=20)
    pic_profile: str | None = Field(default=None, max_length=500)

    _check_password = field_validator("mot_de_passe")(_within_bcrypt_limit)


class CompteTemporaireCreate(BaseModel):
    """Account created by staff. The role is set by the endpoint, never by the request body,
    and the service generates a temporary password the user must change at first login."""

    nom_fr: str = Field(min_length=1, max_length=100)
    nom_ar: str | None = Field(default=None, max_length=100)
    prenom_fr: str = Field(min_length=1, max_length=100)
    prenom_ar: str | None = Field(default=None, max_length=100)
    email: EmailStr = Field(max_length=255)
    telephone: str | None = Field(default=None, max_length=20)
    pic_profile: str | None = Field(default=None, max_length=500)


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=72)
    new_password: str = Field(min_length=8, max_length=72)

    _check_new_password = field_validator("new_password")(_within_bcrypt_limit)


class UtilisateurUpdate(PatchModel):
    """Partial update of one's own profile. Email and password have their own endpoints."""

    CHAMPS_OBLIGATOIRES = frozenset({"nom_fr", "prenom_fr"})

    nom_fr: str | None = Field(default=None, min_length=1, max_length=100)
    nom_ar: str | None = Field(default=None, max_length=100)
    prenom_fr: str | None = Field(default=None, min_length=1, max_length=100)
    prenom_ar: str | None = Field(default=None, max_length=100)
    telephone: str | None = Field(default=None, max_length=20)
    pic_profile: str | None = Field(default=None, max_length=500)


class UtilisateurAdminUpdate(UtilisateurUpdate):
    """Partial update by staff. Changing `role` is reserved to super_admin; `actif` to staff who can see the account."""

    CHAMPS_OBLIGATOIRES = UtilisateurUpdate.CHAMPS_OBLIGATOIRES | {"role", "actif"}

    role: Role | None = None
    actif: bool | None = None


class UtilisateurRead(ReadSchema):
    """Public view of a user. Never exposes mot_de_passe_hash."""

    id_utilisateur: int
    nom_fr: str
    nom_ar: str | None = None
    prenom_fr: str
    prenom_ar: str | None = None
    email: str
    role: Role
    pic_profile: str | None
    telephone: str | None
    date_inscription: date
    actif: bool
    doit_changer_mot_de_passe: bool


class UtilisateurPage(BaseModel):
    """One page of accounts."""

    items: list[UtilisateurRead]
    total: int
    page: int
    taille: int
    pages: int


class TemporaryAccountRead(BaseModel):
    """Returned once when an admin creates an account. The temporary password is shown only here."""

    utilisateur: UtilisateurRead
    mot_de_passe_temporaire: str
