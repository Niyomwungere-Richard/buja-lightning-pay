from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from typing import List

from app.db.session import get_db
from app.models.order import Order, OrderStatus
from app.models.user import User
from app.models.lnd_node import LNDNode
from app.models.product import Product
from app.schemas.product import ProductCreate, ProductUpdate
from app.core.security import get_admin_user
from app.core.config import settings
from app.services.order_service import serialize_order

router = APIRouter(prefix="/admin", tags=["Administration"])


@router.get("/stats")
async def get_stats(
    db: Session = Depends(get_db),
    _=Depends(get_admin_user)
):
    total_users = db.query(User).count()
    active_users = db.query(User).filter(User.is_active == True).count()
    total_orders = db.query(Order).count()
    paid_orders = db.query(Order).filter(Order.status == OrderStatus.PAID).count()
    total_revenue_sats = db.query(Order).filter(
        Order.status == OrderStatus.PAID
    ).with_entities(Order.total_sats).all()
    revenue = sum(r[0] for r in total_revenue_sats)

    return {
        "total_users": total_users,
        "active_users": active_users,
        "total_orders": total_orders,
        "paid_orders": paid_orders,
        "total_revenue_sats": revenue,
        "total_revenue_bif": settings.sats_to_bif(revenue),
    }


@router.get("/orders")
async def list_all_orders(
    db: Session = Depends(get_db),
    _=Depends(get_admin_user)
):
    orders = db.query(Order).options(
        joinedload(Order.items), joinedload(Order.user)
    ).order_by(Order.created_at.desc()).all()
    return [serialize_order(o) for o in orders]


@router.get("/nodes")
async def list_all_nodes(
    db: Session = Depends(get_db),
    _=Depends(get_admin_user)
):
    nodes = db.query(LNDNode).options(joinedload(LNDNode.user)).all()
    return [
        {
            "id": n.id,
            "user_id": n.user_id,
            "user_email": n.user.email if n.user else None,
            "alias": n.alias,
            "host": n.host,
            "grpc_port": n.grpc_port,
            "status": n.status.value if hasattr(n.status, "value") else n.status,
            "container_name": n.container_name,
            "channel_point": n.channel_point,
            "local_balance_sats": n.local_balance_sats,
            "error_message": n.error_message,
        }
        for n in nodes
    ]


@router.post("/products", status_code=201)
async def create_product(
    data: ProductCreate,
    db: Session = Depends(get_db),
    _=Depends(get_admin_user)
):
    price_sats = settings.bif_to_sats(data.price_bif)
    product = Product(**data.model_dump(), price_sats=price_sats)
    db.add(product)
    db.commit()
    db.refresh(product)
    return {"id": product.id, "message": "Produit créé"}


@router.put("/products/{product_id}")
async def update_product(
    product_id: int,
    data: ProductUpdate,
    db: Session = Depends(get_db),
    _=Depends(get_admin_user)
):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Produit introuvable")
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(product, field, value)
    if data.price_bif:
        product.price_sats = settings.bif_to_sats(data.price_bif)
    db.commit()
    return {"message": "Produit mis à jour"}


@router.post("/faucet/{user_id}")
async def faucet_user(
    user_id: int,
    db: Session = Depends(get_db),
    _=Depends(get_admin_user)
):
    """Recharge le nœud d'un utilisateur en regtest."""
    node = db.query(LNDNode).filter(LNDNode.user_id == user_id).first()
    if not node:
        raise HTTPException(status_code=404, detail="Nœud introuvable")

    from app.core.security import decrypt_data
    from app.lightning.lnd_client import LNDClient
    from app.services.node_provision_service import _fund_via_faucet, _mine_blocks
    import asyncio

    try:
        macaroon_hex = decrypt_data(node.macaroon_hex_encrypted)
        tls_cert_hex = decrypt_data(node.tls_cert_hex_encrypted)
        client = LNDClient(
            host=node.host,
            grpc_port=node.grpc_port,
            macaroon_hex=macaroon_hex,
            tls_cert_hex=tls_cert_hex,
        )
        address = client.new_address()
        await _fund_via_faucet(address, 0.01)
        await _mine_blocks(1)
        return {"message": f"0.01 BTC envoyés au nœud de l'utilisateur {user_id}"}
    except Exception as e:
        return {"message": f"Simulation faucet: {e}"}


@router.post("/mine/{blocks}")
async def mine_blocks(
    blocks: int,
    _=Depends(get_admin_user)
):
    """Mine des blocs en regtest (pour confirmer transactions)."""
    from app.services.node_provision_service import _mine_blocks
    await _mine_blocks(blocks)
    return {"message": f"{blocks} blocs minés"}
