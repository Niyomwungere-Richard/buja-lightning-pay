#!/usr/bin/env python3
"""
Initialise le réseau Polar pour Buja Lightning Pay.
- Vérifie que Polar est actif
- Mine 101 blocs (activer coinbase regtest)
- Fonde le nœud marchand (alice)
- Exporte les credentials dans .env

Usage: python setup_polar.py
"""
import subprocess
import json
import os
import sys
import time
import requests
from pathlib import Path
from requests.auth import HTTPBasicAuth

BITCOIND_HOST = "127.0.0.1"
BITCOIND_PORT = "18443"
BITCOIND_USER = "polaruser"
BITCOIND_PASS = "polarpass"

MERCHANT_CONTAINER = "polar-n-alice-1"
BACKEND_ENV = Path(__file__).parent.parent / "backend" / ".env"


def bitcoind_rpc(method, params=[]):
    try:
        r = requests.post(
            f"http://{BITCOIND_HOST}:{BITCOIND_PORT}",
            json={"jsonrpc": "1.0", "id": "setup", "method": method, "params": params},
            auth=HTTPBasicAuth(BITCOIND_USER, BITCOIND_PASS),
            timeout=5,
        )
        return r.json()
    except Exception as e:
        return {"error": str(e)}


def lncli(container, *args):
    cmd = ["docker", "exec", container, "lncli", "--network=regtest"] + list(args)
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr)
    return json.loads(r.stdout) if r.stdout.strip() else {}


def check_polar():
    print("🔍 Vérification de Polar...")
    r = bitcoind_rpc("getblockchaininfo")
    if r.get("error"):
        print("❌ Polar non accessible. Lancez Polar et démarrez le réseau 'buja-pay-network'.")
        sys.exit(1)
    info = r.get("result", {})
    print(f"✅ Bitcoin regtest actif — Bloc #{info.get('blocks', 0)} — Chain: {info.get('chain')}")
    return info.get("blocks", 0)


def mine_to_address(n, address=None):
    if not address:
        r = bitcoind_rpc("getnewaddress")
        address = r["result"]
    bitcoind_rpc("generatetoaddress", [n, address])
    print(f"⛏️  {n} blocs minés")


def setup_merchant_node():
    print("\n⚡ Configuration du nœud marchand (alice)...")
    try:
        info = lncli(MERCHANT_CONTAINER, "getinfo")
        pubkey = info["identity_pubkey"]
        print(f"✅ Nœud marchand: {info['alias']} ({pubkey[:20]}...)")

        # Fonder le nœud marchand
        addr_r = lncli(MERCHANT_CONTAINER, "newaddress", "p2wkh")
        address = addr_r.get("address")
        bitcoind_rpc("sendtoaddress", [address, 1.0])
        mine_to_address(6)
        time.sleep(3)

        balance = lncli(MERCHANT_CONTAINER, "walletbalance")
        print(f"💰 Solde marchand: {balance.get('confirmed_balance', 0)} sats")

        return pubkey

    except Exception as e:
        print(f"⚠️  Nœud marchand: {e}")
        print("    Vérifiez que le conteneur 'polar-n-alice-1' est actif dans Polar")
        return None


def update_env(pubkey: str):
    print("\n📝 Mise à jour du .env...")
    if not BACKEND_ENV.exists():
        print(f"⚠️  .env introuvable à {BACKEND_ENV}")
        print(f"   Ajoutez manuellement: MERCHANT_NODE_PUBKEY={pubkey}")
        return

    content = BACKEND_ENV.read_text()
    if "MERCHANT_NODE_PUBKEY=" in content:
        lines = content.splitlines()
        lines = [f"MERCHANT_NODE_PUBKEY={pubkey}" if l.startswith("MERCHANT_NODE_PUBKEY=") else l for l in lines]
        BACKEND_ENV.write_text("\n".join(lines) + "\n")
    else:
        with open(BACKEND_ENV, "a") as f:
            f.write(f"\nMERCHANT_NODE_PUBKEY={pubkey}\n")

    print(f"✅ MERCHANT_NODE_PUBKEY={pubkey[:30]}... écrit dans .env")


def main():
    print("🚀 Setup Buja Lightning Pay — Polar\n")

    block_count = check_polar()

    # Miner des blocs si nécessaire
    if block_count < 101:
        print(f"\n⛏️  Minage des blocs initiaux ({101 - block_count} blocs)...")
        mine_to_address(101 - block_count)
        time.sleep(2)
    else:
        print(f"✅ {block_count} blocs déjà minés")

    pubkey = setup_merchant_node()

    if pubkey:
        update_env(pubkey)

    print("\n" + "="*50)
    print("✅ Setup terminé !")
    print("="*50)
    print("\nProchaines étapes :")
    print("  1. cd backend && python -m app.db.init_db")
    print("  2. uvicorn main:app --reload")
    print("  3. cd frontend && npm install && npm run dev")
    print("  4. Ouvrir http://localhost:5173")


if __name__ == "__main__":
    main()
