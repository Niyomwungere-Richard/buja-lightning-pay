"""
Client LND gRPC.
Basé sur : https://github.com/heyolaniran/python-lnd-connect
Adapté pour Buja Lightning Pay avec support multi-nœuds.
"""
import grpc
import os
import codecs
import hashlib
from pathlib import Path
from typing import Optional, Generator
import threading

# Importer les stubs gRPC générés (inclus dans le repo python-lnd-connect)
# Si non disponibles, on utilise l'API REST de LND comme fallback
try:
    from app.lightning.proto import lightning_pb2 as ln
    from app.lightning.proto import lightning_pb2_grpc as lnrpc
    GRPC_AVAILABLE = True
except ImportError:
    GRPC_AVAILABLE = False
    print("⚠️  Stubs gRPC non trouvés - utilisation de l'API REST LND")

import httpx
import base64
import json


class LNDClient:
    """
    Client pour communiquer avec un nœud LND.
    Supporte gRPC (préféré) et REST (fallback).
    """

    def __init__(
        self,
        host: str,
        grpc_port: int,
        macaroon_hex: str,
        tls_cert_hex: str,
        alias: str = "unknown",
    ):
        self.host = host
        self.grpc_port = grpc_port
        self.macaroon_hex = macaroon_hex
        self.tls_cert_hex = tls_cert_hex
        self.alias = alias
        self._channel = None
        self._stub = None
        self._rest_client = None

    def _get_macaroon_metadata(self):
        return [("macaroon", self.macaroon_hex)]

    def _get_grpc_channel(self):
        if self._channel is None:
            cert_bytes = bytes.fromhex(self.tls_cert_hex)
            credentials = grpc.ssl_channel_credentials(root_certificates=cert_bytes)

            def metadata_callback(context, callback):
                callback([("macaroon", self.macaroon_hex)], None)

            auth_credentials = grpc.metadata_call_credentials(metadata_callback)
            combined = grpc.composite_channel_credentials(credentials, auth_credentials)
            self._channel = grpc.secure_channel(f"{self.host}:{self.grpc_port}", combined)
        return self._channel

    def _get_stub(self):
        if self._stub is None:
            channel = self._get_grpc_channel()
            self._stub = lnrpc.LightningStub(channel)
        return self._stub

    def _rest_headers(self):
        return {"Grpc-Metadata-macaroon": self.macaroon_hex}

    def _rest_url(self, path: str) -> str:
        return f"https://{self.host}:{self.grpc_port + 999}{path}"

    # ------------------------------------------------------------------ #
    #  MÉTHODES PRINCIPALES
    # ------------------------------------------------------------------ #

    def get_info(self) -> dict:
        """Infos générales du nœud."""
        if GRPC_AVAILABLE:
            try:
                stub = self._get_stub()
                resp = stub.GetInfo(ln.GetInfoRequest())
                return {
                    "identity_pubkey": resp.identity_pubkey,
                    "alias": resp.alias,
                    "synced_to_chain": resp.synced_to_chain,
                    "block_height": resp.block_height,
                    "num_active_channels": resp.num_active_channels,
                }
            except Exception as e:
                raise LNDConnectionError(f"GetInfo failed: {e}")
        else:
            return self._rest_get_info()

    def add_invoice(self, value_sats: int, memo: str = "", expiry: int = 3600) -> dict:
        """Crée une invoice sur ce nœud."""
        if GRPC_AVAILABLE:
            try:
                stub = self._get_stub()
                resp = stub.AddInvoice(ln.Invoice(
                    value=value_sats,
                    memo=memo,
                    expiry=expiry,
                ))
                return {
                    "payment_request": resp.payment_request,
                    "r_hash": resp.r_hash.hex(),
                    "add_index": resp.add_index,
                }
            except Exception as e:
                raise LNDConnectionError(f"AddInvoice failed: {e}")
        else:
            return self._rest_add_invoice(value_sats, memo, expiry)

    def send_payment_sync(self, payment_request: str) -> dict:
        """Envoie un paiement (synchrone)."""
        if GRPC_AVAILABLE:
            try:
                stub = self._get_stub()
                resp = stub.SendPaymentSync(ln.SendRequest(
                    payment_request=payment_request,
                ))
                if resp.payment_error:
                    raise LNDPaymentError(resp.payment_error)
                return {
                    "payment_preimage": resp.payment_preimage.hex(),
                    "payment_hash": resp.payment_hash.hex(),
                    "payment_route": {
                        "total_amt": resp.payment_route.total_amt if resp.payment_route else 0,
                    }
                }
            except LNDPaymentError:
                raise
            except Exception as e:
                raise LNDConnectionError(f"SendPayment failed: {e}")
        else:
            return self._rest_send_payment(payment_request)

    def list_channels(self) -> list:
        """Liste les canaux ouverts."""
        if GRPC_AVAILABLE:
            try:
                stub = self._get_stub()
                resp = stub.ListChannels(ln.ListChannelsRequest())
                return [
                    {
                        "active": ch.active,
                        "remote_pubkey": ch.remote_pubkey,
                        "channel_point": ch.channel_point,
                        "local_balance": ch.local_balance,
                        "remote_balance": ch.remote_balance,
                        "capacity": ch.capacity,
                    }
                    for ch in resp.channels
                ]
            except Exception as e:
                raise LNDConnectionError(f"ListChannels failed: {e}")
        else:
            return self._rest_list_channels()

    def open_channel_sync(
        self,
        node_pubkey_hex: str,
        local_funding_amount: int,
        push_sat: int = 0,
        private: bool = True,
    ) -> dict:
        """Ouvre un canal (synchrone - attend la confirmation)."""
        if GRPC_AVAILABLE:
            try:
                stub = self._get_stub()
                resp = stub.OpenChannelSync(ln.OpenChannelRequest(
                    node_pubkey=bytes.fromhex(node_pubkey_hex),
                    local_funding_amount=local_funding_amount,
                    push_sat=push_sat,
                    private=private,
                    min_htlc_msat=1000,
                ))
                txid = resp.funding_txid_bytes[::-1].hex()
                output_index = resp.output_index
                return {
                    "channel_point": f"{txid}:{output_index}",
                    "funding_txid": txid,
                    "output_index": output_index,
                }
            except Exception as e:
                raise LNDConnectionError(f"OpenChannel failed: {e}")
        else:
            return self._rest_open_channel(node_pubkey_hex, local_funding_amount, push_sat, private)

    def wallet_balance(self) -> dict:
        """Solde on-chain."""
        if GRPC_AVAILABLE:
            try:
                stub = self._get_stub()
                resp = stub.WalletBalance(ln.WalletBalanceRequest())
                return {
                    "total_balance": resp.total_balance,
                    "confirmed_balance": resp.confirmed_balance,
                    "unconfirmed_balance": resp.unconfirmed_balance,
                }
            except Exception as e:
                raise LNDConnectionError(f"WalletBalance failed: {e}")
        else:
            return self._rest_wallet_balance()

    def new_address(self) -> str:
        """Génère une nouvelle adresse on-chain pour recevoir des fonds."""
        if GRPC_AVAILABLE:
            try:
                stub = self._get_stub()
                resp = stub.NewAddress(ln.NewAddressRequest(type=0))  # P2WKH
                return resp.address
            except Exception as e:
                raise LNDConnectionError(f"NewAddress failed: {e}")
        else:
            return self._rest_new_address()

    def lookup_invoice(self, payment_hash_hex: str) -> dict:
        """Vérifie le statut d'une invoice par son payment hash."""
        if GRPC_AVAILABLE:
            try:
                stub = self._get_stub()
                r_hash = bytes.fromhex(payment_hash_hex)
                resp = stub.LookupInvoice(ln.PaymentHash(r_hash=r_hash))
                return {
                    "settled": resp.settled,
                    "settle_date": resp.settle_date,
                    "value": resp.value,
                    "memo": resp.memo,
                }
            except Exception as e:
                raise LNDConnectionError(f"LookupInvoice failed: {e}")
        else:
            return self._rest_lookup_invoice(payment_hash_hex)

    def subscribe_invoices(self):
        """
        Stream gRPC pour surveiller les invoices réglées.
        Yielde chaque invoice confirmée.
        """
        if GRPC_AVAILABLE:
            stub = self._get_stub()
            for invoice in stub.SubscribeInvoices(ln.InvoiceSubscription()):
                if invoice.settled:
                    yield {
                        "payment_hash": invoice.r_hash.hex(),
                        "value": invoice.value,
                        "memo": invoice.memo,
                        "settled": True,
                        "settle_date": invoice.settle_date,
                    }
        else:
            raise NotImplementedError("SubscribeInvoices requires gRPC")

    # ------------------------------------------------------------------ #
    #  FALLBACK REST (quand gRPC pas disponible)
    # ------------------------------------------------------------------ #

    def _get_rest_client(self) -> httpx.Client:
        if self._rest_client is None:
            cert_bytes = bytes.fromhex(self.tls_cert_hex)
            # En dev regtest, on désactive la vérification TLS
            self._rest_client = httpx.Client(verify=False)
        return self._rest_client

    def _rest_get(self, path: str) -> dict:
        client = self._get_rest_client()
        url = f"https://{self.host}:{self.grpc_port + 999}{path}"
        r = client.get(url, headers=self._rest_headers())
        r.raise_for_status()
        return r.json()

    def _rest_post(self, path: str, data: dict) -> dict:
        client = self._get_rest_client()
        url = f"https://{self.host}:{self.grpc_port + 999}{path}"
        r = client.post(url, json=data, headers=self._rest_headers())
        r.raise_for_status()
        return r.json()

    def _rest_get_info(self) -> dict:
        data = self._rest_get("/v1/getinfo")
        return {
            "identity_pubkey": data.get("identity_pubkey", ""),
            "alias": data.get("alias", ""),
            "synced_to_chain": data.get("synced_to_chain", False),
            "block_height": data.get("block_height", 0),
            "num_active_channels": data.get("num_active_channels", 0),
        }

    def _rest_add_invoice(self, value_sats: int, memo: str, expiry: int) -> dict:
        data = self._rest_post("/v1/invoices", {
            "value": str(value_sats),
            "memo": memo,
            "expiry": str(expiry),
        })
        return {
            "payment_request": data.get("payment_request", ""),
            "r_hash": base64.b64decode(data.get("r_hash", "")).hex(),
            "add_index": data.get("add_index", 0),
        }

    def _rest_list_channels(self) -> list:
        data = self._rest_get("/v1/channels")
        channels = []
        for ch in data.get("channels", []):
            channels.append({
                "active": ch.get("active", False),
                "remote_pubkey": ch.get("remote_pubkey", ""),
                "channel_point": ch.get("channel_point", ""),
                "local_balance": int(ch.get("local_balance", 0)),
                "remote_balance": int(ch.get("remote_balance", 0)),
                "capacity": int(ch.get("capacity", 0)),
            })
        return channels

    def _rest_wallet_balance(self) -> dict:
        data = self._rest_get("/v1/balance/blockchain")
        return {
            "total_balance": int(data.get("total_balance", 0)),
            "confirmed_balance": int(data.get("confirmed_balance", 0)),
            "unconfirmed_balance": int(data.get("unconfirmed_balance", 0)),
        }

    def _rest_new_address(self) -> str:
        data = self._rest_post("/v1/newaddress", {"type": "WITNESS_PUBKEY_HASH"})
        return data.get("address", "")

    def _rest_send_payment(self, payment_request: str) -> dict:
        data = self._rest_post("/v1/channels/transactions", {
            "payment_request": payment_request,
        })
        if data.get("payment_error"):
            raise LNDPaymentError(data["payment_error"])
        return {
            "payment_preimage": data.get("payment_preimage", ""),
            "payment_hash": data.get("payment_hash", ""),
        }

    def _rest_open_channel(self, pubkey: str, amount: int, push: int, private: bool) -> dict:
        data = self._rest_post("/v1/channels", {
            "node_pubkey_string": pubkey,
            "local_funding_amount": str(amount),
            "push_sat": str(push),
            "private": private,
        })
        return {
            "channel_point": f"{data.get('funding_txid_str', '')}:{data.get('output_index', 0)}",
        }

    def _rest_lookup_invoice(self, payment_hash_hex: str) -> dict:
        data = self._rest_get(f"/v1/invoice/{payment_hash_hex}")
        return {
            "settled": data.get("settled", False),
            "value": int(data.get("value", 0)),
            "memo": data.get("memo", ""),
        }

    def close(self):
        if self._channel:
            self._channel.close()
        if self._rest_client:
            self._rest_client.close()


class LNDConnectionError(Exception):
    pass


class LNDPaymentError(Exception):
    pass
