from sqlalchemy.orm import Session, joinedload
from fastapi import HTTPException
from typing import List

from app.models.order import Order, OrderItem, OrderStatus
from app.models.product import Product
from app.schemas.order import CreateOrderRequest
from app.core.config import settings


def create_order(db: Session, user_id: int, data: CreateOrderRequest) -> Order:
    """Crée une commande depuis le panier."""
    if not data.items:
        raise HTTPException(status_code=400, detail="Le panier est vide")

    total_sats = 0
    total_bif = 0
    order_items = []

    # Valider et calculer les totaux
    for cart_item in data.items:
        product = db.query(Product).filter(
            Product.id == cart_item.product_id,
            Product.is_available == True
        ).first()

        if not product:
            raise HTTPException(
                status_code=404,
                detail=f"Produit #{cart_item.product_id} introuvable ou indisponible"
            )
        if product.stock < cart_item.quantity:
            raise HTTPException(
                status_code=400,
                detail=f"Stock insuffisant pour {product.name} (disponible: {product.stock})"
            )

        item_sats = product.price_sats * cart_item.quantity
        item_bif = product.price_bif * cart_item.quantity
        total_sats += item_sats
        total_bif += item_bif

        order_items.append(OrderItem(
            product_id=cart_item.product_id,
            quantity=cart_item.quantity,
            unit_price_sats=product.price_sats,
            unit_price_bif=product.price_bif,
        ))

    # Créer la commande
    order = Order(
        user_id=user_id,
        total_sats=total_sats,
        total_bif=total_bif,
        delivery_district=data.delivery_district,
        delivery_address=data.delivery_address,
        status=OrderStatus.PENDING,
    )
    db.add(order)
    db.flush()

    # Associer les items
    for item in order_items:
        item.order_id = order.id
        db.add(item)

    # Décrémenter le stock
    for cart_item in data.items:
        product = db.query(Product).filter(Product.id == cart_item.product_id).first()
        product.stock -= cart_item.quantity

    db.commit()
    db.refresh(order)
    return order


def get_user_orders(db: Session, user_id: int) -> List[Order]:
    return (
        db.query(Order)
        .options(joinedload(Order.items).joinedload(OrderItem.product))
        .filter(Order.user_id == user_id)
        .order_by(Order.created_at.desc())
        .all()
    )


def get_order_detail(db: Session, order_id: int, user_id: int) -> Order:
    order = (
        db.query(Order)
        .options(joinedload(Order.items).joinedload(OrderItem.product))
        .filter(Order.id == order_id, Order.user_id == user_id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=404, detail="Commande introuvable")
    return order


def cancel_order(db: Session, order_id: int, user_id: int) -> Order:
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == user_id
    ).first()

    if not order:
        raise HTTPException(status_code=404, detail="Commande introuvable")
    if order.status not in [OrderStatus.PENDING, OrderStatus.INVOICE_CREATED]:
        raise HTTPException(status_code=400, detail="Cette commande ne peut pas être annulée")

    # Remettre le stock
    for item in order.items:
        product = db.query(Product).filter(Product.id == item.product_id).first()
        if product:
            product.stock += item.quantity

    order.status = OrderStatus.CANCELLED
    db.commit()
    return order


def mark_order_paid(db: Session, payment_hash: str) -> Order:
    """Marque une commande comme payée (appelé par le webhook)."""
    from datetime import datetime
    order = db.query(Order).filter(Order.payment_hash == payment_hash).first()
    if order and order.status == OrderStatus.INVOICE_CREATED:
        order.status = OrderStatus.PAID
        order.paid_at = datetime.utcnow()
        db.commit()
        db.refresh(order)
    return order


def serialize_order(order: Order) -> dict:
    """Sérialise une commande avec ses items."""
    items = []
    for item in order.items:
        items.append({
            "id": item.id,
            "product_id": item.product_id,
            "product_name": item.product.name if item.product else "",
            "quantity": item.quantity,
            "unit_price_sats": item.unit_price_sats,
            "unit_price_bif": item.unit_price_bif,
        })

    return {
        "id": order.id,
        "user_id": order.user_id,
        "total_sats": order.total_sats,
        "total_bif": order.total_bif,
        "status": order.status.value if hasattr(order.status, 'value') else order.status,
        "payment_request": order.payment_request,
        "payment_hash": order.payment_hash,
        "delivery_district": order.delivery_district,
        "delivery_address": order.delivery_address,
        "items": items,
        "created_at": order.created_at.isoformat() if order.created_at else None,
        "paid_at": order.paid_at.isoformat() if order.paid_at else None,
    }
