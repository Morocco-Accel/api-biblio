import enum

from sqlalchemy import Enum


# Enums are stored as VARCHAR with a CHECK constraint.

class Role(str, enum.Enum):
    super_admin = "super_admin"
    admin = "admin"
    adherent = "adherent"


class EtatExemplaire(str, enum.Enum):
    neuf = "neuf"
    bon = "bon"
    use = "use"
    abime = "abime"


class StatutExemplaire(str, enum.Enum):
    disponible = "disponible"
    emprunte = "emprunte"
    reserve = "reserve"
    perdu = "perdu"


class StatutPanier(str, enum.Enum):
    actif = "actif"
    valide = "valide"
    abandonne = "abandonne"


class TypeAction(str, enum.Enum):
    reservation = "reservation"
    achat = "achat"


class StatutCommande(str, enum.Enum):
    en_attente = "en_attente"
    payee = "payee"
    expediee = "expediee"
    livree = "livree"
    annulee = "annulee"


class StatutReservation(str, enum.Enum):
    en_attente = "en_attente"
    prete = "prete"
    annulee = "annulee"
    honoree = "honoree"


def str_enum(enum_cls: type[enum.Enum]) -> Enum:
    return Enum(
        enum_cls,
        native_enum=False,
        create_constraint=True,
        length=20,
        values_callable=lambda e: [member.value for member in e],
    )
