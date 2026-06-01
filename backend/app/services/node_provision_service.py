"""
Service de provisioning automatique des nœuds LND utilisateurs.
Appelé en background task lors de l'activation du compte.

Phases :
1. CREATING  → Lance le conteneur Docker LND
2. FUNDING   → Envoie des fonds on-chain via faucet regtest
3. OPENING_CHANNEL → Ouvre un canal privé vers le nœud marchand
4. READY     → Nœud opérationnel

Notifie le frontend via WebSocket à chaque phase.
"""
import asyncio
import logging
import subprocess
import time
from pathlib import Path
from typing import Optional

from app.core.config import settings
from app.core.security import encrypt_data

logger = logging.getLogger(__name__)

# WebSocket manager (partagé avec les routes)
_ws_manager = None


def get_ws_manager():
    global _ws_manager
    if _ws_manager is None:
        from app.websocket.manager import ws_manager
        _ws_manager = ws_manager
    return _ws_manager


async def notify_progress(user_id: int, phase: str, message: str, progress: int):
    """Envoie une mise à jour de progression via WebSocket."""
    try:
        manager = get_ws_manager()
        await manager.send_to_user(user_id, {
            "type": "node_provision",
            "phase": phase,
            "message": message,
            "progress": progress,
        })
    except Exception as e:
        logger.warning(f"WebSocket notify failed: {e}")


def provision_user_node(user_id: int):
    """
    Point d'entrée du provisioning (appelé depuis BackgroundTasks).
    Lance la coroutine asynchrone.
    """
    import asyncio
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(_provision_async(user_id))
    except Exception as e:
        logger.error(f"❌ Provisioning user {user_id} échoué: {e}")
        _set_node_error(user_id, str(e))
    finally:
        loop.close()


async def _provision_async(user_id: int):
    """Logique asynchrone complète de provisioning."""
    from app.db.session import SessionLocal
    from app.models.lnd_node import LNDNode, NodeStatus
    from app.models.user import User

    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            logger.error(f"User {user_id} introuvable")
            return

        username = user.email.split("@")[0].replace(".", "_")
        container_name = f"polar-buja-user-{user_id}"
        grpc_port = 10100 + user_id  # ports dynamiques à partir de 10101

        # Créer l'entrée LNDNode en BDD
        node = LNDNode(
            user_id=user_id,
            host="127.0.0.1",
            grpc_port=grpc_port,
            alias=f"user-{username}",
            container_name=container_name,
            status=NodeStatus.CREATING,
        )
        db.add(node)
        db.commit()

        logger.info(f"🚀 Phase 1/4 : Création nœud pour user {user_id}")
        await notify_progress(user_id, "CREATING", "Création du nœud Lightning...", 10)

        # Phase 1 : Créer le nœud via script
        node_info = await _create_lnd_node(container_name, grpc_port, user_id)

        node.macaroon_hex_encrypted = encrypt_data(node_info["macaroon_hex"])
        node.tls_cert_hex_encrypted = encrypt_data(node_info["tls_cert_hex"])
        node.node_pubkey = node_info["pubkey"]
        node.status = NodeStatus.FUNDING
        db.commit()

        logger.info(f"💰 Phase 2/4 : Financement nœud user {user_id}")
        await notify_progress(user_id, "FUNDING", "Envoi de fonds sur le nœud...", 35)

        # Phase 2 : Financer le nœud
        from app.lightning.lnd_client import LNDClient
        client = LNDClient(
            host="127.0.0.1",
            grpc_port=grpc_port,
            macaroon_hex=node_info["macaroon_hex"],
            tls_cert_hex=node_info["tls_cert_hex"],
            alias=f"user-{user_id}",
        )

        address = client.new_address()
        await _fund_via_faucet(address, amount_btc=0.01)
        await _mine_blocks(1)
        await asyncio.sleep(3)  # Attendre synchronisation

        logger.info(f"⚡ Phase 3/4 : Ouverture canal user {user_id}")
        await notify_progress(user_id, "OPENING_CHANNEL", "Ouverture du canal Lightning...", 65)

        node.status = NodeStatus.OPENING_CHANNEL
        db.commit()

        # Phase 3 : Ouvrir canal vers le marchand
        merchant_pubkey = settings.MERCHANT_NODE_PUBKEY
        if not merchant_pubkey:
            # Récupérer depuis le nœud marchand
            from app.lightning.node_manager import node_manager
            merchant = node_manager.get_merchant_client()
            if merchant:
                info = merchant.get_info()
                merchant_pubkey = info.get("identity_pubkey", "")

        channel_point = None
        if merchant_pubkey:
            # Connecter d'abord les deux nœuds (peer)
            await _connect_peer(client, merchant_pubkey, settings.MERCHANT_NODE_HOST, settings.MERCHANT_NODE_GRPC_PORT)
            await asyncio.sleep(2)

            result = client.open_channel_sync(
                node_pubkey_hex=merchant_pubkey,
                local_funding_amount=settings.CHANNEL_CAPACITY_SATS,
                push_sat=0,
                private=True,
            )
            channel_point = result.get("channel_point")
            await _mine_blocks(3)
            await asyncio.sleep(5)  # Attendre activation canal
        else:
            logger.warning("⚠️  MERCHANT_PUBKEY non configuré — canal non créé")

        # Phase 4 : Nœud prêt
        node.channel_point = channel_point
        node.local_balance_sats = settings.CHANNEL_CAPACITY_SATS
        node.status = NodeStatus.READY
        db.commit()

        # Enregistrer dans le node_manager
        from app.lightning.node_manager import node_manager
        node_manager.register_user_client(user_id, client)

        logger.info(f"✅ Phase 4/4 : Nœud user {user_id} PRÊT !")
        await notify_progress(user_id, "READY", "Nœud Lightning prêt ! Vous pouvez payer.", 100)

    except Exception as e:
        logger.error(f"❌ Erreur provisioning user {user_id}: {e}")
        _set_node_error_db(db, user_id, str(e))
        await notify_progress(user_id, "ERROR", f"Erreur: {e}", 0)
        raise
    finally:
        db.close()


async def _create_lnd_node(container_name: str, grpc_port: int, user_id: int) -> dict:
    """
    Appelle le script create_user_node.py pour créer le conteneur Docker LND.
    Retourne les credentials du nœud.
    """
    import sys
    import json
    script_path = Path(__file__).parent.parent.parent.parent / "scripts" / "create_user_node.py"

    proc = await asyncio.create_subprocess_exec(
        sys.executable, str(script_path),
        "--container-name", container_name,
        "--grpc-port", str(grpc_port),
        "--user-id", str(user_id),
        "--output", "json",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()

    if proc.returncode != 0:
        error_msg = stderr.decode()
        # Mode simulation si script pas disponible
        logger.warning(f"⚠️  Script create_user_node.py non disponible: {error_msg}")
        logger.warning("⚠️  Mode simulation activé pour le provisioning")
        return _simulate_node_creation(grpc_port, user_id)

    try:
        return json.loads(stdout.decode())
    except json.JSONDecodeError:
        return _simulate_node_creation(grpc_port, user_id)


def _simulate_node_creation(grpc_port: int, user_id: int) -> dict:
    """
    Simulation du provisioning pour développement sans Polar.
    Retourne des credentials factices.
    """
    import secrets
    logger.info(f"🎭 Simulation création nœud pour user {user_id}")
    return {
        "pubkey": secrets.token_hex(33),
        "macaroon_hex": secrets.token_hex(200),
        "tls_cert_hex": secrets.token_hex(500),
        "host": "127.0.0.1",
        "grpc_port": grpc_port,
    }


async def _fund_via_faucet(address: str, amount_btc: float = 0.01):
    """Envoie des fonds regtest via bitcoind RPC."""
    import aiohttp
    import json

    rpc_data = {
        "jsonrpc": "1.0",
        "id": "faucet",
        "method": "sendtoaddress",
        "params": [address, amount_btc]
    }

    try:
        async with aiohttp.ClientSession() as session:
            auth = aiohttp.BasicAuth(settings.BITCOIND_RPC_USER, settings.BITCOIND_RPC_PASS)
            async with session.post(
                f"http://{settings.BITCOIND_RPC_HOST}:{settings.BITCOIND_RPC_PORT}",
                json=rpc_data,
                auth=auth,
            ) as resp:
                result = await resp.json()
                if result.get("error"):
                    logger.warning(f"Faucet RPC error: {result['error']} — mode simulation")
                else:
                    logger.info(f"💰 Faucet: {amount_btc} BTC envoyés à {address}")
    except Exception as e:
        logger.warning(f"⚠️  Faucet indisponible: {e} — simulation")


async def _mine_blocks(n: int):
    """Mine n blocs en regtest via bitcoind."""
    import aiohttp

    rpc_data = {
        "jsonrpc": "1.0",
        "id": "mine",
        "method": "generatetoaddress",
        "params": [n, "bcrt1qfaucetaddress000000000000000000000000000"]
    }

    try:
        async with aiohttp.ClientSession() as session:
            auth = aiohttp.BasicAuth(settings.BITCOIND_RPC_USER, settings.BITCOIND_RPC_PASS)
            async with session.post(
                f"http://{settings.BITCOIND_RPC_HOST}:{settings.BITCOIND_RPC_PORT}",
                json=rpc_data,
                auth=auth,
            ) as resp:
                await resp.json()
                logger.info(f"⛏️  {n} blocs minés")
    except Exception as e:
        logger.warning(f"⚠️  Mine blocks: {e} — simulation")
        await asyncio.sleep(n * 0.5)  # Simuler le temps de minage


async def _connect_peer(client, pubkey: str, host: str, port: int):
    """Connecte deux nœuds LND en pairs."""
    try:
        if hasattr(client, '_get_stub'):
            from app.lightning.proto import lightning_pb2 as ln
            stub = client._get_stub()
            stub.ConnectPeer(ln.ConnectPeerRequest(
                addr=ln.LightningAddress(pubkey=pubkey, host=f"{host}:{port}")
            ))
    except Exception as e:
        logger.warning(f"ConnectPeer: {e} — peut-être déjà connectés")


def _set_node_error(user_id: int, error_msg: str):
    from app.db.session import SessionLocal
    from app.models.lnd_node import LNDNode, NodeStatus
    db = SessionLocal()
    try:
        node = db.query(LNDNode).filter(LNDNode.user_id == user_id).first()
        if node:
            node.status = NodeStatus.ERROR
            node.error_message = error_msg[:500]
            db.commit()
    finally:
        db.close()


def _set_node_error_db(db, user_id: int, error_msg: str):
    from app.models.lnd_node import LNDNode, NodeStatus
    node = db.query(LNDNode).filter(LNDNode.user_id == user_id).first()
    if node:
        node.status = NodeStatus.ERROR
        node.error_message = error_msg[:500]
        db.commit()
