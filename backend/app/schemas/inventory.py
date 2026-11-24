from typing import List, Optional
from uuid import UUID
from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, Field, ConfigDict
from app.models.inventory import InvTransactionType


# ==============================================================================
# Category Schemas
# ==============================================================================
class CategoryBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    parent_id: Optional[UUID] = None
    description: Optional[str] = Field(None, max_length=255)
    is_active: bool = True


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    parent_id: Optional[UUID] = None
    description: Optional[str] = Field(None, max_length=255)
    is_active: Optional[bool] = None


class CategoryResponse(CategoryBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ==============================================================================
# Storage Location Schemas
# ==============================================================================
class StorageLocationBase(BaseModel):
    code: str = Field(..., min_length=1, max_length=32)
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=255)
    is_active: bool = True


class StorageLocationCreate(StorageLocationBase):
    pass


class StorageLocationResponse(StorageLocationBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ==============================================================================
# Product Schemas
# ==============================================================================
class ProductBase(BaseModel):
    sku: str = Field(..., min_length=1, max_length=64)
    barcode: Optional[str] = Field(None, max_length=64)
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    category_id: Optional[UUID] = None
    unit_of_measure: str = Field(default="unit", max_length=20)
    cost_price: Decimal = Field(default=Decimal("0.00"), ge=0)
    selling_price: Decimal = Field(default=Decimal("0.00"), ge=0)
    tax_rate: Decimal = Field(default=Decimal("0.0000"), ge=0, le=1)
    is_active: bool = True


class ProductCreate(ProductBase):
    initial_quantity: Optional[int] = Field(default=0, ge=0)
    initial_location_id: Optional[UUID] = None


class ProductUpdate(BaseModel):
    sku: Optional[str] = Field(None, min_length=1, max_length=64)
    barcode: Optional[str] = Field(None, max_length=64)
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    category_id: Optional[UUID] = None
    unit_of_measure: Optional[str] = Field(None, max_length=20)
    cost_price: Optional[Decimal] = Field(None, ge=0)
    selling_price: Optional[Decimal] = Field(None, ge=0)
    tax_rate: Optional[Decimal] = Field(None, ge=0, le=1)
    is_active: Optional[bool] = None


class ProductResponse(ProductBase):
    id: UUID
    category: Optional[CategoryResponse] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ==============================================================================
# Inventory & Stock Schemas
# ==============================================================================
class InventoryResponse(BaseModel):
    id: UUID
    product_id: UUID
    location_id: UUID
    quantity_on_hand: int
    quantity_reserved: int
    quantity_available: int
    reorder_point: int
    reorder_quantity: int
    last_counted_at: Optional[datetime] = None
    location: Optional[StorageLocationResponse] = None

    model_config = ConfigDict(from_attributes=True)


class StockAdjustmentRequest(BaseModel):
    product_id: UUID
    location_id: UUID
    adjustment_type: InvTransactionType  # e.g., ADJUSTMENT, WRITE_OFF, RECEIPT
    quantity_change: int  # Positive to add, negative to subtract
    reason: str = Field(..., min_length=3, max_length=255)
    reference_id: Optional[str] = None


class InventoryTransactionResponse(BaseModel):
    id: UUID
    product_id: UUID
    location_id: Optional[UUID] = None
    transaction_type: InvTransactionType
    quantity: int
    reference_id: Optional[str] = None
    reference_type: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
