from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class CartItem(BaseModel):
    product_id: int
    quantity: int


class CreateOrderRequest(BaseModel):
    items: List[CartItem]
    delivery_district: str
    delivery_address: Optional[str] = None


class OrderItemResponse(BaseModel):
    id: int
    product_id: int
    product_name: str = ""
    quantity: int
    unit_price_sats: int
    unit_price_bif: int

    class Config:
        from_attributes = True


class OrderResponse(BaseModel):
    id: int
    user_id: int
    total_sats: int
    total_bif: int
    status: str
    payment_request: Optional[str]
    payment_hash: Optional[str]
    delivery_district: Optional[str]
    delivery_address: Optional[str]
    items: List[OrderItemResponse] = []
    created_at: datetime
    paid_at: Optional[datetime]

    class Config:
        from_attributes = True


class InvoiceResponse(BaseModel):
    order_id: int
    payment_request: str
    payment_hash: str
    amount_sats: int
    amount_bif: int
    expires_at: datetime
    qr_code_base64: str   # image QR en base64 pour affichage direct
