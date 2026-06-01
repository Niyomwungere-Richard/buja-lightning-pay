from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session
import asyncio
import logging

from app.db.session import get_db
from app.services import lightning_service
from app.core.security import get_current_active_user, decode_token
from app.websocket.manager import ws_manager

router = APIRouter(prefix="/lightning", tags=["Lightning Network"])
logger = logging.getLogger(__name__)


@router.post("/invoice/{order_id}")
async def create_invoice(
    order_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_active_user)
):
    """
    Génère une invoice Lightning sur le nœud marchand.
    Retourne le payment_request BOLT11 + QR Code en base64.
    """
    return lightning_service.create_invoice_for_order(db, order_id, current_user.id)


@router.get("/balance")
async def get_balance(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_active_user)
):
    """Retourne le solde Lightning de l'utilisateur (local/remote balance)."""
    return lightning_service.get_user_balance(db, current_user.id)


@router.get("/channel-status")
async def get_channel_status(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_active_user)
):
    """État du canal Lightning entre l'utilisateur et le marchand."""
    return lightning_service.get_channel_status(db, current_user.id)


@router.post("/ensure-channel")
async def ensure_channel(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_active_user)
):
    """
    JIT : crée automatiquement un canal si l'utilisateur n'en a pas.
    Retourne immédiatement, notifie via WebSocket quand prêt.
    """
    return await lightning_service.ensure_channel_jit(db, current_user.id)


@router.get("/zeus-connect-qr")
async def get_zeus_connect(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_active_user)
):
    """
    Génère le QR Code de connexion pour Zeus Wallet.
    Permet à l'utilisateur de connecter Zeus à son nœud Polar.
    """
    return lightning_service.get_zeus_connect_info(db, current_user.id)


@router.get("/node-status")
async def get_node_status(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_active_user)
):
    """Statut du nœud LND de l'utilisateur."""
    from app.models.lnd_node import LNDNode
    node = db.query(LNDNode).filter(LNDNode.user_id == current_user.id).first()
    if not node:
        return {"status": "NOT_CREATED", "message": "Nœud non encore créé"}
    return {
        "status": node.status.value if hasattr(node.status, 'value') else node.status,
        "alias": node.alias,
        "pubkey": node.node_pubkey,
        "host": node.host,
        "grpc_port": node.grpc_port,
        "channel_point": node.channel_point,
        "local_balance_sats": node.local_balance_sats,
        "error_message": node.error_message,
    }


# ------------------------------------------------------------------ #
#  WebSocket : confirmation de paiement en temps réel
# ------------------------------------------------------------------ #

@router.websocket("/ws/payment/{payment_hash}")
async def ws_payment_status(websocket: WebSocket, payment_hash: str):
    """
    WebSocket pour surveiller le statut d'un paiement.
    Le frontend se connecte ici après avoir affiché le QR Code.
    Reçoit un message quand l'invoice est réglée.
    """
    await ws_manager.connect_payment(websocket, payment_hash)
    try:
        # Vérifier si déjà payé
        status = lightning_service.check_invoice_status(payment_hash)
        if status.get("settled"):
            await websocket.send_json({
                "type": "payment_confirmed",
                "payment_hash": payment_hash,
                "message": "Déjà payé ✅",
            })

        # Attendre les notifications
        while True:
            try:
                # Garder la connexion vivante avec ping
                await asyncio.wait_for(websocket.receive_text(), timeout=30)
            except asyncio.TimeoutError:
                await websocket.send_json({"type": "ping"})
    except WebSocketDisconnect:
        ws_manager.disconnect_payment(websocket, payment_hash)
    except Exception as e:
        logger.error(f"WS payment error: {e}")
        ws_manager.disconnect_payment(websocket, payment_hash)


# ------------------------------------------------------------------ #
#  WebSocket : progression provisioning nœud
# ------------------------------------------------------------------ #

@router.websocket("/ws/node-provision")
async def ws_node_provision(websocket: WebSocket, token: str = ""):
    """
    WebSocket pour suivre la progression de la création du nœud LND.
    Authentification via query param token.
    """
    payload = decode_token(token) if token else None
    if not payload:
        await websocket.close(code=4001, reason="Non authentifié")
        return

    user_id = int(payload.get("sub", 0))
    await ws_manager.connect_user(websocket, user_id)

    try:
        while True:
            try:
                await asyncio.wait_for(websocket.receive_text(), timeout=60)
            except asyncio.TimeoutError:
                await websocket.send_json({"type": "ping"})
    except WebSocketDisconnect:
        ws_manager.disconnect_user(websocket, user_id)
    except Exception as e:
        logger.error(f"WS provision error: {e}")
        ws_manager.disconnect_user(websocket, user_id)
