from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Enum as SAEnum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from app.db.session import Base


class NodeStatus(str, enum.Enum):
    CREATING = "CREATING"
    FUNDING = "FUNDING"
    OPENING_CHANNEL = "OPENING_CHANNEL"
    READY = "READY"
    ERROR = "ERROR"


class LNDNode(Base):
    __tablename__ = "lnd_nodes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)

    # Connexion gRPC
    host = Column(String, default="127.0.0.1")
    grpc_port = Column(Integer, nullable=False)
    rest_port = Column(Integer, nullable=True)

    # Credentials chiffrés (Fernet)
    macaroon_hex_encrypted = Column(String, nullable=True)
    tls_cert_hex_encrypted = Column(String, nullable=True)

    # Infos nœud
    node_pubkey = Column(String, nullable=True)
    alias = Column(String, nullable=True)
    container_name = Column(String, nullable=True)  # nom Docker

    # Canal ouvert vers le marchand
    channel_point = Column(String, nullable=True)  # txid:index

    # Statut provisioning
    status = Column(SAEnum(NodeStatus), default=NodeStatus.CREATING)
    error_message = Column(String, nullable=True)

    # Balances (cache, mis à jour à chaque requête)
    local_balance_sats = Column(Integer, default=0)
    remote_balance_sats = Column(Integer, default=0)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relations
    user = relationship("User", back_populates="lnd_node")
