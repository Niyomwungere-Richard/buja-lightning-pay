#!/usr/bin/env python3
"""
Faucet regtest : recharge n'importe quel nœud avec des fonds Bitcoin regtest.
Usage: python faucet.py --address bcrt1q... --amount 0.01
       python faucet.py --user-id 1  (recharge via l'API)
"""
import argparse
import requests
import json
import subprocess
import sys
import os
from requests.auth import HTTPBasicAuth

BITCOIND_HOST = os.getenv("BITCOIND_RPC_HOST", "127.0.0.1")
BITCOIND_PORT = os.getenv("BITCOIND_RPC_PORT", "18443")
BITCOIND_USER = os.getenv("BITCOIND_RPC_USER", "polaruser")
BITCOIND_PASS = os.getenv("BITCOIND_RPC_PASS", "polarpass")


def bitcoind_rpc(method, params=[]):
    r = requests.post(
        f"http://{BITCOIND_HOST}:{BITCOIND_PORT}",
        json={"jsonrpc": "1.0", "id": "faucet", "method": method, "params": params},
        auth=HTTPBasicAuth(BITCOIND_USER, BITCOIND_PASS),
        timeout=10,
    )
    return r.json()


def send_to_address(address: str, amount: float) -> str:
    r = bitcoind_rpc("sendtoaddress", [address, amount])
    if r.get("error"):
        raise RuntimeError(f"RPC error: {r['error']}")
    return r["result"]


def mine_blocks(n: int = 1):
    addr_r = bitcoind_rpc("getnewaddress")
    address = addr_r["result"]
    bitcoind_rpc("generatetoaddress", [n, address])
    print(f"⛏️  {n} blocs minés")


def main():
    parser = argparse.ArgumentParser(description="Faucet regtest pour Buja Lightning Pay")
    parser.add_argument("--address", help="Adresse Bitcoin regtest")
    parser.add_argument("--amount", type=float, default=0.01, help="Montant en BTC (défaut: 0.01)")
    parser.add_argument("--mine", type=int, default=1, help="Blocs à miner après envoi")
    args = parser.parse_args()

    if not args.address:
        print("Usage: python faucet.py --address bcrt1q... [--amount 0.01]")
        sys.exit(1)

    print(f"💰 Envoi de {args.amount} BTC vers {args.address}...")
    try:
        txid = send_to_address(args.address, args.amount)
        print(f"✅ TXID: {txid}")
        mine_blocks(args.mine)
        print(f"✅ {args.amount} BTC envoyés et confirmés !")
    except Exception as e:
        print(f"❌ Erreur: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
