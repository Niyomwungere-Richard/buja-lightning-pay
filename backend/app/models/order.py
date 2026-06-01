from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Enum as SAEnum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from app.db.session import Base


class OrderStatus(str, enum.Enum):
    PENDING = "PENDING"
    INVOICE_CREATED = "INVOICE_CREATED"
    PAID = "PAID"
    PREPARING = "PREPARING"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    total_sats = Column(Integer, nullable=False)
    total_bif = Column(Integer, nullable=False)

    status = Column(SAEnum(OrderStatus), default=OrderStatus.PENDING)

    # Lightning
    payment_request = Column(String, nullable=True)   # BOLT11 invoice string
    payment_hash = Column(String, nullable=True, index=True)  # identifiant unique

    # Livraison Bujumbura
    delivery_district = Column(String, nullable=True)
    delivery_address = Column(String, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    paid_at = Column(DateTime(timezone=True), nullable=True)
    delivered_at = Column(DateTime(timezone=True), nullable=True)

    # Relations
    user = relationship("User", back_populates="orders")
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    quantity = Column(Integer, default=1)
    unit_price_sats = Column(Integer, nullable=False)
    unit_price_bif = Column(Integer, nullable=False)

    order = relationship("Order", back_populates="items")
    product = relationship("Product", back_populates="order_items")
