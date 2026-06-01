from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class CategoryResponse(BaseModel):
    id: int
    name: str
    slug: str
    emoji: str

    class Config:
        from_attributes = True


class ProductResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    category_id: int
    category: Optional[CategoryResponse]
    price_bif: int
    price_sats: int
    stock: int
    image_url: Optional[str]
    is_available: bool
    origin_location: Optional[str]

    class Config:
        from_attributes = True


class ProductCreate(BaseModel):
    name: str
    description: Optional[str] = None
    category_id: int
    price_bif: int
    stock: int = 0
    image_url: Optional[str] = None
    origin_location: Optional[str] = None


class ProductUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    price_bif: Optional[int] = None
    stock: Optional[int] = None
    is_available: Optional[bool] = None
    image_url: Optional[str] = None
