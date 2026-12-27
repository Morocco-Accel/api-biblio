import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.core.config import settings
from src.db import SessionLocal, engine
from src.db.migrations import appliquer_migrations
from src.routers import private, public
from src.services import catalogue_factice as service_catalogue
from src.services import donnees_mock
from src.services import utilisateur as service

# "uvicorn.error" is the logger uvicorn itself prints through, so these lines show in the deploy logs.
logger = logging.getLogger("uvicorn.error")

# The root super_admin created at startup when no super_admin exists yet.
# Its password is generated and printed once in the logs; it must be changed at first login.
ROOT_EMAIL = "root@example.ma"
ROOT_NOM = "Admin"
ROOT_PRENOM = "Super"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Schema first: bring the database to the latest Alembic revision. A failure stops startup.
    if settings.MIGRATIONS_AU_DEMARRAGE:
        appliquer_migrations()
        logger.info("Database migrations are up to date.")
    else:
        logger.info("Startup migrations disabled (MIGRATIONS_AU_DEMARRAGE=false).")

    with SessionLocal() as db:
        cree = service.creer_super_admin_initial(db, email=ROOT_EMAIL, nom=ROOT_NOM, prenom=ROOT_PRENOM)
    if cree is not None:
        utilisateur, mot_de_passe = cree
        logger.warning(
            "Super admin created: email=%s, temporary password=%s. Change it at first login.",
            utilisateur.email,
            mot_de_passe,
        )
    else:
        logger.info("Super admin bootstrap: no account created (a super_admin already exists).")

    # Startup: inject the mock dataset once (idempotent). Failures are logged; the app still starts.
    if settings.SEED_MOCK_DATA:
        try:
            if donnees_mock.semer_donnees_mock(engine):
                logger.warning("Mock dataset injected into the database.")
            else:
                logger.info("Mock dataset already present: nothing injected.")
        except Exception:
            logger.exception("Mock dataset injection failed; nothing was written.")

    # Startup: add the mock catalogue for testing (idempotent). Off when SEED_MOCK_CATALOGUE is false.
    if settings.SEED_MOCK_CATALOGUE:
        with SessionLocal() as db:
            crees = service_catalogue.semer_catalogue_factice(db)
        logger.info(
            "Sample catalogue: %(livres)d livres, %(auteurs)d auteurs, %(editeurs)d editeurs created, "
            "%(anciens_supprimes)d old test books removed.",
            crees,
        )
    else:
        logger.info("Mock catalogue skipped: SEED_MOCK_CATALOGUE is false.")
    yield


app = FastAPI(lifespan=lifespan)

# Browser access from the front end. Auth uses the Authorization header (no cookies), so
# credentials stay off. Origins come from CORS_ORIGINS, never hardcoded.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origines_cors,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {"message": "API is running"}

app.include_router(public.router)
app.include_router(private.router)
