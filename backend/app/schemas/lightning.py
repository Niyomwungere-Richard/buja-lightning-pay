from pydantic import BaseModel
from typing import Optional


class NodeBalanceResponse(BaseModel):
    local_balance_sats: int
    remote_balance_sats: int
    local_balance_bif: int
    pending_open_balance: int = 0


class ChannelStatusResponse(BaseModel):
    has_channel: bool
    channel_active: bool
    local_balance_sats: int
    remote_balance_sats: int
    capacity_sats: int
    channel_point: Optional[str]
    status_message: str


class NodeInfoResponse(BaseModel):
    pubkey: str
    alias: str
    synced_to_chain: bool
    block_height: int
    num_active_channels: int
    node_status: str


class ZeusConnectResponse(BaseModel):
    qr_code_base64: str
    connection_string: str
    host: str
    port: int
    instructions: list[str]


class EnsureChannelResponse(BaseModel):
    ready: bool
    message: str
    local_balance_sats: int
    action_taken: str  # "already_existed" | "created_new" | "pending"
