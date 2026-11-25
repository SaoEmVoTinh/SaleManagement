from typing import List, Optional
from uuid import UUID
from datetime import datetime, date
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from app.models.crm import CustomerTier, InteractionType


# ==============================================================================
# Customer Schemas
# ==============================================================================
class CustomerBase(BaseModel):
    code: str = Field(..., min_length=2, max_length=32)
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=50)
    address: Optional[str] = Field(None, max_length=255)
    date_of_birth: Optional[date] = None
    tier: CustomerTier = CustomerTier.BRONZE
    loyalty_points: int = Field(default=0, ge=0)
    marketing_consent: bool = False
    data_processing_consent: bool = False
    notes: Optional[str] = None
    is_active: bool = True


class CustomerCreate(CustomerBase):
    pass


class CustomerUpdate(BaseModel):
    first_name: Optional[str] = Field(None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, min_length=1, max_length=100)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=50)
    address: Optional[str] = None
    tier: Optional[CustomerTier] = None
    loyalty_points: Optional[int] = Field(None, ge=0)
    marketing_consent: Optional[bool] = None
    data_processing_consent: Optional[bool] = None
    notes: Optional[str] = None
    is_active: Optional[bool] = None


class CustomerResponse(CustomerBase):
    id: UUID
    full_name: str
    phone_normalized: Optional[str] = None
    consent_updated_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ==============================================================================
# Customer Interaction Schemas
# ==============================================================================
class CustomerInteractionCreate(BaseModel):
    customer_id: UUID
    interaction_type: InteractionType = InteractionType.NOTE
    notes: str = Field(..., min_length=1)


class CustomerInteractionResponse(BaseModel):
    id: UUID
    customer_id: UUID
    interaction_type: InteractionType
    notes: str
    created_by: Optional[UUID] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
