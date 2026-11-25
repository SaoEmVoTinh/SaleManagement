from decimal import Decimal
from typing import Tuple, List
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from app.models.sales import SalesOrder, SalesOrderItem, OrderStatus
from app.warehouse.models import FactSales


def validate_warehouse_quality(db: Session) -> Tuple[bool, str]:
    """
    Run automated data quality & reconciliation checks between OLTP and Data Warehouse.
    Returns (passed: bool, summary_notes: str).
    """
    notes: List[str] = []
    passed = True

    # 1. Row count reconciliation: Completed SalesOrderItems vs FactSales
    oltp_item_count = db.scalar(
        select(func.count(SalesOrderItem.id))
        .join(SalesOrder, SalesOrder.id == SalesOrderItem.order_id)
        .where(SalesOrder.status == OrderStatus.COMPLETED)
    ) or 0

    dw_sales_count = db.scalar(select(func.count(FactSales.sale_key))) or 0

    if oltp_item_count != dw_sales_count:
        passed = False
        notes.append(
            f"[FAIL] Row count mismatch: OLTP completed items={oltp_item_count}, DW FactSales={dw_sales_count}"
        )
    else:
        notes.append(f"[PASS] Row count reconciled: {dw_sales_count} sales items")

    # 2. Null FK check in FactSales
    null_product_keys = db.scalar(
        select(func.count(FactSales.sale_key)).where(FactSales.product_key == None)
    ) or 0
    if null_product_keys > 0:
        passed = False
        notes.append(f"[FAIL] Found {null_product_keys} FactSales rows with NULL product_key")
    else:
        notes.append("[PASS] Zero NULL product_keys in FactSales")

    # 3. Revenue reconciliation check
    oltp_qty = db.scalar(
        select(func.coalesce(func.sum(SalesOrderItem.quantity), 0))
        .join(SalesOrder, SalesOrder.id == SalesOrderItem.order_id)
        .where(SalesOrder.status == OrderStatus.COMPLETED)
    ) or 0

    dw_qty = db.scalar(
        select(func.coalesce(func.sum(FactSales.quantity), 0))
    ) or 0

    if int(oltp_qty) != int(dw_qty):
        passed = False
        notes.append(f"[FAIL] Total units mismatch: OLTP={oltp_qty}, DW={dw_qty}")
    else:
        notes.append(f"[PASS] Total units reconciled: {dw_qty} units")

    return passed, " | ".join(notes)
