from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, joinedload
from typing import Optional, List

from app.db.session import get_db
from app.models.product import Product, Category
from app.core.config import settings

router = APIRouter(prefix="/products", tags=["Catalogue"])


@router.get("", response_model=List[dict])
async def list_products(
    category: Optional[str] = Query(None, description="Slug de la catégorie"),
    search: Optional[str] = Query(None, description="Recherche par nom"),
    available_only: bool = Query(True),
    db: Session = Depends(get_db)
):
    """Liste les produits avec filtres optionnels."""
    query = db.query(Product).options(joinedload(Product.category))

    if available_only:
        query = query.filter(Product.is_available == True)
    if category:
        query = query.join(Category).filter(Category.slug == category)
    if search:
        query = query.filter(Product.name.ilike(f"%{search}%"))

    products = query.order_by(Product.id).all()
    return [_serialize_product(p) for p in products]


@router.get("/categories", response_model=List[dict])
async def list_categories(db: Session = Depends(get_db)):
    """Liste toutes les catégories."""
    cats = db.query(Category).all()
    return [{"id": c.id, "name": c.name, "slug": c.slug, "emoji": c.emoji} for c in cats]


@router.get("/exchange-rate")
async def get_exchange_rate():
    """Retourne le taux de change BIF/sats simulé."""
    return {
        "btc_bif_rate": settings.BTC_BIF_RATE,
        "sats_per_bif": 100_000_000 / settings.BTC_BIF_RATE,
        "bif_per_sat": settings.BTC_BIF_RATE / 100_000_000,
        "note": "Taux simulé pour l'environnement de développement",
    }


@router.get("/{product_id}", response_model=dict)
async def get_product(product_id: int, db: Session = Depends(get_db)):
    """Détail d'un produit."""
    from fastapi import HTTPException
    product = db.query(Product).options(joinedload(Product.category)).filter(
        Product.id == product_id
    ).first()
    if not product:
        raise HTTPException(status_code=404, detail="Produit introuvable")
    return _serialize_product(product)


def _serialize_product(p: Product) -> dict:
    return {
        "id": p.id,
        "name": p.name,
        "description": p.description,
        "category": {
            "id": p.category.id,
            "name": p.category.name,
            "slug": p.category.slug,
            "emoji": p.category.emoji,
        } if p.category else None,
        "price_bif": p.price_bif,
        "price_sats": p.price_sats,
        "stock": p.stock,
        "image_url": p.image_url,
        "is_available": p.is_available,
        "origin_location": p.origin_location,
    }
