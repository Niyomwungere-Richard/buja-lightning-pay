"""
Gestionnaire centralisé de connexions LND.
- Nœud marchand : préchargé au démarrage
- Nœuds utilisateurs : chargés à la demande (lazy loading)
"""
from typing import Dict, Optional
from app.lightning.lnd_client import LNDClient
from app.core.config import settings
from app.core.security import decrypt_data
import logging

logger = logging.getLogger(__name__)


class NodeManager:
    """Singleton gérant tous les clients LND actifs."""

    _instance = None
    _nodes: Dict[str, LNDClient] = {}
    MERCHANT_KEY = "merchant"

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._nodes = {}
        return cls._instance

    def init_merchant_node(self) -> bool:
        """Initialise le nœud marchand depuis les variables d'environnement."""
        try:
            macaroon_path = settings.MERCHANT_NODE_MACAROON_PATH
            cert_path = settings.MERCHANT_NODE_TLS_CERT_PATH

            if not macaroon_path or not cert_path:
                logger.warning("⚠️  Credentials marchand non configurés dans .env")
                return False

            from pathlib import Path
            macaroon_hex = Path(macaroon_path).read_bytes().hex()
            tls_cert_hex = Path(cert_path).read_bytes().hex()

            client = LNDClient(
                host=settings.MERCHANT_NODE_HOST,
                grpc_port=settings.MERCHANT_NODE_GRPC_PORT,
                macaroon_hex=macaroon_hex,
                tls_cert_hex=tls_cert_hex,
                alias="marchand-buja",
            )

            # Test de connexion
            info = client.get_info()
            self._nodes[self.MERCHANT_KEY] = client
            logger.info(f"✅ Nœud marchand connecté: {info.get('alias')} ({info.get('identity_pubkey', '')[:20]}...)")
            return True

        except FileNotFoundError:
            logger.warning("⚠️  Fichiers macaroon/cert du marchand introuvables — mode simulation activé")
            return False
        except Exception as e:
            logger.error(f"❌ Connexion nœud marchand échouée: {e}")
            return False

    def get_merchant_client(self) -> Optional[LNDClient]:
        return self._nodes.get(self.MERCHANT_KEY)

    def get_user_client(self, user_id: int, db=None) -> Optional[LNDClient]:
        """
        Récupère le client LND d'un utilisateur.
        Lazy loading : charge depuis la BDD si pas en mémoire.
        """
        key = f"user_{user_id}"

        if key in self._nodes:
            return self._nodes[key]

        # Charger depuis la BDD
        if db is None:
            return None

        from app.models.lnd_node import LNDNode, NodeStatus
        node = db.query(LNDNode).filter(
            LNDNode.user_id == user_id,
            LNDNode.status == NodeStatus.READY
        ).first()

        if not node:
            return None

        try:
            macaroon_hex = decrypt_data(node.macaroon_hex_encrypted)
            tls_cert_hex = decrypt_data(node.tls_cert_hex_encrypted)

            client = LNDClient(
                host=node.host,
                grpc_port=node.grpc_port,
                macaroon_hex=macaroon_hex,
                tls_cert_hex=tls_cert_hex,
                alias=node.alias or f"user-{user_id}",
            )
            self._nodes[key] = client
            return client

        except Exception as e:
            logger.error(f"❌ Chargement nœud user {user_id} échoué: {e}")
            return None

    def register_user_client(self, user_id: int, client: LNDClient):
        """Enregistre un client utilisateur après provisioning."""
        self._nodes[f"user_{user_id}"] = client

    def remove_user_client(self, user_id: int):
        key = f"user_{user_id}"
        if key in self._nodes:
            try:
                self._nodes[key].close()
            except Exception:
                pass
            del self._nodes[key]

    def list_active_nodes(self) -> list:
        return list(self._nodes.keys())

    def health_check_all(self) -> dict:
        results = {}
        for key, client in self._nodes.items():
            try:
                info = client.get_info()
                results[key] = {"status": "ok", "alias": info.get("alias"), "synced": info.get("synced_to_chain")}
            except Exception as e:
                results[key] = {"status": "error", "error": str(e)}
        return results


# Instance singleton
node_manager = NodeManager()
