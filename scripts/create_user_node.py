#!/usr/bin/env python3
"""
Script de création d'un nœud LND utilisateur dans Polar (regtest).
Appelé automatiquement lors de l'activation d'un compte.

Usage:
  python create_user_node.py --container-name polar-buja-user-1 --grpc-port 10101 --user-id 1 --output json
"""
import argparse
import json
import subprocess
import time
import sys
import os
import base64
from pathlib import Path


def run_cmd(cmd: list, check=True) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, check=check)


def wait_for_lnd(container_name: str, max_retries: int = 30) -> bool:
    """Attend que le nœud LND soit opérationnel."""
    print(f"⏳ Attente du nœud {container_name}...", file=sys.stderr)
    for i in range(max_retries):
        try:
            result = run_cmd([
                "docker", "exec", container_name,
                "lncli", "--network=regtest", "getinfo"
            ], check=False)
            if result.returncode == 0:
                print(f"✅ Nœud {container_name} opérationnel après {i+1}s", file=sys.stderr)
                return True
        except Exception:
            pass
        time.sleep(1)
    return False


def get_node_pubkey(container_name: str) -> str:
    """Récupère la pubkey du nœud."""
    result = run_cmd([
        "docker", "exec", container_name,
        "lncli", "--network=regtest", "getinfo"
    ])
    info = json.loads(result.stdout)
    return info["identity_pubkey"]


def extract_macaroon(container_name: str) -> str:
    """Extrait le macaroon admin depuis le conteneur Docker."""
    result = run_cmd([
        "docker", "exec", container_name,
        "xxd", "-p", "-c", "10000",
        "/root/.lnd/data/chain/bitcoin/regtest/admin.macaroon"
    ])
    return result.stdout.strip().replace("\n", "")


def extract_tls_cert(container_name: str) -> str:
    """Extrait le certificat TLS en hex."""
    result = run_cmd([
        "docker", "exec", container_name,
        "xxd", "-p", "-c", "10000",
        "/root/.lnd/tls.cert"
    ])
    return result.stdout.strip().replace("\n", "")


def create_lnd_container(container_name: str, grpc_port: int, rest_port: int, network_name: str) -> bool:
    """Lance un nouveau conteneur LND."""
    lnd_image = os.getenv("LND_DOCKER_IMAGE", "polarlightning/lnd:0.17.0-beta")
    bitcoind_host = os.getenv("BITCOIND_CONTAINER_NAME", "polar-n-backend-1")
    rpc_user = os.getenv("BITCOIND_RPC_USER", "polaruser")
    rpc_pass = os.getenv("BITCOIND_RPC_PASS", "polarpass")

    cmd = [
        "docker", "run", "-d",
        "--name", container_name,
        "--network", network_name,
        "-p", f"{grpc_port}:10009",
        "-p", f"{rest_port}:8080",
        lnd_image,
        "--bitcoin.active",
        "--bitcoin.regtest",
        "--bitcoin.node=bitcoind",
        f"--bitcoind.rpchost={bitcoind_host}",
        f"--bitcoind.rpcuser={rpc_user}",
        f"--bitcoind.rpcpass={rpc_pass}",
        f"--bitcoind.zmqpubrawblock=tcp://{bitcoind_host}:28334",
        f"--bitcoind.zmqpubrawtx=tcp://{bitcoind_host}:28335",
        "--noseedbackup",
        "--norest=false",
        "--tlsextradomain=localhost",
        f"--alias={container_name}",
        "--accept-keysend",
        "--protocol.wumbo-channels",
    ]

    result = run_cmd(cmd, check=False)
    if result.returncode != 0:
        print(f"❌ docker run échoué: {result.stderr}", file=sys.stderr)
        return False

    print(f"✅ Conteneur {container_name} lancé", file=sys.stderr)
    return True


def get_docker_network() -> str:
    """Trouve le réseau Docker de Polar."""
    result = run_cmd(["docker", "network", "ls", "--format", "{{.Name}}"], check=False)
    networks = result.stdout.strip().split("\n")
    for net in networks:
        if "polar" in net.lower():
            return net
    return "bridge"


def main():
    parser = argparse.ArgumentParser(description="Crée un nœud LND dans Polar")
    parser.add_argument("--container-name", required=True)
    parser.add_argument("--grpc-port", type=int, required=True)
    parser.add_argument("--user-id", type=int, required=True)
    parser.add_argument("--output", choices=["json", "text"], default="json")
    args = parser.parse_args()

    rest_port = args.grpc_port + 1000

    # Vérifier si Docker est disponible
    docker_check = run_cmd(["docker", "info"], check=False)
    if docker_check.returncode != 0:
        print(json.dumps({"error": "Docker non disponible"}))
        sys.exit(1)

    # Vérifier si le conteneur existe déjà
    existing = run_cmd(["docker", "ps", "-a", "--filter", f"name={args.container_name}", "--format", "{{.Names}}"], check=False)
    if args.container_name in existing.stdout:
        print(f"ℹ️  Conteneur {args.container_name} existe déjà", file=sys.stderr)
    else:
        # Trouver le réseau Polar
        network = get_docker_network()
        print(f"📡 Réseau Docker: {network}", file=sys.stderr)

        # Créer le conteneur
        if not create_lnd_container(args.container_name, args.grpc_port, rest_port, network):
            print(json.dumps({"error": f"Impossible de créer {args.container_name}"}))
            sys.exit(1)

    # Attendre que le nœud soit prêt
    if not wait_for_lnd(args.container_name):
        print(json.dumps({"error": "Timeout: nœud LND non opérationnel après 30s"}))
        sys.exit(1)

    # Extraire les credentials
    try:
        pubkey = get_node_pubkey(args.container_name)
        macaroon_hex = extract_macaroon(args.container_name)
        tls_cert_hex = extract_tls_cert(args.container_name)
    except Exception as e:
        print(json.dumps({"error": f"Extraction credentials: {e}"}))
        sys.exit(1)

    result = {
        "pubkey": pubkey,
        "macaroon_hex": macaroon_hex,
        "tls_cert_hex": tls_cert_hex,
        "host": "127.0.0.1",
        "grpc_port": args.grpc_port,
        "rest_port": rest_port,
        "container_name": args.container_name,
    }

    if args.output == "json":
        print(json.dumps(result))
    else:
        for k, v in result.items():
            print(f"{k}: {v[:40] if len(str(v)) > 40 else v}")


if __name__ == "__main__":
    main()
