from typing import List, Optional
from uuid import UUID
from datetime import datetime, date
from decimal import Decimal
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from app.models.purchasing import POStatus
from app.schemas.inventory import ProductResponse


# ==============================================================================
# Supplier Schemas
# ==============================================================================
class SupplierBase(BaseModel):
    code: str = Field(..., min_length=2, max_length=32)
    name: str = Field(..., min_length=2, max_length=200)
    contact_person: Optional[str] = Field(None, max_length=100)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=50)
    address: Optional[str] = Field(None, max_length=255)
    payment_terms: str = Field(default="NET30", max_length=50)
    is_active: bool = True


class SupplierCreate(SupplierBase):
    pass


class SupplierUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=200)
    contact_person: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    payment_terms: Optional[str] = None
    is_active: Optional[bool] = None


class SupplierResponse(SupplierBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ==============================================================================
# Purchase Order Schemas
# ==============================================================================
class PurchaseOrderItemCreate(BaseModel):
    product_id: UUID
    quantity_ordered: int = Field(..., gt=0)
    unit_cost: Decimal = Field(..., ge=0)


class PurchaseOrderItemResponse(BaseModel):
    id: UUID
    po_id: UUID
    product_id: UUID
    quantity_ordered: int
    quantity_received: int
    unit_cost: Decimal
    subtotal: Decimal
    product: Optional[ProductResponse] = None

    model_config = ConfigDict(from_attributes=True)


class PurchaseOrderCreate(BaseModel):
    supplier_id: UUID
    order_date: Optional[date] = None
    expected_date: Optional[date] = None
    notes: Optional[str] = None
    items: List[PurchaseOrderItemCreate] = Field(..., min_length=1)


class PurchaseOrderResponse(BaseModel):
    id: UUID
    po_number: str
    supplier_id: UUID
    status: POStatus
    order_date: date
    expected_date: Optional[date] = None
    received_date: Optional[date] = None
    total_amount: Decimal
    notes: Optional[str] = None
    created_by: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime
    supplier: Optional[SupplierResponse] = None
    items: List[PurchaseOrderItemResponse] = []

    model_config = ConfigDict(from_attributes=True)


class POReceiveRequest(BaseModel):
    location_id: UUID  # Storage location where received goods will be added
    received_items: List[dict] = Field(
        ..., description="List of {'product_id': UUID, 'quantity_received': int}"
    )
