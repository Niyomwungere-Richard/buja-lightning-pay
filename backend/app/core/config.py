from pydantic_settings import BaseSettings
from pydantic import field_validator
from pathlib import Path
from typing import Optional
import os


class Settings(BaseSettings):
    # Base
    APP_NAME: str = "Buja Lightning Pay"
    DEBUG: bool = True
    FRONTEND_URL: str = "http://localhost:5173"

    # Database
    DATABASE_URL: str = "sqlite:///./buja_pay.db"

    # Security
    SECRET_KEY: str = "dev-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    FERNET_KEY: Optional[str] = None

    # Merchant LND Node (alice in Polar)
    MERCHANT_NODE_HOST: str = "127.0.0.1"
    MERCHANT_NODE_GRPC_PORT: int = 10001
    MERCHANT_NODE_MACAROON_PATH: str = ""
    MERCHANT_NODE_TLS_CERT_PATH: str = ""
    MERCHANT_NODE_PUBKEY: str = ""

    # Polar / Docker
    POLAR_NETWORKS_DIR: str = str(Path.home() / ".polar" / "networks")
    POLAR_NETWORK_ID: int = 1
    LND_DOCKER_IMAGE: str = "polarlightning/lnd:0.17.0-beta"

    # Bitcoind regtest
    BITCOIND_RPC_HOST: str = "127.0.0.1"
    BITCOIND_RPC_PORT: int = 18443
    BITCOIND_RPC_USER: str = "polaruser"
    BITCOIND_RPC_PASS: str = "polarpass"

    # Lightning
    CHANNEL_CAPACITY_SATS: int = 500_000
    INVOICE_EXPIRY_SECONDS: int = 3600

    # Exchange rate
    BTC_BIF_RATE: int = 95_000_000

    # Zeus
    ZEUS_DEEP_LINK_BASE: str = "zeusln://"

    @field_validator("MERCHANT_NODE_MACAROON_PATH", "MERCHANT_NODE_TLS_CERT_PATH", mode="before")
    @classmethod
    def expand_path(cls, v: str) -> str:
        return str(Path(v).expanduser()) if v else v

    @field_validator("POLAR_NETWORKS_DIR", mode="before")
    @classmethod
    def expand_polar_path(cls, v: str) -> str:
        return str(Path(v).expanduser())

    def sats_to_bif(self, sats: int) -> int:
        """Convertit des satoshis en francs burundais."""
        btc = sats / 100_000_000
        return int(btc * self.BTC_BIF_RATE)

    def bif_to_sats(self, bif: int) -> int:
        """Convertit des francs burundais en satoshis."""
        btc = bif / self.BTC_BIF_RATE
        return int(btc * 100_000_000)

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
