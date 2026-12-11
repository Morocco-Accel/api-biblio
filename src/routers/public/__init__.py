from fastapi import APIRouter

from .auth import router as auth_router
from .catalogue import router as catalogue_router
from .inscription import router as inscription_router

# Every route under public/ works without an access token: inscription, login, token refresh, logout, catalogue.
router = APIRouter()
router.include_router(inscription_router)
router.include_router(auth_router)
router.include_router(catalogue_router)

__all__ = ["router"]
