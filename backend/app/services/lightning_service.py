"""
Service Lightning : génération d'invoices, vérification canaux JIT,
QR codes, connexion Zeus.
"""
import qrcode
import qrcode.image.pil
import base64
import io
import json
import logging
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.core.config import settings
from app.lightning.node_manager import node_manager
from app.models.order import Order, OrderStatus
from app.models.lnd_node import LNDNode, NodeStatus

logger = logging.getLogger(__name__)


def generate_qr_base64(data: str) -> str:
    """Génère un QR Code en base64 PNG."""
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=8,
        border=4,
    )
    qr.add_data(data.upper())
    qr.make(fit=True)
    img = qr.make_image(fill_color="#1B5E20", back_color="white")
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode()


def create_invoice_for_order(db: Session, order_id: int, user_id: int) -> dict:
    """
    Génère une invoice Lightning sur le nœud marchand pour une commande.
    Retourne payment_request + QR Code en base64.
    """
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == user_id
    ).first()

    if not order:
        raise HTTPException(status_code=404, detail="Commande introuvable")
    if order.status == OrderStatus.PAID:
        raise HTTPException(status_code=400, detail="Cette commande est déjà payée")

    merchant = node_manager.get_merchant_client()

    if merchant:
        # Vrai nœud marchand disponible
        try:
            result = merchant.add_invoice(
                value_sats=order.total_sats,
                memo=f"BujaLightningPay - Commande #{order_id}",
                expiry=settings.INVOICE_EXPIRY_SECONDS,
            )
            payment_request = result["payment_request"]
            payment_hash = result["r_hash"]
        except Exception as e:
            logger.error(f"AddInvoice failed: {e}")
            raise HTTPException(status_code=500, detail=f"Erreur génération invoice: {e}")
    else:
        # Mode simulation (Polar non connecté)
        import secrets
        payment_hash = secrets.token_hex(32)
        payment_request = f"lnbcrt{order.total_sats}n1p_simulated_{payment_hash[:16]}"
        logger.warning("⚠️  Mode simulation : invoice factice générée")

    # Sauvegarder en BDD
    order.payment_request = payment_request
    order.payment_hash = payment_hash
    order.status = OrderStatus.INVOICE_CREATED
    db.commit()

    # Générer le QR Code
    qr_base64 = generate_qr_base64(payment_request)

    expires_at = datetime.utcnow() + timedelta(seconds=settings.INVOICE_EXPIRY_SECONDS)

    return {
        "order_id": order_id,
        "payment_request": payment_request,
        "payment_hash": payment_hash,
        "amount_sats": order.total_sats,
        "amount_bif": order.total_bif,
        "expires_at": expires_at,
        "qr_code_base64": qr_base64,
    }


def get_user_balance(db: Session, user_id: int) -> dict:
    """Retourne le solde Lightning de l'utilisateur."""
    node_record = db.query(LNDNode).filter(LNDNode.user_id == user_id).first()
    if not node_record or node_record.status != NodeStatus.READY:
        return {
            "local_balance_sats": 0,
            "remote_balance_sats": 0,
            "local_balance_bif": 0,
            "pending_open_balance": 0,
        }

    client = node_manager.get_user_client(user_id, db)
    if client:
        try:
            channels = client.list_channels()
            merchant_pubkey = settings.MERCHANT_NODE_PUBKEY
            local_total = sum(
                ch["local_balance"] for ch in channels
                if ch["active"] and (not merchant_pubkey or ch["remote_pubkey"] == merchant_pubkey)
            )
            remote_total = sum(
                ch["remote_balance"] for ch in channels
                if ch["active"] and (not merchant_pubkey or ch["remote_pubkey"] == merchant_pubkey)
            )
            # Mettre à jour le cache en BDD
            node_record.local_balance_sats = local_total
            node_record.remote_balance_sats = remote_total
            db.commit()
        except Exception as e:
            logger.warning(f"Get balance failed: {e}")
            local_total = node_record.local_balance_sats
            remote_total = node_record.remote_balance_sats
    else:
        local_total = node_record.local_balance_sats
        remote_total = node_record.remote_balance_sats

    return {
        "local_balance_sats": local_total,
        "remote_balance_sats": remote_total,
        "local_balance_bif": settings.sats_to_bif(local_total),
        "pending_open_balance": 0,
    }


def get_channel_status(db: Session, user_id: int) -> dict:
    """Vérifie l'état du canal entre l'utilisateur et le marchand."""
    node_record = db.query(LNDNode).filter(LNDNode.user_id == user_id).first()

    if not node_record:
        return {
            "has_channel": False,
            "channel_active": False,
            "local_balance_sats": 0,
            "remote_balance_sats": 0,
            "capacity_sats": 0,
            "channel_point": None,
            "status_message": "Nœud non créé",
        }

    if node_record.status != NodeStatus.READY:
        return {
            "has_channel": False,
            "channel_active": False,
            "local_balance_sats": 0,
            "remote_balance_sats": 0,
            "capacity_sats": 0,
            "channel_point": None,
            "status_message": f"Nœud en cours de configuration ({node_record.status})",
        }

    client = node_manager.get_user_client(user_id, db)
    if not client:
        return {
            "has_channel": bool(node_record.channel_point),
            "channel_active": False,
            "local_balance_sats": node_record.local_balance_sats,
            "remote_balance_sats": node_record.remote_balance_sats,
            "capacity_sats": settings.CHANNEL_CAPACITY_SATS,
            "channel_point": node_record.channel_point,
            "status_message": "Données depuis le cache",
        }

    try:
        channels = client.list_channels()
        merchant_pubkey = settings.MERCHANT_NODE_PUBKEY
        active_channels = [
            ch for ch in channels
            if ch["active"] and (not merchant_pubkey or ch["remote_pubkey"] == merchant_pubkey)
        ]

        if active_channels:
            ch = active_channels[0]
            return {
                "has_channel": True,
                "channel_active": True,
                "local_balance_sats": ch["local_balance"],
                "remote_balance_sats": ch["remote_balance"],
                "capacity_sats": ch["capacity"],
                "channel_point": ch["channel_point"],
                "status_message": "Canal actif — prêt à payer",
            }
        else:
            return {
                "has_channel": False,
                "channel_active": False,
                "local_balance_sats": 0,
                "remote_balance_sats": 0,
                "capacity_sats": 0,
                "channel_point": None,
                "status_message": "Aucun canal actif avec le marchand",
            }
    except Exception as e:
        logger.error(f"channel_status error: {e}")
        return {
            "has_channel": bool(node_record.channel_point),
            "channel_active": False,
            "local_balance_sats": node_record.local_balance_sats,
            "remote_balance_sats": 0,
            "capacity_sats": settings.CHANNEL_CAPACITY_SATS,
            "channel_point": node_record.channel_point,
            "status_message": "Données depuis le cache (nœud inaccessible)",
        }


async def ensure_channel_jit(db: Session, user_id: int) -> dict:
    """
    JIT (Just-In-Time) : crée automatiquement un canal si l'utilisateur n'en a pas.
    """
    status = get_channel_status(db, user_id)

    if status["channel_active"]:
        return {
            "ready": True,
            "message": "Canal déjà actif",
            "local_balance_sats": status["local_balance_sats"],
            "action_taken": "already_existed",
        }

    # Pas de canal → déclencher provisioning channel
    node_record = db.query(LNDNode).filter(LNDNode.user_id == user_id).first()
    if not node_record or node_record.status != NodeStatus.READY:
        raise HTTPException(
            status_code=400,
            detail="Nœud LND non prêt. Attendez la fin de l'activation du compte."
        )

    # Déclencher en background
    import asyncio
    asyncio.create_task(_open_channel_background(db, user_id, node_record))

    return {
        "ready": False,
        "message": "Ouverture du canal en cours... (~30 secondes)",
        "local_balance_sats": 0,
        "action_taken": "created_new",
    }


async def _open_channel_background(db: Session, user_id: int, node_record: LNDNode):
    """Ouvre un canal en arrière-plan et notifie via WebSocket."""
    from app.websocket.manager import ws_manager
    from app.core.security import decrypt_data
    from app.lightning.lnd_client import LNDClient

    try:
        macaroon_hex = decrypt_data(node_record.macaroon_hex_encrypted)
        tls_cert_hex = decrypt_data(node_record.tls_cert_hex_encrypted)

        client = LNDClient(
            host=node_record.host,
            grpc_port=node_record.grpc_port,
            macaroon_hex=macaroon_hex,
            tls_cert_hex=tls_cert_hex,
        )

        await ws_manager.send_to_user(user_id, {
            "type": "channel_update",
            "status": "FUNDING",
            "message": "Rechargement du nœud...",
        })

        # Financer et ouvrir canal
        address = client.new_address()
        from app.services.node_provision_service import _fund_via_faucet, _mine_blocks
        await _fund_via_faucet(address, 0.005)
        await _mine_blocks(1)
        import asyncio
        await asyncio.sleep(3)

        merchant_pubkey = settings.MERCHANT_NODE_PUBKEY
        if merchant_pubkey:
            result = client.open_channel_sync(
                node_pubkey_hex=merchant_pubkey,
                local_funding_amount=settings.CHANNEL_CAPACITY_SATS,
                push_sat=0,
                private=True,
            )
            await _mine_blocks(3)
            await asyncio.sleep(5)

            node_record.channel_point = result.get("channel_point")
            node_record.local_balance_sats = settings.CHANNEL_CAPACITY_SATS
            db.commit()

        await ws_manager.send_to_user(user_id, {
            "type": "channel_update",
            "status": "READY",
            "message": "Canal ouvert ! Vous pouvez maintenant payer.",
            "local_balance_sats": settings.CHANNEL_CAPACITY_SATS,
        })

    except Exception as e:
        logger.error(f"Open channel background failed: {e}")
        await ws_manager.send_to_user(user_id, {
            "type": "channel_update",
            "status": "ERROR",
            "message": f"Erreur ouverture canal: {e}",
        })


def get_zeus_connect_info(db: Session, user_id: int) -> dict:
    """
    Génère les informations de connexion pour Zeus Wallet.
    Zeus se connecte directement au nœud LND de l'utilisateur.
    """
    node_record = db.query(LNDNode).filter(LNDNode.user_id == user_id).first()

    if not node_record or node_record.status != NodeStatus.READY:
        raise HTTPException(
            status_code=400,
            detail="Nœud non prêt. Activez d'abord votre compte."
        )

    from app.core.security import decrypt_data
    macaroon_hex = decrypt_data(node_record.macaroon_hex_encrypted)

    # Format de connexion Zeus (JSON encodé en base64 dans l'URL)
    zeus_config = {
        "host": node_record.host,
        "port": str(node_record.grpc_port),
        "macaroonHex": macaroon_hex,
        "ssl": True,
        "implementation": "LND",
        "enableTor": False,
    }

    connection_string = json.dumps(zeus_config)
    qr_data = f"lndconnect://{node_record.host}:{node_record.grpc_port}?macaroon={base64.urlsafe_b64encode(bytes.fromhex(macaroon_hex)).decode()}"
    qr_base64 = generate_qr_base64(qr_data)

    return {
        "qr_code_base64": qr_base64,
        "connection_string": connection_string,
        "host": node_record.host,
        "port": node_record.grpc_port,
        "instructions": [
            "1. Téléchargez Zeus Wallet sur votre téléphone",
            "2. Ouvrez Zeus → + → Scanner un QR Code",
            "3. Scannez le QR affiché ci-dessus",
            "4. Zeus est maintenant connecté à votre nœud !",
            "5. Vous pouvez voir votre solde et payer des invoices",
        ],
    }


def check_invoice_status(payment_hash: str) -> dict:
    """Vérifie si une invoice a été payée sur le nœud marchand."""
    merchant = node_manager.get_merchant_client()
    if not merchant:
        return {"settled": False, "simulated": True}

    try:
        result = merchant.lookup_invoice(payment_hash)
        return result
    except Exception as e:
        logger.error(f"LookupInvoice failed: {e}")
        return {"settled": False, "error": str(e)}
