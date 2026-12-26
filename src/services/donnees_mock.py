"""Injection unique du jeu de données de test (src/seeds/seed_mock_data.sql).

Idempotent : si le compte-repère existe déjà, rien n'est écrit. Tout passe dans une seule
transaction : en cas d'erreur, rien n'est inséré et l'injection sera retentée au prochain démarrage.
"""

from pathlib import Path

from sqlalchemy import Engine, text

FICHIER_SEED = Path(__file__).resolve().parents[1] / "seeds" / "seed_mock_data.sql"
# Compte-repère : présent une fois le jeu de données injecté.
EMAIL_REPERE = "adherent001@mock.biblio.ma"


def _instructions(sql: str) -> list[str]:
    """Découpe le fichier en instructions SQL, sans les commentaires ni START/COMMIT (géré par la transaction)."""
    lignes = [l for l in sql.splitlines() if not l.lstrip().startswith("--")]
    morceaux = [m.strip() for m in "\n".join(lignes).split(";\n")]
    return [
        m for m in morceaux
        if m and not m.upper().startswith(("START TRANSACTION", "COMMIT"))
    ]


def semer_donnees_mock(engine: Engine) -> bool:
    """Retourne True si le jeu de données vient d'être injecté, False s'il était déjà là."""
    with engine.connect() as connexion:
        if connexion.execute(text("SELECT 1 FROM utilisateur WHERE email = :e"), {"e": EMAIL_REPERE}).first():
            return False

    sql = FICHIER_SEED.read_text(encoding="utf-8")
    brut = engine.raw_connection()
    try:
        curseur = brut.cursor()
        for instruction in _instructions(sql):
            curseur.execute(instruction)
        brut.commit()
    except Exception:
        brut.rollback()
        raise
    finally:
        brut.close()
    return True
