"""
Script d'initialisation de la base de données.
Crée les tables et insère les données de test.
Usage : python -m app.db.init_db
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from app.db.session import engine, SessionLocal, Base
from app.models import user, product, order, lnd_node  # noqa - import pour créer les tables
from app.core.security import hash_password
from app.models.user import User
from app.models.product import Product, Category
from app.core.config import settings


def init_db():
    print("📦 Création des tables...")
    Base.metadata.create_all(bind=engine)
    print("✅ Tables créées")

    db = SessionLocal()
    try:
        # Admin déjà créé ?
        if db.query(User).filter(User.email == "admin@buja.pay").first():
            print("ℹ️  Données déjà présentes, skip.")
            return

        # ---- Créer admin ----
        admin = User(
            email="admin@buja.pay",
            hashed_password=hash_password("Admin1234!"),
            full_name="Admin Buja Pay",
            is_active=True,
            role="ADMIN",
        )
        db.add(admin)

        # ---- Catégories ----
        categories_data = [
            {"name": "Café & Thé", "slug": "cafe-the", "emoji": "☕"},
            {"name": "Fruits & Légumes", "slug": "fruits-legumes", "emoji": "🥭"},
            {"name": "Artisanat", "slug": "artisanat", "emoji": "🎨"},
            {"name": "Vêtements", "slug": "vetements", "emoji": "👗"},
            {"name": "Services", "slug": "services", "emoji": "🛠️"},
        ]
        cats = {}
        for c in categories_data:
            cat = Category(**c)
            db.add(cat)
            db.flush()
            cats[c["slug"]] = cat

        # ---- Produits ----
        products_data = [
            # Café & Thé
            {
                "name": "Café Arabica du Burundi",
                "description": "Café de spécialité cultivé sur les hauts plateaux de Kayanza. Notes de fruits rouges et chocolat.",
                "category_id": cats["cafe-the"].id,
                "price_bif": 8500,
                "stock": 50,
                "image_url": "https://images.unsplash.com/photo-1447933601403-0c6688de566e?w=400",
                "origin_location": "Kayanza",
            },
            {
                "name": "Thé de Teza",
                "description": "Thé noir premium des plantations de Teza. Récolte manuelle, séchage naturel.",
                "category_id": cats["cafe-the"].id,
                "price_bif": 5000,
                "stock": 80,
                "image_url": "https://images.unsplash.com/photo-1564890369478-c89ca6d9cde9?w=400",
                "origin_location": "Teza",
            },
            # Fruits
            {
                "name": "Mangues Kipole (kg)",
                "description": "Mangues sucrées de la plaine de l'Imbo. Disponibles de novembre à février.",
                "category_id": cats["fruits-legumes"].id,
                "price_bif": 3000,
                "stock": 200,
                "image_url": "https://images.unsplash.com/photo-1553279768-865429fa0078?w=400",
                "origin_location": "Imbo",
            },
            {
                "name": "Avocats du Burundi (x5)",
                "description": "Avocats Hass cultivés à Muramvya. Riches en oméga-3.",
                "category_id": cats["fruits-legumes"].id,
                "price_bif": 4500,
                "stock": 150,
                "image_url": "https://images.unsplash.com/photo-1523049673857-eb18f1d7b578?w=400",
                "origin_location": "Muramvya",
            },
            {
                "name": "Bananes Plantains (régime)",
                "description": "Bananes plantains mûres de Cibitoke, idéales pour la cuisson.",
                "category_id": cats["fruits-legumes"].id,
                "price_bif": 6000,
                "stock": 100,
                "image_url": "https://images.unsplash.com/photo-1571771894821-ce9b6c11b08e?w=400",
                "origin_location": "Cibitoke",
            },
            # Artisanat
            {
                "name": "Panier Tressé Imigara",
                "description": "Panier traditionnel burundais tressé à la main. Motifs géométriques en noir et blanc.",
                "category_id": cats["artisanat"].id,
                "price_bif": 25000,
                "stock": 30,
                "image_url": "https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=400",
                "origin_location": "Gitega",
            },
            {
                "name": "Sculpture Bois Ebène",
                "description": "Sculpture artisanale en bois d'ébène. Représente un danseur intore.",
                "category_id": cats["artisanat"].id,
                "price_bif": 45000,
                "stock": 15,
                "image_url": "https://images.unsplash.com/photo-1582555172866-f73bb12a2ab3?w=400",
                "origin_location": "Bujumbura",
            },
            # Vêtements
            {
                "name": "Pagne Africain (2m)",
                "description": "Tissu pagne 100% coton, motifs burundais. Couleurs vives, lavage facile.",
                "category_id": cats["vetements"].id,
                "price_bif": 15000,
                "stock": 60,
                "image_url": "https://images.unsplash.com/photo-1590735213920-68192a487bc2?w=400",
                "origin_location": "Bujumbura",
            },
            # Services
            {
                "name": "Livraison Express Bujumbura",
                "description": "Livraison en moins de 2h dans Bujumbura. Disponible 7j/7 de 8h à 20h.",
                "category_id": cats["services"].id,
                "price_bif": 3500,
                "stock": 999,
                "image_url": "https://images.unsplash.com/photo-1566576912321-d58ddd7a6088?w=400",
                "origin_location": "Bujumbura",
            },
        ]

        for p_data in products_data:
            # Calculer price_sats depuis price_bif
            price_sats = settings.bif_to_sats(p_data["price_bif"])
            product = Product(**p_data, price_sats=price_sats)
            db.add(product)

        db.commit()
        print("✅ Données de test insérées !")
        print("👤 Admin: admin@buja.pay / Admin1234!")
        print("🛍️  9 produits créés dans 5 catégories")

    except Exception as e:
        db.rollback()
        print(f"❌ Erreur: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    init_db()
