import secrets
from dataclasses import dataclass

from sqlalchemy import exists, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from src.core.roles import ROLE_SUPER_ADMIN
from src.core.security import hash_password, verify_password
from src.models import Commande, Emprunt, Panier, Reservation, Utilisateur
from src.models.enums import Role as RoleModele
from src.schemas.common import Role
from src.schemas.utilisateur import (
    CompteTemporaireCreate,
    PasswordChange,
    UtilisateurAdminUpdate,
    UtilisateurCreate,
    UtilisateurUpdate,
)


@dataclass(frozen=True)
class FiltresUtilisateurs:
    """Every field is optional; an unset field doesn't restrict the search."""

    nom: str | None = None
    prenom: str | None = None
    email: str | None = None
    telephone: str | None = None
    actif: bool | None = None
    role: str | None = None


class EmailDejaUtilise(Exception):
    pass


class IdentifiantsInvalides(Exception):
    pass


class CompteDesactive(Exception):
    pass


class MotDePasseActuelIncorrect(Exception):
    pass


class RoleNonAutorise(Exception):
    """Valid credentials, but the account's role doesn't match the login endpoint used."""
    pass


class ModificationInterdite(Exception):
    """A change the caller isn't allowed to make. The message is safe to send to the client."""

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


def _normaliser_email(email: str) -> str:
    return email.strip().lower()


def trouver_par_email(db: Session, email: str) -> Utilisateur | None:
    return db.scalar(select(Utilisateur).where(Utilisateur.email == _normaliser_email(email)))


def _creer(
    db: Session,
    *,
    nom_fr: str,
    prenom_fr: str,
    email: str,
    mot_de_passe: str,
    role: Role,
    telephone: str | None,
    pic_profile: str | None,
    doit_changer_mot_de_passe: bool,
) -> Utilisateur:
    email = _normaliser_email(email)
    if trouver_par_email(db, email) is not None:
        raise EmailDejaUtilise(email)

    utilisateur = Utilisateur(
        nom_fr=nom_fr,
        prenom_fr=prenom_fr,
        email=email,
        mot_de_passe_hash=hash_password(mot_de_passe),
        role=role,
        telephone=telephone,
        pic_profile=pic_profile,
        doit_changer_mot_de_passe=doit_changer_mot_de_passe,
    )
    db.add(utilisateur)
    db.commit()
    db.refresh(utilisateur)
    return utilisateur


def inscrire_adherent(db: Session, data: UtilisateurCreate) -> Utilisateur:
    """Self-registration. The user chooses their own password, so no forced change."""
    return _creer(
        db,
        nom_fr=data.nom_fr,
        prenom_fr=data.prenom_fr,
        email=data.email,
        mot_de_passe=data.mot_de_passe,
        role="adherent",
        telephone=data.telephone,
        pic_profile=data.pic_profile,
        doit_changer_mot_de_passe=False,
    )


def _appliquer_filtres_utilisateurs(stmt, filtres: FiltresUtilisateurs, roles: frozenset[str]):
    # The role filter is intersected with the roles the caller may see, so it can't widen access.
    if filtres.role is not None:
        roles = roles & {filtres.role}
    stmt = stmt.where(Utilisateur.role.in_([RoleModele(r) for r in roles]))
    if filtres.nom:
        stmt = stmt.where(Utilisateur.nom_fr.icontains(filtres.nom, autoescape=True))
    if filtres.prenom:
        stmt = stmt.where(Utilisateur.prenom_fr.icontains(filtres.prenom, autoescape=True))
    if filtres.email:
        stmt = stmt.where(Utilisateur.email.icontains(filtres.email, autoescape=True))
    if filtres.telephone:
        stmt = stmt.where(Utilisateur.telephone.icontains(filtres.telephone, autoescape=True))
    if filtres.actif is not None:
        stmt = stmt.where(Utilisateur.actif == filtres.actif)
    return stmt


def rechercher_utilisateurs(
    db: Session,
    roles: frozenset[str],
    filtres: FiltresUtilisateurs,
    page: int,
    taille: int,
) -> tuple[list[Utilisateur], int]:
    """One page of accounts whose role is in `roles`, ordered by id, and the total count.
    The caller decides which roles are visible."""
    if not roles or (filtres.role is not None and filtres.role not in roles):
        return [], 0

    total = db.scalar(_appliquer_filtres_utilisateurs(select(func.count()).select_from(Utilisateur), filtres, roles))
    stmt = _appliquer_filtres_utilisateurs(select(Utilisateur), filtres, roles)
    stmt = stmt.order_by(Utilisateur.id_utilisateur).offset((page - 1) * taille).limit(taille)
    return list(db.scalars(stmt).all()), total


def obtenir_utilisateur(db: Session, id_utilisateur: int, roles: frozenset[str]) -> Utilisateur | None:
    """One account, only if its role is in `roles`. Otherwise None, the same as an unknown id."""
    if not roles:
        return None
    stmt = select(Utilisateur).where(
        Utilisateur.id_utilisateur == id_utilisateur,
        Utilisateur.role.in_([RoleModele(r) for r in roles]),
    )
    return db.scalar(stmt)


class UtilisateurAvecHistorique(Exception):
    """The account has loans, reservations, carts or orders, so it can't be deleted without losing them."""
    pass


def supprimer_utilisateur(db: Session, id_utilisateur: int, roles: frozenset[str]) -> bool:
    """Deletes one account if its role is in `roles`. Returns False when it doesn't exist or isn't visible.
    Refresh tokens are removed with the account by the database (ON DELETE CASCADE)."""
    utilisateur = obtenir_utilisateur(db, id_utilisateur, roles)
    if utilisateur is None:
        return False

    a_historique = any(
        db.scalar(select(exists().where(modele.id_utilisateur == id_utilisateur)))
        for modele in (Emprunt, Reservation, Panier, Commande)
    )
    if a_historique:
        raise UtilisateurAvecHistorique()

    db.delete(utilisateur)
    db.commit()
    return True


def generer_mot_de_passe_temporaire() -> str:
    # 12 random bytes -> 16 URL-safe characters, well under the 72-byte limit.
    return secrets.token_urlsafe(12)


def creer_compte_temporaire(db: Session, data: CompteTemporaireCreate, role: Role) -> tuple[Utilisateur, str]:
    """Create an account with a temporary password the user must change at first login.

    The caller decides the role; authorization (who may create which role) is the router's job.
    Returns the user and the plain temporary password. The caller must show it once.
    """
    temporaire = generer_mot_de_passe_temporaire()
    utilisateur = _creer(
        db,
        nom_fr=data.nom_fr,
        prenom_fr=data.prenom_fr,
        email=data.email,
        mot_de_passe=temporaire,
        role=role,
        telephone=data.telephone,
        pic_profile=data.pic_profile,
        doit_changer_mot_de_passe=True,
    )
    return utilisateur, temporaire


def creer_super_admin_initial(
    db: Session, *, email: str, nom: str, prenom: str
) -> tuple[Utilisateur, str] | None:
    """Create the first super_admin with a generated temporary password, if no super_admin exists yet.

    Returns the account and the plain password, which the caller shows once. Returns None when a
    super_admin already exists or another worker created it first. The account must change its
    password at first login. If the email already belongs to a non-super_admin account,
    EmailDejaUtilise is raised so the conflict is visible.
    """
    deja_present = db.scalar(select(exists().where(Utilisateur.role == RoleModele.super_admin)))
    if deja_present:
        return None
    temporaire = generer_mot_de_passe_temporaire()
    try:
        utilisateur = _creer(
            db,
            nom_fr=nom,
            prenom_fr=prenom,
            email=email,
            mot_de_passe=temporaire,
            role=ROLE_SUPER_ADMIN,
            telephone=None,
            pic_profile=None,
            doit_changer_mot_de_passe=True,
        )
    except IntegrityError:
        # Another worker inserted the same email at the same moment (unique index on email).
        db.rollback()
        return None
    return utilisateur, temporaire


def authentifier(db: Session, email: str, mot_de_passe: str, roles_autorises: frozenset[str]) -> Utilisateur:
    utilisateur = trouver_par_email(db, email)
    # Same error for unknown email and wrong password, so the response doesn't reveal which emails exist.
    if utilisateur is None or not verify_password(mot_de_passe, utilisateur.mot_de_passe_hash):
        raise IdentifiantsInvalides()
    if not utilisateur.actif:
        raise CompteDesactive()
    # Checked only after the password, so this reveals the role only to someone who already has the password.
    if utilisateur.role not in roles_autorises:
        raise RoleNonAutorise()
    return utilisateur


def changer_mot_de_passe(db: Session, utilisateur: Utilisateur, data: PasswordChange) -> Utilisateur:
    if not verify_password(data.current_password, utilisateur.mot_de_passe_hash):
        raise MotDePasseActuelIncorrect()
    utilisateur.mot_de_passe_hash = hash_password(data.new_password)
    utilisateur.doit_changer_mot_de_passe = False
    db.commit()
    db.refresh(utilisateur)
    return utilisateur


def modifier_compte(db: Session, utilisateur: Utilisateur, data: UtilisateurUpdate) -> Utilisateur:
    """Self-service profile update. Role, status and password can't be changed here."""
    for champ, valeur in data.model_dump(exclude_unset=True).items():
        setattr(utilisateur, champ, valeur)
    db.commit()
    db.refresh(utilisateur)
    return utilisateur


def modifier_utilisateur_admin(
    db: Session, cible: Utilisateur, data: UtilisateurAdminUpdate, acteur: Utilisateur
) -> Utilisateur:
    """Staff update of another account. The router has already checked that the caller may see `cible`."""
    changements = data.model_dump(exclude_unset=True)
    if {"role", "actif"} & changements.keys() and cible.id_utilisateur == acteur.id_utilisateur:
        raise ModificationInterdite("Vous ne pouvez pas modifier votre propre rôle ou statut")
    if "role" in changements:
        if acteur.role != ROLE_SUPER_ADMIN:
            raise ModificationInterdite("Seul le super administrateur peut changer le rôle d'un compte")
        if changements["role"] == ROLE_SUPER_ADMIN:
            raise ModificationInterdite("Le rôle super administrateur ne peut pas être attribué")

    for champ, valeur in changements.items():
        setattr(cible, champ, valeur)
    db.commit()
    db.refresh(cible)
    return cible


def supprimer_compte(db: Session, utilisateur: Utilisateur) -> None:
    """Self-service delete. Same history rule as the admin delete; the super_admin account is never deleted this way."""
    if utilisateur.role == ROLE_SUPER_ADMIN:
        raise ModificationInterdite("Le super administrateur ne peut pas supprimer son propre compte")
    supprimer_utilisateur(db, utilisateur.id_utilisateur, frozenset({utilisateur.role}))
