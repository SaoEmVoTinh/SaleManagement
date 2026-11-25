from typing import Any, List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user, get_current_active_admin
from app.crud.crud_inventory import crud_inventory, crud_storage_location
from app.models.auth import User
from app.schemas.inventory import (
    InventoryResponse, StockAdjustmentRequest, StorageLocationResponse, StorageLocationCreate
)

router = APIRouter()


@router.get("/locations", response_model=List[StorageLocationResponse])
def get_locations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """List all active storage locations."""
    return crud_storage_location.get_multi(db)


@router.post("/locations", response_model=StorageLocationResponse, status_code=status.HTTP_201_CREATED)
def create_location(
    location_in: StorageLocationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Create a new storage location."""
    existing = crud_storage_location.get_by_code(db, code=location_in.code)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Location with code '{location_in.code}' already exists"
        )
    return crud_storage_location.create(db, obj_in=location_in)


@router.delete("/locations/{location_id}")
def delete_location(
    location_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_admin),
) -> Any:
    """Delete a storage location (Admin only)."""
    location = crud_storage_location.get(db, id=location_id)
    if not location:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Location not found"
        )
    loc_code = location.code
    try:
        crud_storage_location.remove(db, id=location_id)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete location referenced by inventory or orders",
        )
    return {"message": f"Location '{loc_code}' deleted"}


@router.get("/product/{product_id}", response_model=List[InventoryResponse])
def get_product_stock(
    product_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Get stock levels for a product across all locations."""
    return crud_inventory.get_by_product(db, product_id=product_id)


@router.post("/adjust", response_model=InventoryResponse)
def adjust_stock(
    adjustment: StockAdjustmentRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Manually adjust stock (receipt, damage write-off, count correction)."""
    try:
        return crud_inventory.adjust_stock(
            db, adjustment=adjustment, user_id=current_user.id
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)
        )


@router.get("/low-stock", response_model=List[InventoryResponse])
def get_low_stock_alerts(
    location_id: Optional[UUID] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """List inventory items that have reached or dropped below reorder point."""
    return crud_inventory.get_low_stock(db, location_id=location_id)
