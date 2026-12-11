"""Create the first super_admin from the command line. Only a super_admin can create admins,
so this is how the first one is made.

Usage (from the project root):
    uv run python -m scripts.create_super_admin --email root@example.ma --nom Nom --prenom Prenom

The temporary password is printed once. It must be changed at first login.
"""

import argparse

from pydantic import ValidationError

from src.core.roles import ROLE_SUPER_ADMIN
from src.db import SessionLocal
from src.schemas.utilisateur import CompteTemporaireCreate
from src.services import utilisateur as service


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a super_admin account with a temporary password.")
    parser.add_argument("--email", required=True)
    parser.add_argument("--nom", required=True)
    parser.add_argument("--prenom", required=True)
    args = parser.parse_args()

    try:
        data = CompteTemporaireCreate(nom=args.nom, prenom=args.prenom, email=args.email)
    except ValidationError as exc:
        raise SystemExit(f"Invalid input: {exc}")

    with SessionLocal() as db:
        try:
            utilisateur, temporaire = service.creer_compte_temporaire(db, data, ROLE_SUPER_ADMIN)
        except service.EmailDejaUtilise:
            raise SystemExit(f"An account already exists for {args.email}")

    print(f"Super admin created: {utilisateur.email}")
    print(f"Temporary password (shown once, must be changed at first login): {temporaire}")


if __name__ == "__main__":
    main()
