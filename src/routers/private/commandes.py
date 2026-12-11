from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, Response, status

from dependencies import ActiveUser, AdminUser, DbSession
from src.core.roles import est_staff, peut_agir_sur
from src.schemas.commande import CommandeCreate, CommandeRead, CommandeUpdate, LigneCommandeCreate, LigneCommandeRead, LigneCommandeUpdate
from src.services import commande as service

# Accounts place orders and can cancel their own pending ones. Staff move orders through their statuses.
router = APIRouter(prefix="/commandes", tags=["commandes"])

Id = Annotated[int, Path(ge=1)]


def _charger_visible(db, utilisateur, id_commande: int):
    commande = service.obtenir_commande(db, id_commande)
    if commande is None or not peut_agir_sur(utilisateur.role, utilisateur.id_utilisateur, commande.id_utilisateur):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Commande introuvable")
    return commande


def _erreur_achat(e: Exception) -> HTTPException:
    """Maps the shared order-line errors to HTTP responses."""
    if isinstance(e, service.LivreIntrouvable):
        return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Livre introuvable")
    if isinstance(e, service.LivrePrixManquant):
        return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Ce livre n'a pas de prix de vente")
    if isinstance(e, service.LigneDejaPresente):
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ce livre est déjà dans la commande")
    if isinstance(e, service.StockInsuffisant):
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=e.message)
    if isinstance(e, service.CommandeNonModifiable):
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Les lignes ne peuvent être modifiées qu'en attente")
    raise e


@router.post("", response_model=CommandeRead, status_code=status.HTTP_201_CREATED)
def passer_commande(data: CommandeCreate, utilisateur: ActiveUser, db: DbSession):
    """Orders the given books for the caller, at their current prices. Stock is reserved immediately."""
    lignes = [(l.id_livre, l.quantite) for l in data.lignes]
    try:
        commande = service.creer_commande(db, utilisateur.id_utilisateur, lignes)
    except service.LigneDejaPresente:
        # A malformed request, not a conflict: the same book listed twice in one new order.
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Un livre ne peut apparaître qu'une fois dans une commande",
        )
    except (service.LivreIntrouvable, service.LivrePrixManquant, service.StockInsuffisant) as e:
        raise _erreur_achat(e)
    return CommandeRead.model_validate(service.obtenir_commande(db, commande.id_commande))


@router.get("", response_model=list[CommandeRead])
def lister_commandes(
    utilisateur: ActiveUser,
    db: DbSession,
    id_utilisateur: Annotated[int | None, Query(ge=1)] = None,
):
    filtre = id_utilisateur if est_staff(utilisateur.role) else utilisateur.id_utilisateur
    return [CommandeRead.model_validate(c) for c in service.lister_commandes(db, filtre)]


@router.get("/{id_commande}", response_model=CommandeRead)
def obtenir_commande(id_commande: Id, utilisateur: ActiveUser, db: DbSession):
    return CommandeRead.model_validate(_charger_visible(db, utilisateur, id_commande))


@router.patch("/{id_commande}", response_model=CommandeRead)
def modifier_statut(id_commande: Id, data: CommandeUpdate, utilisateur: ActiveUser, db: DbSession):
    commande = _charger_visible(db, utilisateur, id_commande)
    if data.statut is not None:
        try:
            service.modifier_statut(db, commande, data.statut, est_staff(utilisateur.role))
        except service.ActionInterdite as e:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=e.message)
        except service.TransitionImpossible as e:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=e.message)
    return CommandeRead.model_validate(service.obtenir_commande(db, id_commande))


@router.delete("/{id_commande}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_commande(id_commande: Id, _admin: AdminUser, db: DbSession):
    commande = service.obtenir_commande(db, id_commande)
    if commande is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Commande introuvable")
    try:
        service.supprimer_commande(db, commande)
    except service.CommandeNonSupprimable:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Seule une commande annulée peut être supprimée")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{id_commande}/lignes", response_model=LigneCommandeRead, status_code=status.HTTP_201_CREATED)
def ajouter_ligne(id_commande: Id, data: LigneCommandeCreate, utilisateur: ActiveUser, db: DbSession):
    commande = _charger_visible(db, utilisateur, id_commande)
    try:
        ligne = service.ajouter_ligne(db, commande, data.id_livre, data.quantite)
    except (service.CommandeNonModifiable, service.LivreIntrouvable, service.LivrePrixManquant,
            service.LigneDejaPresente, service.StockInsuffisant) as e:
        raise _erreur_achat(e)
    return LigneCommandeRead.model_validate(ligne)


@router.patch("/{id_commande}/lignes/{id_ligne}", response_model=LigneCommandeRead)
def modifier_ligne(id_commande: Id, id_ligne: Id, data: LigneCommandeUpdate, utilisateur: ActiveUser, db: DbSession):
    commande = _charger_visible(db, utilisateur, id_commande)
    try:
        ligne = service.trouver_ligne(commande, id_ligne)
        if data.quantite is not None:
            ligne = service.modifier_ligne(db, commande, ligne, data.quantite)
    except service.LigneIntrouvable:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ligne introuvable")
    except (service.CommandeNonModifiable, service.StockInsuffisant) as e:
        raise _erreur_achat(e)
    return LigneCommandeRead.model_validate(ligne)


@router.delete("/{id_commande}/lignes/{id_ligne}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_ligne(id_commande: Id, id_ligne: Id, utilisateur: ActiveUser, db: DbSession):
    commande = _charger_visible(db, utilisateur, id_commande)
    try:
        ligne = service.trouver_ligne(commande, id_ligne)
        service.supprimer_ligne(db, commande, ligne)
    except service.LigneIntrouvable:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ligne introuvable")
    except service.CommandeNonModifiable as e:
        raise _erreur_achat(e)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
