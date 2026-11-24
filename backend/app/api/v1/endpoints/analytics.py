from typing import Any, List
from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session
import pandas as pd
import io

from app.api.deps import get_db, get_current_user
from app.crud.crud_analytics import crud_analytics
from app.models.auth import User
from app.models.sales import SalesOrder
from app.schemas.analytics import DashboardKPIs, TopSellingProduct

router = APIRouter()


@router.get("/dashboard", response_model=DashboardKPIs)
def get_dashboard_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Get high-level real-time retail KPIs for executive dashboard."""
    return crud_analytics.get_dashboard_kpis(db)


@router.get("/top-products", response_model=List[TopSellingProduct])
def get_top_products(
    db: Session = Depends(get_db),
    limit: int = Query(10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Get top selling products by units sold and gross margin."""
    return crud_analytics.get_top_selling_products(db, limit=limit)


@router.get("/export/sales-csv")
def export_sales_csv(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Export sales orders as a downloadable CSV dataset via Pandas."""
    orders = db.query(SalesOrder).all()
    rows = []
    for o in orders:
        rows.append({
            "order_number": o.order_number,
            "created_at": o.created_at.isoformat() if o.created_at else "",
            "status": o.status.value if o.status else "",
            "subtotal": float(o.subtotal),
            "discount_amount": float(o.discount_amount),
            "tax_amount": float(o.tax_amount),
            "total_amount": float(o.total_amount),
            "payment_method": o.payment_method.value if o.payment_method else ""
        })

    df = pd.DataFrame(rows)
    output = io.StringIO()
    df.to_csv(output, index=False)
    csv_content = output.getvalue()

    return PlainTextResponse(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=sales_export.csv"}
    )
