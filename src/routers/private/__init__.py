from fastapi import APIRouter, Depends

from dependencies import get_current_user

from .admin import router as admin_router
from .auteurs import router as auteurs_router
from .amendes import router as amendes_router
from .categories import router as categories_router
from .commandes import router as commandes_router
from .compte import router as compte_router
from .editeurs import router as editeurs_router
from .emprunts import router as emprunts_router
from .exemplaires import router as exemplaires_router
from .favoris import router as favoris_router
from .inscription import router as inscription_router
from .livres import router as livres_router
from .paniers import router as paniers_router
from .reservations import router as reservations_router
from .statistiques import router as statistiques_router

# Every route under private/ requires a valid access token. Routes can add stricter checks
# (ActiveUser, AdminUser, SuperAdminUser) on top of this.
router = APIRouter(dependencies=[Depends(get_current_user)])
router.include_router(compte_router)
router.include_router(admin_router)
router.include_router(inscription_router)
router.include_router(categories_router)
router.include_router(auteurs_router)
router.include_router(editeurs_router)
router.include_router(livres_router)
router.include_router(exemplaires_router)
router.include_router(favoris_router)
router.include_router(emprunts_router)
router.include_router(amendes_router)
router.include_router(reservations_router)
router.include_router(paniers_router)
router.include_router(commandes_router)
router.include_router(statistiques_router)

__all__ = ["router"]
