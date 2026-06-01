from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List

from app.db.session import get_db
from app.schemas.order import CreateOrderRequest
from app.services import order_service
from app.core.security import get_current_active_user

router = APIRouter(prefix="/orders", tags=["Commandes"])


@router.post("", status_code=201)
async def create_order(
    data: CreateOrderRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_active_user)
):
    """Crée une commande depuis le panier."""
    order = order_service.create_order(db, current_user.id, data)
    return order_service.serialize_order(order)


@router.get("")
async def list_orders(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_active_user)
):
    """Historique des commandes de l'utilisateur."""
    orders = order_service.get_user_orders(db, current_user.id)
    return [order_service.serialize_order(o) for o in orders]


@router.get("/{order_id}")
async def get_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_active_user)
):
    """Détail d'une commande."""
    order = order_service.get_order_detail(db, order_id, current_user.id)
    return order_service.serialize_order(order)


@router.delete("/{order_id}")
async def cancel_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_active_user)
):
    """Annule une commande en attente."""
    order = order_service.cancel_order(db, order_id, current_user.id)
    return {"message": "Commande annulée", "order_id": order.id}
