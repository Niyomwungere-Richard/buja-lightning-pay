#!/usr/bin/env python3
"""
Finance un nœud LND et ouvre un canal vers le nœud marchand.
Usage: python fund_and_open_channel.py --user-id 1 --grpc-port 10101
"""
import argparse
import json
import subprocess
import time
import sys
import os
import requests
from requests.auth import HTTPBasicAuth


BITCOIND_HOST = os.getenv("BITCOIND_RPC_HOST", "127.0.0.1")
BITCOIND_PORT = os.getenv("BITCOIND_RPC_PORT", "18443")
BITCOIND_USER = os.getenv("BITCOIND_RPC_USER", "polaruser")
BITCOIND_PASS = os.getenv("BITCOIND_RPC_PASS", "polarpass")
MERCHANT_PUBKEY = os.getenv("MERCHANT_NODE_PUBKEY", "")
MERCHANT_HOST = os.getenv("MERCHANT_NODE_HOST", "127.0.0.1")
MERCHANT_PORT = os.getenv("MERCHANT_NODE_GRPC_PORT", "10001")
CHANNEL_CAPACITY = int(os.getenv("CHANNEL_CAPACITY_SATS", "500000"))


def bitcoind_rpc(method: str, params: list) -> dict:
    payload = {"jsonrpc": "1.0", "id": "script", "method": method, "params": params}
    r = requests.post(
        f"http://{BITCOIND_HOST}:{BITCOIND_PORT}",
        json=payload,
        auth=HTTPBasicAuth(BITCOIND_USER, BITCOIND_PASS),
        timeout=10,
    )
    return r.json()


def lncli(container_name: str, *args) -> dict:
    cmd = ["docker", "exec", container_name, "lncli", "--network=regtest"] + list(args)
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"lncli error: {result.stderr}")
    return json.loads(result.stdout) if result.stdout.strip() else {}


def mine_blocks(n: int, address: str = None):
    if not address:
        r = bitcoind_rpc("getnewaddress", [])
        address = r["result"]
    bitcoind_rpc("generatetoaddress", [n, address])
    print(f"⛏️  {n} blocs minés", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--user-id", type=int, required=True)
    parser.add_argument("--grpc-port", type=int, required=True)
    parser.add_argument("--container-name", required=True)
    args = parser.parse_args()

    print(f"💰 Financement du nœud {args.container_name}...", file=sys.stderr)

    # 1. Obtenir une adresse on-chain
    addr_result = lncli(args.container_name, "newaddress", "p2wkh")
    address = addr_result.get("address")
    if not address:
        print(json.dumps({"error": "Impossible d'obtenir une adresse"}))
        sys.exit(1)

    print(f"📬 Adresse: {address}", file=sys.stderr)

    # 2. Envoyer des fonds via faucet regtest
    send_result = bitcoind_rpc("sendtoaddress", [address, 0.01])
    if send_result.get("error"):
        print(f"⚠️  Faucet error: {send_result['error']}", file=sys.stderr)
    else:
        print(f"✅ 0.01 BTC envoyés (txid: {send_result.get('result', '')[:16]}...)", file=sys.stderr)

    # 3. Miner 1 bloc pour confirmer
    mine_blocks(1)
    time.sleep(3)

    # 4. Vérifier le solde
    balance = lncli(args.container_name, "walletbalance")
    print(f"💼 Solde confirmé: {balance.get('confirmed_balance', 0)} sats", file=sys.stderr)

    # 5. Ouvrir canal vers le marchand
    if not MERCHANT_PUBKEY:
        print("⚠️  MERCHANT_NODE_PUBKEY non configuré — canal non ouvert", file=sys.stderr)
        print(json.dumps({"funded": True, "channel_point": None, "local_balance": CHANNEL_CAPACITY}))
        return

    print(f"⚡ Ouverture canal → marchand ({MERCHANT_PUBKEY[:20]}...)...", file=sys.stderr)

    # Connecter les pairs
    try:
        lncli(args.container_name, "connect", f"{MERCHANT_PUBKEY}@{MERCHANT_HOST}:{MERCHANT_PORT}")
        time.sleep(2)
    except Exception as e:
        print(f"ℹ️  Connect peer: {e} (peut-être déjà connectés)", file=sys.stderr)

    # Ouvrir le canal
    try:
        chan_result = lncli(
            args.container_name, "openchannel",
            "--node_key", MERCHANT_PUBKEY,
            "--local_amt", str(CHANNEL_CAPACITY),
            "--push_amt", "0",
            "--private",
        )
        funding_txid = chan_result.get("funding_txid", "")
        output_index = chan_result.get("output_index", 0)
        channel_point = f"{funding_txid}:{output_index}"
        print(f"✅ Canal ouvert: {channel_point}", file=sys.stderr)

        # Miner 3 blocs pour confirmer
        mine_blocks(3)
        time.sleep(5)

        print(json.dumps({
            "funded": True,
            "channel_point": channel_point,
            "local_balance": CHANNEL_CAPACITY,
        }))
    except Exception as e:
        print(f"❌ OpenChannel: {e}", file=sys.stderr)
        print(json.dumps({"funded": True, "channel_point": None, "error": str(e)}))


if __name__ == "__main__":
    main()
