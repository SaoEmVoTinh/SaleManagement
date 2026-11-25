from typing import List, Optional
from uuid import UUID
from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, Field, ConfigDict
from app.models.sales import OrderStatus, PaymentMethod, ReturnStatus
from app.schemas.inventory import ProductResponse


# ==============================================================================
# Sales Order Item Schemas
# ==============================================================================
class SalesOrderItemCreate(BaseModel):
    product_id: UUID
    quantity: int = Field(..., gt=0)
    unit_price: Decimal = Field(..., ge=0)
    discount_pct: Decimal = Field(default=Decimal("0.0000"), ge=0, le=1)
    tax_rate: Decimal = Field(default=Decimal("0.0000"), ge=0, le=1)


class SalesOrderItemResponse(BaseModel):
    id: UUID
    order_id: UUID
    product_id: UUID
    quantity: int
    unit_price: Decimal
    unit_cost: Decimal
    discount_pct: Decimal
    tax_rate: Decimal
    subtotal: Decimal
    product: Optional[ProductResponse] = None

    model_config = ConfigDict(from_attributes=True)


# ==============================================================================
# Sales Order Schemas
# ==============================================================================
class SalesOrderCreate(BaseModel):
    customer_id: Optional[UUID] = None
    customer_phone: Optional[str] = Field(None, max_length=50)
    location_id: Optional[UUID] = None  # Storage location where inventory is deducted
    payment_method: PaymentMethod = PaymentMethod.CASH
    payment_reference: Optional[str] = Field(None, max_length=100)
    notes: Optional[str] = Field(None, max_length=255)
    discount_amount: Decimal = Field(default=Decimal("0.00"), ge=0)
    items: List[SalesOrderItemCreate] = Field(..., min_length=1)


class CustomerBrief(BaseModel):
    id: UUID
    code: str
    full_name: str
    phone: Optional[str] = None
    tier: str

    model_config = ConfigDict(from_attributes=True)


class CashierBrief(BaseModel):
    id: UUID
    username: str
    full_name: str

    model_config = ConfigDict(from_attributes=True)


class LocationBrief(BaseModel):
    id: UUID
    code: str
    name: str

    model_config = ConfigDict(from_attributes=True)


class SalesOrderResponse(BaseModel):
    id: UUID
    order_number: str
    customer_id: Optional[UUID] = None
    cashier_id: UUID
    location_id: Optional[UUID] = None
    customer: Optional[CustomerBrief] = None
    cashier: Optional[CashierBrief] = None
    location: Optional[LocationBrief] = None
    status: OrderStatus
    subtotal: Decimal
    discount_amount: Decimal
    tax_amount: Decimal
    total_amount: Decimal
    payment_method: PaymentMethod
    payment_reference: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    items: List[SalesOrderItemResponse] = []

    model_config = ConfigDict(from_attributes=True)


# ==============================================================================
# Return Schemas
# ==============================================================================
class ReturnItemCreate(BaseModel):
    product_id: UUID
    quantity: int = Field(..., gt=0)
    restocked: bool = True


class ReturnCreate(BaseModel):
    original_order_id: UUID
    reason: str = Field(..., min_length=3, max_length=255)
    items: List[ReturnItemCreate] = Field(..., min_length=1)


class ReturnItemResponse(BaseModel):
    id: UUID
    return_id: UUID
    product_id: UUID
    quantity: int
    unit_price: Decimal
    restocked: bool

    model_config = ConfigDict(from_attributes=True)


class ReturnResponse(BaseModel):
    id: UUID
    return_number: str
    original_order_id: UUID
    customer_id: Optional[UUID] = None
    processed_by: UUID
    reason: str
    total_refund: Decimal
    status: ReturnStatus
    created_at: datetime
    items: List[ReturnItemResponse] = []

    model_config = ConfigDict(from_attributes=True)
