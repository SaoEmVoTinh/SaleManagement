from typing import Any, List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import (
    get_db,
    get_current_active_admin,
    get_current_active_admin_or_store_manager,
    get_current_crm_staff,
)
from app.crud.crud_crm import crud_customer, crud_customer_interaction
from app.models.auth import User
from app.schemas.crm import (
    CustomerCreate, CustomerUpdate, CustomerResponse,
    CustomerInteractionCreate, CustomerInteractionResponse
)
from app.schemas.common import PaginatedResponse

router = APIRouter()


@router.get("", response_model=PaginatedResponse[CustomerResponse])
def get_customers(
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    search: str | None = Query(None, max_length=100),
    current_user: User = Depends(get_current_crm_staff),
) -> Any:
    """Search customers with pagination (Admin, Store Manager, Cashier)."""
    customers, total = crud_customer.search_multi(
        db, search=search, skip=skip, limit=limit
    )
    return {"items": customers, "total": total, "skip": skip, "limit": limit}


@router.post("", response_model=CustomerResponse, status_code=status.HTTP_201_CREATED)
def create_customer(
    customer_in: CustomerCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_crm_staff),
) -> Any:
    """Create a new customer profile (Admin, Store Manager, Cashier)."""
    existing_code = crud_customer.get_by_code(db, code=customer_in.code)
    if existing_code:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Customer with code '{customer_in.code}' already exists"
        )
    if customer_in.phone:
        existing_phone = crud_customer.get_by_phone(db, phone=customer_in.phone)
        if existing_phone:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Customer with phone '{customer_in.phone}' already exists"
            )
    return crud_customer.create(db, obj_in=customer_in)


@router.get("/lookup", response_model=CustomerResponse)
def lookup_customer_by_phone(
    phone: str = Query(..., min_length=3, max_length=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_crm_staff),
) -> Any:
    """Lookup active customer by phone number (exact or normalized)."""
    customer = crud_customer.get_by_phone_any(db, phone=phone)
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy khách hàng với số điện thoại '{phone}'",
        )
    return customer


@router.get("/{customer_id}", response_model=CustomerResponse)
def get_customer(
    customer_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_crm_staff),
) -> Any:
    """Get customer details by ID."""
    customer = crud_customer.get(db, id=customer_id)
    if not customer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found")
    return customer


@router.put("/{customer_id}", response_model=CustomerResponse)
def update_customer(
    customer_id: UUID,
    customer_in: CustomerUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_admin),
) -> Any:
    """Update customer details."""
    customer = crud_customer.get(db, id=customer_id)
    if not customer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found")
    return crud_customer.update(db, db_obj=customer, obj_in=customer_in)


@router.delete("/{customer_id}", response_model=CustomerResponse)
def delete_customer(
    customer_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_admin),
) -> Any:
    """Soft-delete a customer (Admin only)."""
    customer = crud_customer.get(db, id=customer_id)
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found"
        )
    return crud_customer.soft_delete(db, id=customer_id)


@router.get("/{customer_id}/interactions", response_model=List[CustomerInteractionResponse])
def get_interactions(
    customer_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_admin_or_store_manager),
) -> Any:
    """Get customer interactions / notes history."""
    return crud_customer_interaction.get_by_customer(db, customer_id=customer_id)


@router.post("/{customer_id}/interactions", response_model=CustomerInteractionResponse, status_code=status.HTTP_201_CREATED)
def add_interaction(
    customer_id: UUID,
    interaction_in: CustomerInteractionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_admin),
) -> Any:
    """Add a customer note or interaction."""
    customer = crud_customer.get(db, id=customer_id)
    if not customer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found")

    interaction_in.customer_id = customer_id
    db_obj = crud_customer_interaction.model(
        customer_id=customer_id,
        interaction_type=interaction_in.interaction_type,
        notes=interaction_in.notes,
        created_by=current_user.id
    )
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj
