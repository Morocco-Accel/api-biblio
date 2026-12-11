from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, Response, status

from dependencies import ActiveUser, DbSession
from src.core.roles import est_staff, peut_agir_sur
from src.schemas.commande import CommandeRead
from src.schemas.panier import LignePanierCreate, LignePanierRead, LignePanierUpdate, PanierRead, PanierValideRead
from src.schemas.emprunt import ReservationRead
from src.services import commande as service_commande
from src.services import panier as service
from src.services.commande import LigneDejaPresente as CommandeLigneDejaPresente
from src.services.commande import LivrePrixManquant, LivreIntrouvable as CommandeLivreIntrouvable
from src.services.commande import StockInsuffisant

# Each account has at most one active cart. Staff can see every cart.
router = APIRouter(prefix="/paniers", tags=["paniers"])

Id = Annotated[int, Path(ge=1)]


def _charger_visible(db, utilisateur, id_panier: int):
    panier = service.obtenir_panier(db, id_panier)
    if panier is None or not peut_agir_sur(utilisateur.role, utilisateur.id_utilisateur, panier.id_utilisateur):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Panier introuvable")
    return panier


def _non_actif() -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ce panier n'est plus actif")


@router.post("", response_model=PanierRead, status_code=status.HTTP_201_CREATED)
def creer_panier(utilisateur: ActiveUser, db: DbSession):
    try:
        panier = service.creer_panier(db, utilisateur.id_utilisateur)
    except service.PanierActifExistant:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Vous avez déjà un panier actif")
    return PanierRead.model_validate(panier)


# Declared before /{id_panier} so "moi" isn't read as an id.
@router.get("/moi", response_model=PanierRead)
def mon_panier(utilisateur: ActiveUser, db: DbSession):
    panier = service.panier_actif(db, utilisateur.id_utilisateur)
    if panier is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Aucun panier actif")
    return PanierRead.model_validate(panier)


@router.get("", response_model=list[PanierRead])
def lister_paniers(
    utilisateur: ActiveUser,
    db: DbSession,
    id_utilisateur: Annotated[int | None, Query(ge=1)] = None,
):
    filtre = id_utilisateur if est_staff(utilisateur.role) else utilisateur.id_utilisateur
    return [PanierRead.model_validate(p) for p in service.lister_paniers(db, filtre)]


@router.get("/{id_panier}", response_model=PanierRead)
def obtenir_panier(id_panier: Id, utilisateur: ActiveUser, db: DbSession):
    return PanierRead.model_validate(_charger_visible(db, utilisateur, id_panier))


@router.delete("/{id_panier}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_panier(id_panier: Id, utilisateur: ActiveUser, db: DbSession):
    panier = _charger_visible(db, utilisateur, id_panier)
    try:
        service.supprimer_panier(db, panier)
    except service.PanierValide:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Un panier validé ne peut pas être supprimé")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{id_panier}/valider", response_model=PanierValideRead, status_code=status.HTTP_201_CREATED)
def valider_panier(id_panier: Id, utilisateur: ActiveUser, db: DbSession):
    """Purchases become one order; reservations become reservations. The cart is then closed."""
    panier = _charger_visible(db, utilisateur, id_panier)
    try:
        panier, id_commande, reservations = service.valider_panier(db, panier)
    except service.PanierNonActif:
        raise _non_actif()
    except service.PanierVide:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Le panier est vide")
    except service.ReservationDejaActive:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Une réservation est déjà en cours pour un des livres")
    except StockInsuffisant as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=e.message)
    except CommandeLivreIntrouvable:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Livre introuvable")
    except LivrePrixManquant:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Un livre du panier n'a pas de prix")
    except CommandeLigneDejaPresente:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Un livre n'apparaît qu'une fois par commande")

    commande = service_commande.obtenir_commande(db, id_commande) if id_commande else None
    return PanierValideRead(
        panier=PanierRead.model_validate(panier),
        commande=CommandeRead.model_validate(commande) if commande else None,
        reservations=[ReservationRead.model_validate(r) for r in reservations],
    )


@router.post("/{id_panier}/lignes", response_model=LignePanierRead, status_code=status.HTTP_201_CREATED)
def ajouter_ligne(id_panier: Id, data: LignePanierCreate, utilisateur: ActiveUser, db: DbSession):
    panier = _charger_visible(db, utilisateur, id_panier)
    try:
        ligne = service.ajouter_ligne(db, panier, data)
    except service.PanierNonActif:
        raise _non_actif()
    except service.LivreIntrouvable:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Livre introuvable")
    except CommandeLigneDejaPresente:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ce livre est déjà dans le panier")
    return LignePanierRead.model_validate(ligne)


@router.patch("/{id_panier}/lignes/{id_ligne}", response_model=LignePanierRead)
def modifier_ligne(id_panier: Id, id_ligne: Id, data: LignePanierUpdate, utilisateur: ActiveUser, db: DbSession):
    panier = _charger_visible(db, utilisateur, id_panier)
    try:
        ligne = service.trouver_ligne(panier, id_ligne)
        ligne = service.modifier_ligne(db, panier, ligne, data)
    except service.LigneIntrouvable:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ligne introuvable")
    except service.PanierNonActif:
        raise _non_actif()
    except service.ReservationQuantite:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Une réservation concerne un seul exemplaire")
    return LignePanierRead.model_validate(ligne)


@router.delete("/{id_panier}/lignes/{id_ligne}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_ligne(id_panier: Id, id_ligne: Id, utilisateur: ActiveUser, db: DbSession):
    panier = _charger_visible(db, utilisateur, id_panier)
    try:
        ligne = service.trouver_ligne(panier, id_ligne)
        service.supprimer_ligne(db, panier, ligne)
    except service.LigneIntrouvable:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ligne introuvable")
    except service.PanierNonActif:
        raise _non_actif()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
