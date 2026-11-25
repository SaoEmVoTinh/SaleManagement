from typing import Any, List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user, get_current_active_admin
from app.crud.crud_sales import crud_sales_order, crud_return
from app.models.auth import User
from app.schemas.sales import (
    SalesOrderCreate, SalesOrderResponse, ReturnCreate, ReturnResponse
)
from app.schemas.common import PaginatedResponse

router = APIRouter()


@router.get("/orders", response_model=PaginatedResponse[SalesOrderResponse])
def get_orders(
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    search: Optional[str] = Query(None, max_length=100),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Retrieve sales orders with customer/cashier/location details and search."""
    orders, total = crud_sales_order.search_orders(
        db, search=search, skip=skip, limit=limit
    )
    return {
        "items": orders,
        "total": total,
        "skip": skip,
        "limit": limit
    }


@router.post("/orders", response_model=SalesOrderResponse, status_code=status.HTTP_201_CREATED)
def create_sales_order(
    order_in: SalesOrderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Process POS checkout sale (atomically validates & deducts inventory stock)."""
    try:
        return crud_sales_order.create_order(
            db, order_in=order_in, cashier_id=current_user.id
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)
        )


@router.get("/orders/{order_id}", response_model=SalesOrderResponse)
def get_sales_order(
    order_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Get sales order details by ID."""
    order = crud_sales_order.get_with_details(db, id=order_id)
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Sales order not found"
        )
    return order


@router.delete("/orders/{order_id}")
def delete_sales_order(
    order_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_admin),
) -> Any:
    """Delete a sales order (Admin only)."""
    order = crud_sales_order.get_with_details(db, id=order_id)
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Sales order not found"
        )
    if order.returns:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete sales order that has return records",
        )
    order_number = order.order_number
    crud_sales_order.remove(db, id=order_id)
    return {"message": f"Sales order '{order_number}' deleted"}


@router.post("/returns", response_model=ReturnResponse, status_code=status.HTTP_201_CREATED)
def process_return(
    return_in: ReturnCreate,
    restock_location_id: Optional[UUID] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Process item returns and issue refunds."""
    try:
        return crud_return.create_return(
            db,
            return_in=return_in,
            processed_by=current_user.id,
            restock_location_id=restock_location_id
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)
        )
