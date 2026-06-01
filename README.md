# ⚡ Buja Lightning Pay

Application PWA de commerce local pour **Bujumbura (Burundi)** avec paiements Bitcoin Lightning Network.

---

## 🏗️ Architecture

```
buja-lightning-pay/
├── backend/          # Python 3.11 + FastAPI + SQLAlchemy
├── frontend/         # React 18 + Vite + TypeScript + Tailwind
├── scripts/          # Automatisation Polar / LND
├── docker/           # docker-compose
└── README.md
```

---

## ⚙️ Prérequis

| Outil | Version | Lien |
|---|---|---|
| Python | 3.11+ | https://python.org |
| Node.js | 18+ | https://nodejs.org |
| Docker Desktop | Latest | https://docker.com |
| Polar | 2.x | https://lightningpolar.com |
| Zeus Wallet | Latest | https://zeusln.app |

---

## 🚀 Installation

### 1. Cloner le projet

```bash
git clone <repo>
cd buja-lightning-pay
```

### 2. Configurer Polar

1. Ouvrir **Polar**
2. Créer un nouveau réseau : `buja-pay-network`
3. Ajouter **3 nœuds LND** (alice = marchand, bob, carol = utilisateurs test)
4. Ajouter **1 nœud Bitcoin Core** (bitcoind regtest)
5. Démarrer le réseau
6. Dans Polar, clic droit sur **alice** → "Launch" → noter le port gRPC (ex: 10001)
7. Miner 101 blocs depuis bitcoind pour activer le réseau

### 3. Configurer le backend

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Copier et remplir le fichier d'environnement
cp .env.example .env
```

Éditer `.env` :

```env
# Chemin vers les fichiers Polar de alice (nœud marchand)
MERCHANT_NODE_MACAROON_PATH=/.polar/networks/3/volumes/lnd/alice/data/chain/bitcoin/regtest/admin.macaroon
MERCHANT_NODE_TLS_CERT_PATH=/.polar/networks/3/volumes/lnd/alice/tls.cert
MERCHANT_NODE_GRPC_PORT=10001
```

Initialiser la base de données et les données de test :

```bash
python -m app.db.init_db
```

Lancer le backend :

```bash
uvicorn main:app --reload --port 8000
```

### 4. Configurer le frontend

```bash
cd frontend
npm install
npm run dev
```

L'application est disponible sur http://localhost:5173

### 5. Configurer Zeus Wallet (pour tester les paiements)

1. Télécharger Zeus depuis https://zeusln.app
2. Dans l'app Buja Lightning Pay, créer un compte et l'activer
3. Aller dans **Profil → Mon Nœud → QR Zeus**
4. Dans Zeus : `+` → `Scan QR` → scanner le QR affiché
5. Zeus est maintenant connecté à ton nœud Polar !

---

## 🔄 Flux complet de test

```
1. Ouvrir http://localhost:5173
2. Naviguer le catalogue (café, artisanat, fruits...)
3. Ajouter des produits au panier
4. Cliquer "Commander" → redirection vers /register
5. S'inscrire avec un email
6. Activer le compte (lien dans la console en mode dev)
7. Attendre la création du nœud LND (~30 secondes)
8. Retourner au panier → finaliser la commande
9. Page de commande : QR Code invoice affiché
10. Ouvrir Zeus → coller ou scanner l'invoice
11. Zeus paie → confirmation apparaît en temps réel !
```

---

## 🌐 API Documentation

Une fois le backend lancé : http://localhost:8000/docs

---

## 🗂️ Catégories de produits

- ☕ Café & Thé (Café Arabica du Burundi, Thé de Teza...)
- 🥭 Fruits & Légumes (Mangues, Avocats, Bananes plantains...)
- 🎨 Artisanat (Paniers tressés, Sculptures, Bijoux...)
- 👗 Vêtements (Pagnes, Tenues traditionnelles...)
- 🛠️ Services (Livraison, Réparation, Cours...)

---

## 🏘️ Quartiers de livraison (Bujumbura)

Rohero, Ngagara, Bwiza, Mukaza, Kigobe, Nyakabiga, Buyenzi, Cibitoke, Kamenge, Musaga

---

## ⚡ Architecture Lightning

```
Nœud Marchand (alice - Polar)
    ↑ reçoit les paiements
    |
    | canaux privés
    |
Nœuds Utilisateurs (créés dynamiquement)
    ← financés automatiquement (faucet regtest)
    ← canal ouvert automatiquement (JIT)

Zeus Wallet
    ← connecté au nœud utilisateur
    ← paie les invoices du marchand
```

---

## 🔐 Sécurité (développement)

- Macaroons LND chiffrés en base de données (Fernet)
- JWT pour l'authentification
- Tokens d'activation à usage unique
- ⚠️ Ne jamais déployer en production sans audit de sécurité

---

## 📱 PWA

L'application est installable sur mobile :
- Chrome/Android : bannière "Installer"
- iOS Safari : Partager → "Sur l'écran d'accueil"
