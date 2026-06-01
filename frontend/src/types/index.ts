// ============================================================
// TYPES PARTAGÉS — Buja Lightning Pay
// ============================================================

export interface User {
  id: number
  email: string
  full_name?: string
  is_active: boolean
  role: 'CLIENT' | 'ADMIN'
  created_at: string
  has_node: boolean
  node_status?: NodeStatus | null
}

export type NodeStatus = 'CREATING' | 'FUNDING' | 'OPENING_CHANNEL' | 'READY' | 'ERROR' | 'NOT_CREATED'

export interface Category {
  id: number
  name: string
  slug: string
  emoji: string
}

export interface Product {
  id: number
  name: string
  description?: string
  category?: Category
  category_id: number
  price_bif: number
  price_sats: number
  stock: number
  image_url?: string
  is_available: boolean
  origin_location?: string
}

export interface CartItem {
  product: Product
  quantity: number
}

export interface OrderItem {
  id: number
  product_id: number
  product_name: string
  quantity: number
  unit_price_sats: number
  unit_price_bif: number
}

export type OrderStatus = 'PENDING' | 'INVOICE_CREATED' | 'PAID' | 'PREPARING' | 'DELIVERED' | 'CANCELLED'

export interface Order {
  id: number
  user_id: number
  total_sats: number
  total_bif: number
  status: OrderStatus
  payment_request?: string
  payment_hash?: string
  delivery_district?: string
  delivery_address?: string
  items: OrderItem[]
  created_at: string
  paid_at?: string
}

export interface InvoiceData {
  order_id: number
  payment_request: string
  payment_hash: string
  amount_sats: number
  amount_bif: number
  expires_at: string
  qr_code_base64: string
}

export interface ChannelStatus {
  has_channel: boolean
  channel_active: boolean
  local_balance_sats: number
  remote_balance_sats: number
  capacity_sats: number
  channel_point?: string
  status_message: string
}

export interface NodeBalance {
  local_balance_sats: number
  remote_balance_sats: number
  local_balance_bif: number
  pending_open_balance: number
}

export interface NodeInfo {
  status: NodeStatus
  alias?: string
  pubkey?: string
  host?: string
  grpc_port?: number
  channel_point?: string
  local_balance_sats: number
  error_message?: string
}

export interface ZeusConnect {
  qr_code_base64: string
  connection_string: string
  host: string
  port: number
  instructions: string[]
}

export interface ExchangeRate {
  btc_bif_rate: number
  sats_per_bif: number
  bif_per_sat: number
}

// WebSocket message types
export interface WsNodeProvision {
  type: 'node_provision'
  phase: NodeStatus
  message: string
  progress: number
}

export interface WsPaymentConfirmed {
  type: 'payment_confirmed'
  payment_hash: string
  amount_sats: number
  order_id: number
  message: string
}

export interface WsChannelUpdate {
  type: 'channel_update'
  status: string
  message: string
  local_balance_sats?: number
}

export type WsMessage = WsNodeProvision | WsPaymentConfirmed | WsChannelUpdate | { type: 'ping' }
