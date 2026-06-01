from fastapi import APIRouter, Depends, BackgroundTasks, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.auth import RegisterRequest, TokenResponse, UserResponse, ActivationResponse
from app.services import auth_service
from app.core.security import get_current_user, get_current_active_user

router = APIRouter(prefix="/auth", tags=["Authentification"])


@router.post("/register", response_model=dict, status_code=201)
async def register(data: RegisterRequest, db: Session = Depends(get_db)):
    """
    Inscrit un nouvel utilisateur.
    Un email de confirmation est envoyé (affiché en console en mode dev).
    """
    user = auth_service.register_user(db, data)
    return {
        "message": "Compte créé ! Vérifiez votre email pour activer votre compte.",
        "user_id": user.id,
        "email": user.email,
        # En dev : on expose le token directement pour faciliter les tests
        "dev_activation_token": user.activation_token,
        "dev_activation_url": f"http://localhost:5173/activate/{user.activation_token}",
    }


@router.get("/activate/{token}", response_model=ActivationResponse)
async def activate(
    token: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Active un compte utilisateur via le token reçu par email.
    Déclenche automatiquement la création du nœud LND en arrière-plan.
    """
    user = auth_service.activate_user(db, token, background_tasks)
    return {
        "message": "Compte activé ! Votre nœud Lightning est en cours de création...",
        "user_id": user.id,
        "node_provisioning_started": True,
    }


@router.post("/login", response_model=TokenResponse)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """Connexion par email/mot de passe. Retourne un JWT."""
    return auth_service.login_user(db, form_data.username, form_data.password)


@router.post("/login-json", response_model=TokenResponse)
async def login_json(
    data: dict,
    db: Session = Depends(get_db)
):
    """Connexion JSON (pour le frontend React)."""
    email = data.get("email")
    password = data.get("password")
    if not email or not password:
        raise HTTPException(status_code=400, detail="Email et mot de passe requis")
    return auth_service.login_user(db, email, password)


@router.get("/me", response_model=UserResponse)
async def get_me(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retourne le profil de l'utilisateur connecté."""
    return auth_service.get_user_profile(db, current_user)
