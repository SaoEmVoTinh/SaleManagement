from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.api.deps import get_db, get_current_user
from app.models.auth import User
from app.warehouse.models import (
    MartDailySalesSummary,
    MartProductPerformance,
    MartCustomerLTV,
    ETLPipelineRun,
)
from app.warehouse.pipeline import run_full_etl

router = APIRouter()


@router.post("/etl/run", status_code=status.HTTP_200_OK)
def trigger_etl_pipeline(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Trigger the full ELT pipeline (OLTP -> Star Schema -> Data Marts + Quality Check)."""
    try:
        run = run_full_etl(db)
        return {
            "run_id": str(run.run_id),
            "pipeline_name": run.pipeline_name,
            "status": run.status,
            "rows_processed": run.rows_processed,
            "quality_check_passed": run.quality_check_passed,
            "quality_notes": run.quality_notes,
            "started_at": run.started_at,
            "completed_at": run.completed_at,
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"ETL pipeline execution failed: {str(e)}"
        )


@router.get("/etl/history")
def get_etl_history(
    db: Session = Depends(get_db),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
) -> Any:
    """View execution history and data quality audit logs of the ETL pipeline."""
    runs = list(
        db.scalars(
            select(ETLPipelineRun).order_by(ETLPipelineRun.started_at.desc()).limit(limit)
        ).all()
    )
    return [
        {
            "run_id": str(r.run_id),
            "pipeline_name": r.pipeline_name,
            "status": r.status,
            "rows_processed": r.rows_processed,
            "quality_check_passed": r.quality_check_passed,
            "quality_notes": r.quality_notes,
            "started_at": r.started_at,
            "completed_at": r.completed_at,
            "error_message": r.error_message,
        }
        for r in runs
    ]


@router.get("/marts/daily-sales")
def get_mart_daily_sales(
    db: Session = Depends(get_db),
    limit: int = Query(30, ge=1, le=365),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Query pre-aggregated daily sales summary from the Data Warehouse mart."""
    rows = list(
        db.scalars(
            select(MartDailySalesSummary)
            .order_by(MartDailySalesSummary.sale_date.desc())
            .limit(limit)
        ).all()
    )
    return [
        {
            "date_key": r.date_key,
            "sale_date": r.sale_date.isoformat(),
            "total_orders": r.total_orders,
            "total_units_sold": r.total_units_sold,
            "total_revenue": float(r.total_revenue),
            "total_cost": float(r.total_cost),
            "total_gross_profit": float(r.total_gross_profit),
            "avg_order_value": float(r.avg_order_value),
        }
        for r in rows
    ]


@router.get("/marts/product-performance")
def get_mart_product_performance(
    db: Session = Depends(get_db),
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Query pre-aggregated product profitability & performance mart."""
    rows = list(
        db.scalars(
            select(MartProductPerformance)
            .order_by(MartProductPerformance.total_revenue.desc())
            .limit(limit)
        ).all()
    )
    return [
        {
            "product_id": str(r.product_id),
            "sku": r.sku,
            "product_name": r.product_name,
            "category_name": r.category_name,
            "total_sold_qty": r.total_sold_qty,
            "total_revenue": float(r.total_revenue),
            "total_cost": float(r.total_cost),
            "total_gross_profit": float(r.total_gross_profit),
            "gross_margin_pct": float(r.gross_margin_pct),
        }
        for r in rows
    ]


@router.get("/marts/customer-ltv")
def get_mart_customer_ltv(
    db: Session = Depends(get_db),
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Query pre-aggregated Customer Lifetime Value & RFM Recency mart."""
    rows = list(
        db.scalars(
            select(MartCustomerLTV)
            .order_by(MartCustomerLTV.total_spend.desc())
            .limit(limit)
        ).all()
    )
    return [
        {
            "customer_id": str(r.customer_id),
            "code": r.code,
            "full_name": r.full_name,
            "tier": r.tier,
            "total_orders": r.total_orders,
            "total_spend": float(r.total_spend),
            "avg_order_value": float(r.avg_order_value),
            "last_purchase_date": r.last_purchase_date.isoformat() if r.last_purchase_date else None,
            "rfm_recency_days": r.rfm_recency_days,
        }
        for r in rows
    ]
