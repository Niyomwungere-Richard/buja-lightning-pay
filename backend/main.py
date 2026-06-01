import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api import auth, products, orders, lightning, admin
from app.lightning.node_manager import node_manager
from app.websocket.manager import watch_merchant_invoices, poll_payment_status

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Démarrage et arrêt de l'application."""
    logger.info("🚀 Démarrage de Buja Lightning Pay...")

    # Connexion nœud marchand
    connected = node_manager.init_merchant_node()
    if connected:
        # Lancer la surveillance des paiements (gRPC stream)
        asyncio.create_task(watch_merchant_invoices())
        logger.info("✅ Surveillance paiements marchands active")
    else:
        # Fallback polling si gRPC non disponible
        asyncio.create_task(poll_payment_status())
        logger.info("⚠️  Mode polling activé (Polar non connecté)")

    logger.info(f"🌐 API disponible sur http://localhost:8000")
    logger.info(f"📖 Docs: http://localhost:8000/docs")

    yield

    logger.info("⛔ Arrêt de l'application...")


app = FastAPI(
    title="Buja Lightning Pay API",
    description="API pour le commerce local à Bujumbura avec paiements Lightning Network",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL, "http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
app.include_router(auth.router)
app.include_router(products.router)
app.include_router(orders.router)
app.include_router(lightning.router)
app.include_router(admin.router)


@app.get("/")
async def root():
    return {
        "app": "Buja Lightning Pay",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
        "merchant_node": "connected" if node_manager.get_merchant_client() else "simulation",
    }


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "active_nodes": node_manager.list_active_nodes(),
    }
