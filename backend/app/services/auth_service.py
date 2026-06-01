from sqlalchemy.orm import Session
from fastapi import HTTPException, status, BackgroundTasks
from datetime import timedelta

from app.models.user import User
from app.schemas.auth import RegisterRequest
from app.core.security import hash_password, verify_password, create_access_token, generate_activation_token
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)


def register_user(db: Session, data: RegisterRequest) -> User:
    """Inscrit un nouvel utilisateur."""
    existing = db.query(User).filter(User.email == data.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Un compte avec cet email existe déjà"
        )

    token = generate_activation_token()
    user = User(
        email=data.email,
        full_name=data.full_name,
        hashed_password=hash_password(data.password),
        is_active=False,
        activation_token=token,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # En développement, afficher le lien d'activation dans la console
    logger.info(f"📧 [DEV] Lien d'activation: http://localhost:5173/activate/{token}")
    logger.info(f"📧 [DEV] Ou: http://localhost:8000/auth/activate/{token}")

    return user


def activate_user(db: Session, token: str, background_tasks: BackgroundTasks) -> User:
    """Active un compte et démarre le provisioning du nœud LND."""
    user = db.query(User).filter(User.activation_token == token).first()
    if not user:
        raise HTTPException(status_code=404, detail="Token d'activation invalide")
    if user.is_active:
        raise HTTPException(status_code=400, detail="Compte déjà activé")

    user.is_active = True
    user.activation_token = None
    db.commit()
    db.refresh(user)

    # Démarrer le provisioning du nœud en arrière-plan
    from app.services.node_provision_service import provision_user_node
    background_tasks.add_task(provision_user_node, user.id)

    logger.info(f"✅ Compte activé: {user.email} — Provisioning nœud LND démarré")
    return user


def login_user(db: Session, email: str, password: str) -> dict:
    """Authentifie un utilisateur et retourne un JWT."""
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email ou mot de passe incorrect"
        )

    token = create_access_token(
        data={"sub": str(user.id)},
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )

    return {
        "access_token": token,
        "token_type": "bearer",
        "user_id": user.id,
        "email": user.email,
        "role": user.role.value if hasattr(user.role, 'value') else user.role,
        "is_active": user.is_active,
    }


def get_user_profile(db: Session, user: User) -> dict:
    """Retourne le profil enrichi de l'utilisateur."""
    from app.models.lnd_node import LNDNode
    node = db.query(LNDNode).filter(LNDNode.user_id == user.id).first()

    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "is_active": user.is_active,
        "role": user.role.value if hasattr(user.role, 'value') else user.role,
        "created_at": user.created_at,
        "has_node": node is not None,
        "node_status": node.status.value if node else None,
    }
