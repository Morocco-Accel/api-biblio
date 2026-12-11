ROLE_ADHERENT = "adherent"
ROLE_ADMIN = "admin"
ROLE_SUPER_ADMIN = "super_admin"

# Roles that may use the admin area (managing adherents).
ROLES_ADMINISTRATION = frozenset({ROLE_ADMIN, ROLE_SUPER_ADMIN})


def roles_consultables(role_connecte: str) -> frozenset[str]:
    """Roles of the accounts an admin may read. Accounts outside this set are treated as not found."""
    if role_connecte == ROLE_SUPER_ADMIN:
        return frozenset({ROLE_ADMIN, ROLE_ADHERENT})
    if role_connecte == ROLE_ADMIN:
        return frozenset({ROLE_ADHERENT})
    return frozenset()


def est_staff(role_connecte: str) -> bool:
    return role_connecte in ROLES_ADMINISTRATION


def peut_agir_sur(role_connecte: str, id_connecte: int, id_proprietaire: int) -> bool:
    """A record's owner, or any staff member, may see and act on it."""
    return est_staff(role_connecte) or id_connecte == id_proprietaire
