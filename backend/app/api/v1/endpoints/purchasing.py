from typing import Any, List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user, get_current_active_admin
from app.crud.crud_purchasing import crud_supplier, crud_purchase_order
from app.models.auth import User
from app.schemas.purchasing import (
    SupplierCreate, SupplierUpdate, SupplierResponse,
    PurchaseOrderCreate, PurchaseOrderResponse, POReceiveRequest
)
from app.schemas.common import PaginatedResponse

router = APIRouter()


# ==============================================================================
# Suppliers
# ==============================================================================
@router.get("/suppliers", response_model=PaginatedResponse[SupplierResponse])
def get_suppliers(
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
) -> Any:
    """List suppliers with pagination."""
    suppliers = crud_supplier.get_multi(db, skip=skip, limit=limit)
    total = crud_supplier.count(db)
    return {"items": suppliers, "total": total, "skip": skip, "limit": limit}


@router.post("/suppliers", response_model=SupplierResponse, status_code=status.HTTP_201_CREATED)
def create_supplier(
    supplier_in: SupplierCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Create a new supplier."""
    existing = crud_supplier.get_by_code(db, code=supplier_in.code)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Supplier with code '{supplier_in.code}' already exists"
        )
    return crud_supplier.create(db, obj_in=supplier_in)


@router.delete("/suppliers/{supplier_id}", response_model=SupplierResponse)
def delete_supplier(
    supplier_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_admin),
) -> Any:
    """Soft-delete a supplier (Admin only)."""
    supplier = crud_supplier.get(db, id=supplier_id)
    if not supplier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Supplier not found"
        )
    return crud_supplier.soft_delete(db, id=supplier_id)


# ==============================================================================
# Purchase Orders
# ==============================================================================
@router.get("/orders", response_model=PaginatedResponse[PurchaseOrderResponse])
def get_purchase_orders(
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
) -> Any:
    """List purchase orders."""
    pos = crud_purchase_order.get_multi(db, skip=skip, limit=limit)
    total = crud_purchase_order.count(db)
    return {"items": pos, "total": total, "skip": skip, "limit": limit}


@router.post("/orders", response_model=PurchaseOrderResponse, status_code=status.HTTP_201_CREATED)
def create_purchase_order(
    po_in: PurchaseOrderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Create a new purchase order."""
    try:
        return crud_purchase_order.create_po(
            db, po_in=po_in, created_by=current_user.id
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/orders/{po_id}/receive", response_model=PurchaseOrderResponse)
def receive_purchase_order(
    po_id: UUID,
    receive_in: POReceiveRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Receive inventory goods for a purchase order (adds to inventory and logs receipt)."""
    try:
        return crud_purchase_order.receive_stock(
            db,
            po_id=po_id,
            location_id=receive_in.location_id,
            received_items=receive_in.received_items,
            received_by=current_user.id
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.delete("/orders/{po_id}")
def delete_purchase_order(
    po_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_admin),
) -> Any:
    """Delete a purchase order (Admin only)."""
    po = crud_purchase_order.get(db, id=po_id)
    if not po:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Purchase order not found"
        )
    po_number = po.po_number
    crud_purchase_order.remove(db, id=po_id)
    return {"message": f"Purchase order '{po_number}' deleted"}
