"""
Gestionnaire WebSocket pour :
- Notifications de provisioning nœud LND
- Confirmation de paiements Lightning en temps réel
"""
import asyncio
import json
import logging
from typing import Dict, Set
from fastapi import WebSocket

logger = logging.getLogger(__name__)


class WebSocketManager:
    """
    Gère les connexions WebSocket par utilisateur et par payment_hash.
    """

    def __init__(self):
        # user_id → set of WebSocket connections
        self._user_connections: Dict[int, Set[WebSocket]] = {}
        # payment_hash → set of WebSocket connections
        self._payment_connections: Dict[str, Set[WebSocket]] = {}

    # ------------------------------------------------------------------ #
    #  Connexions utilisateur (provisioning nœud)
    # ------------------------------------------------------------------ #

    async def connect_user(self, websocket: WebSocket, user_id: int):
        await websocket.accept()
        if user_id not in self._user_connections:
            self._user_connections[user_id] = set()
        self._user_connections[user_id].add(websocket)
        logger.info(f"WebSocket user {user_id} connecté")

    def disconnect_user(self, websocket: WebSocket, user_id: int):
        if user_id in self._user_connections:
            self._user_connections[user_id].discard(websocket)
            if not self._user_connections[user_id]:
                del self._user_connections[user_id]

    async def send_to_user(self, user_id: int, data: dict):
        if user_id not in self._user_connections:
            return
        dead = set()
        for ws in self._user_connections[user_id]:
            try:
                await ws.send_json(data)
            except Exception:
                dead.add(ws)
        for ws in dead:
            self._user_connections[user_id].discard(ws)

    # ------------------------------------------------------------------ #
    #  Connexions paiement (confirmation invoice)
    # ------------------------------------------------------------------ #

    async def connect_payment(self, websocket: WebSocket, payment_hash: str):
        await websocket.accept()
        if payment_hash not in self._payment_connections:
            self._payment_connections[payment_hash] = set()
        self._payment_connections[payment_hash].add(websocket)
        logger.info(f"WebSocket payment {payment_hash[:16]}... connecté")

    def disconnect_payment(self, websocket: WebSocket, payment_hash: str):
        if payment_hash in self._payment_connections:
            self._payment_connections[payment_hash].discard(websocket)
            if not self._payment_connections[payment_hash]:
                del self._payment_connections[payment_hash]

    async def notify_payment_confirmed(self, payment_hash: str, data: dict):
        """Notifie tous les clients qui écoutent ce payment_hash."""
        if payment_hash not in self._payment_connections:
            return
        for ws in self._payment_connections[payment_hash]:
            try:
                await ws.send_json({
                    "type": "payment_confirmed",
                    "payment_hash": payment_hash,
                    **data,
                })
            except Exception as e:
                logger.warning(f"WS notify payment failed: {e}")

    def get_active_payment_hashes(self) -> list:
        return list(self._payment_connections.keys())

    def has_listeners(self, payment_hash: str) -> bool:
        return bool(self._payment_connections.get(payment_hash))


# Singleton global
ws_manager = WebSocketManager()


# ------------------------------------------------------------------ #
#  Tâche de fond : surveille les paiements sur le nœud marchand
# ------------------------------------------------------------------ #

async def watch_merchant_invoices():
    """
    Tâche de fond qui écoute les invoices réglées sur le nœud marchand
    et notifie les WebSocket correspondants.
    """
    from app.lightning.node_manager import node_manager
    from app.db.session import SessionLocal
    from app.services.order_service import mark_order_paid

    while True:
        merchant = node_manager.get_merchant_client()
        if not merchant:
            logger.warning("Nœud marchand non disponible — retry dans 10s")
            await asyncio.sleep(10)
            continue

        try:
            logger.info("👁️  Surveillance des paiements marchands démarrée")
            for invoice in merchant.subscribe_invoices():
                payment_hash = invoice["payment_hash"]
                logger.info(f"✅ Paiement reçu : {payment_hash[:16]}... ({invoice['value']} sats)")

                # Mettre à jour la commande en BDD
                db = SessionLocal()
                try:
                    order = mark_order_paid(db, payment_hash)
                    order_id = order.id if order else None
                finally:
                    db.close()

                # Notifier le frontend
                await ws_manager.notify_payment_confirmed(payment_hash, {
                    "amount_sats": invoice["value"],
                    "order_id": order_id,
                    "message": "Paiement confirmé ! ✅",
                })

        except Exception as e:
            logger.error(f"Subscribe invoices error: {e} — retry dans 5s")
            await asyncio.sleep(5)


async def poll_payment_status():
    """
    Fallback polling : vérifie périodiquement les invoices en attente.
    Utile si gRPC stream n'est pas disponible.
    """
    from app.lightning.node_manager import node_manager
    from app.db.session import SessionLocal
    from app.services.order_service import mark_order_paid
    from app.services.lightning_service import check_invoice_status

    while True:
        await asyncio.sleep(5)  # Vérifier toutes les 5 secondes

        active_hashes = ws_manager.get_active_payment_hashes()
        if not active_hashes:
            continue

        for payment_hash in active_hashes:
            try:
                result = check_invoice_status(payment_hash)
                if result.get("settled"):
                    db = SessionLocal()
                    try:
                        order = mark_order_paid(db, payment_hash)
                        order_id = order.id if order else None
                    finally:
                        db.close()

                    await ws_manager.notify_payment_confirmed(payment_hash, {
                        "amount_sats": result.get("value", 0),
                        "order_id": order_id,
                        "message": "Paiement confirmé ! ✅",
                    })
            except Exception as e:
                logger.debug(f"Poll {payment_hash[:8]}: {e}")
