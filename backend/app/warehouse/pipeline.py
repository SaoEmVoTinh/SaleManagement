import logging
from datetime import datetime, date, timedelta, timezone
from decimal import Decimal
from typing import Dict, Any
import pandas as pd
from sqlalchemy.orm import Session
from sqlalchemy import select, delete

from app.models.inventory import Product, Category, Inventory, StorageLocation
from app.models.crm import Customer
from app.models.sales import SalesOrder, SalesOrderItem, OrderStatus
from app.warehouse.models import (
    DimDate, DimProduct, DimCustomer,
    FactSales, FactInventorySnapshot,
    MartDailySalesSummary, MartProductPerformance, MartCustomerLTV,
    ETLPipelineRun
)
from app.warehouse.quality import validate_warehouse_quality

logger = logging.getLogger("retail_warehouse")


def _to_date_key(d: date) -> int:
    return int(d.strftime("%Y%m%d"))


def populate_dim_date(db: Session, start_date: date, end_date: date) -> int:
    """Idempotently populate DimDate for the given date range."""
    existing_keys = set(db.scalars(select(DimDate.date_key)).all())
    added = 0
    curr = start_date
    while curr <= end_date:
        key = _to_date_key(curr)
        if key not in existing_keys:
            dim = DimDate(
                date_key=key,
                full_date=curr,
                year=curr.year,
                quarter=(curr.month - 1) // 3 + 1,
                month=curr.month,
                week=curr.isocalendar()[1],
                day_of_week=curr.weekday(),
                is_weekend=curr.weekday() >= 5,
            )
            db.add(dim)
            added += 1
        curr += timedelta(days=1)
    db.flush()
    return added


def sync_dim_product(db: Session) -> int:
    """Sync DimProduct from operational products using SCD Type 2."""
    now = datetime.now(timezone.utc)
    products = list(db.scalars(select(Product)).all())
    cat_map = {c.id: c.name for c in db.scalars(select(Category)).all()}

    synced = 0
    for prod in products:
        cat_name = cat_map.get(prod.category_id)
        current_dim = db.scalars(
            select(DimProduct).where(
                DimProduct.product_id == prod.id,
                DimProduct.is_current == True
            )
        ).first()

        if current_dim:
            # Check if tracked attributes changed (SCD Type 2 trigger)
            if (
                current_dim.name != prod.name
                or current_dim.sku != prod.sku
                or current_dim.category_name != cat_name
                or current_dim.unit_of_measure != prod.unit_of_measure
            ):
                current_dim.is_current = False
                current_dim.effective_to = now
                new_dim = DimProduct(
                    product_id=prod.id,
                    sku=prod.sku,
                    name=prod.name,
                    category_name=cat_name,
                    unit_of_measure=prod.unit_of_measure,
                    effective_from=now,
                    is_current=True,
                )
                db.add(new_dim)
                synced += 1
        else:
            new_dim = DimProduct(
                product_id=prod.id,
                sku=prod.sku,
                name=prod.name,
                category_name=cat_name,
                unit_of_measure=prod.unit_of_measure,
                effective_from=now,
                is_current=True,
            )
            db.add(new_dim)
            synced += 1

    db.flush()
    return synced


def sync_dim_customer(db: Session) -> int:
    """Sync DimCustomer from operational customers using SCD Type 2."""
    now = datetime.now(timezone.utc)
    customers = list(db.scalars(select(Customer)).all())
    synced = 0

    for cust in customers:
        tier_val = cust.tier.value if cust.tier else "BRONZE"
        full_name = cust.full_name
        current_dim = db.scalars(
            select(DimCustomer).where(
                DimCustomer.customer_id == cust.id,
                DimCustomer.is_current == True
            )
        ).first()

        if current_dim:
            if current_dim.full_name != full_name or current_dim.tier != tier_val:
                current_dim.is_current = False
                current_dim.effective_to = now
                new_dim = DimCustomer(
                    customer_id=cust.id,
                    code=cust.code,
                    full_name=full_name,
                    tier=tier_val,
                    effective_from=now,
                    is_current=True,
                )
                db.add(new_dim)
                synced += 1
        else:
            new_dim = DimCustomer(
                customer_id=cust.id,
                code=cust.code,
                full_name=full_name,
                tier=tier_val,
                effective_from=now,
                is_current=True,
            )
            db.add(new_dim)
            synced += 1

    db.flush()
    return synced


def load_fact_sales(db: Session) -> int:
    """Incrementally load completed sales order items into FactSales."""
    existing_item_ids = set(db.scalars(select(FactSales.order_item_id)).all())

    # Map current dimension keys
    prod_dim_map = {
        d.product_id: d.product_key
        for d in db.scalars(select(DimProduct).where(DimProduct.is_current == True)).all()
    }
    cust_dim_map = {
        d.customer_id: d.customer_key
        for d in db.scalars(select(DimCustomer).where(DimCustomer.is_current == True)).all()
    }

    orders = list(
        db.scalars(select(SalesOrder).where(SalesOrder.status == OrderStatus.COMPLETED)).all()
    )

    loaded = 0
    for order in orders:
        order_date = order.created_at.date() if order.created_at else date.today()
        d_key = _to_date_key(order_date)

        # Ensure date exists in DimDate
        if not db.get(DimDate, d_key):
            populate_dim_date(db, order_date, order_date)

        c_key = cust_dim_map.get(order.customer_id) if order.customer_id else None

        for item in order.items:
            if item.id in existing_item_ids:
                continue

            p_key = prod_dim_map.get(item.product_id)
            if not p_key:
                continue

            base_amt = item.unit_price * item.quantity
            disc_amt = base_amt * item.discount_pct
            net_rev = base_amt - disc_amt
            tax_amt = net_rev * item.tax_rate
            cost_amt = item.unit_cost * item.quantity
            gross_profit = net_rev - cost_amt

            fact = FactSales(
                date_key=d_key,
                product_key=p_key,
                customer_key=c_key,
                order_id=order.id,
                order_item_id=item.id,
                quantity=item.quantity,
                unit_price=item.unit_price,
                unit_cost=item.unit_cost,
                discount_amount=round(disc_amt, 2),
                tax_amount=round(tax_amt, 2),
                net_revenue=round(net_rev, 2),
                cost_amount=round(cost_amt, 2),
                gross_profit=round(gross_profit, 2),
            )
            db.add(fact)
            loaded += 1

    db.flush()
    return loaded


def load_fact_inventory_snapshot(db: Session) -> int:
    """Capture daily inventory snapshot across all storage locations."""
    today = date.today()
    d_key = _to_date_key(today)
    if not db.get(DimDate, d_key):
        populate_dim_date(db, today, today)

    # Remove today's snapshot if re-running today for idempotency
    db.execute(delete(FactInventorySnapshot).where(FactInventorySnapshot.date_key == d_key))

    prod_dim_map = {
        d.product_id: d.product_key
        for d in db.scalars(select(DimProduct).where(DimProduct.is_current == True)).all()
    }
    loc_map = {loc.id: loc.code for loc in db.scalars(select(StorageLocation)).all()}
    prod_cost_map = {p.id: p.cost_price for p in db.scalars(select(Product)).all()}

    inventories = list(db.scalars(select(Inventory)).all())
    count = 0
    for inv in inventories:
        p_key = prod_dim_map.get(inv.product_id)
        if not p_key:
            continue

        unit_cost = prod_cost_map.get(inv.product_id, Decimal("0.00"))
        inv_val = unit_cost * inv.quantity_on_hand

        snap = FactInventorySnapshot(
            date_key=d_key,
            product_key=p_key,
            location_code=loc_map.get(inv.location_id, "UNKNOWN"),
            quantity_on_hand=inv.quantity_on_hand,
            reorder_point=inv.reorder_point,
            inventory_value=round(inv_val, 2),
        )
        db.add(snap)
        count += 1

    db.flush()
    return count


def refresh_marts(db: Session) -> int:
    """Recompute analytical Mart tables using Pandas for rapid BI dashboard serving."""
    # Clear existing mart tables (full refresh strategy)
    db.execute(delete(MartDailySalesSummary))
    db.execute(delete(MartProductPerformance))
    db.execute(delete(MartCustomerLTV))

    facts = list(db.scalars(select(FactSales)).all())
    if not facts:
        db.flush()
        return 0

    dim_dates = {d.date_key: d.full_date for d in db.scalars(select(DimDate)).all()}
    dim_products = {
        d.product_key: d for d in db.scalars(select(DimProduct)).all()
    }
    dim_customers = {
        d.customer_key: d for d in db.scalars(select(DimCustomer)).all()
    }

    rows = []
    for f in facts:
        p_dim = dim_products.get(f.product_key)
        c_dim = dim_customers.get(f.customer_key) if f.customer_key else None
        rows.append({
            "date_key": f.date_key,
            "sale_date": dim_dates.get(f.date_key, date.today()),
            "order_id": str(f.order_id),
            "product_id": str(p_dim.product_id) if p_dim else None,
            "sku": p_dim.sku if p_dim else "",
            "product_name": p_dim.name if p_dim else "",
            "category_name": p_dim.category_name if p_dim else None,
            "customer_id": str(c_dim.customer_id) if c_dim else None,
            "customer_code": c_dim.code if c_dim else None,
            "customer_name": c_dim.full_name if c_dim else None,
            "customer_tier": c_dim.tier if c_dim else None,
            "quantity": int(f.quantity),
            "net_revenue": float(f.net_revenue),
            "cost_amount": float(f.cost_amount),
            "gross_profit": float(f.gross_profit),
        })

    df = pd.DataFrame(rows)
    mart_rows = 0

    # 1. Mart Daily Sales Summary
    daily_grp = df.groupby(["date_key", "sale_date"]).agg(
        total_orders=("order_id", "nunique"),
        total_units_sold=("quantity", "sum"),
        total_revenue=("net_revenue", "sum"),
        total_cost=("cost_amount", "sum"),
        total_gross_profit=("gross_profit", "sum"),
    ).reset_index()

    for _, r in daily_grp.iterrows():
        aov = r["total_revenue"] / r["total_orders"] if r["total_orders"] > 0 else 0.0
        db.add(MartDailySalesSummary(
            date_key=int(r["date_key"]),
            sale_date=r["sale_date"],
            total_orders=int(r["total_orders"]),
            total_units_sold=int(r["total_units_sold"]),
            total_revenue=Decimal(str(round(r["total_revenue"], 2))),
            total_cost=Decimal(str(round(r["total_cost"], 2))),
            total_gross_profit=Decimal(str(round(r["total_gross_profit"], 2))),
            avg_order_value=Decimal(str(round(aov, 2))),
        ))
        mart_rows += 1

    # 2. Mart Product Performance
    prod_df = df.dropna(subset=["product_id"])
    if not prod_df.empty:
        prod_grp = prod_df.groupby(["product_id", "sku", "product_name"], dropna=False).agg(
            category_name=("category_name", "first"),
            total_sold_qty=("quantity", "sum"),
            total_revenue=("net_revenue", "sum"),
            total_cost=("cost_amount", "sum"),
            total_gross_profit=("gross_profit", "sum"),
        ).reset_index()

        for _, r in prod_grp.iterrows():
            margin = (r["total_gross_profit"] / r["total_revenue"] * 100) if r["total_revenue"] > 0 else 0.0
            import uuid as _uuid
            db.add(MartProductPerformance(
                product_id=_uuid.UUID(r["product_id"]),
                sku=r["sku"],
                product_name=r["product_name"],
                category_name=r["category_name"],
                total_sold_qty=int(r["total_sold_qty"]),
                total_revenue=Decimal(str(round(r["total_revenue"], 2))),
                total_cost=Decimal(str(round(r["total_cost"], 2))),
                total_gross_profit=Decimal(str(round(r["total_gross_profit"], 2))),
                gross_margin_pct=Decimal(str(round(margin, 2))),
            ))
            mart_rows += 1

    # 3. Mart Customer LTV
    cust_df = df.dropna(subset=["customer_id"])
    if not cust_df.empty:
        today_dt = date.today()
        cust_grp = cust_df.groupby(["customer_id", "customer_code", "customer_name", "customer_tier"]).agg(
            total_orders=("order_id", "nunique"),
            total_spend=("net_revenue", "sum"),
            last_purchase_date=("sale_date", "max"),
        ).reset_index()

        for _, r in cust_grp.iterrows():
            aov = r["total_spend"] / r["total_orders"] if r["total_orders"] > 0 else 0.0
            last_dt = r["last_purchase_date"]
            recency_days = (today_dt - last_dt).days if last_dt else None
            import uuid as _uuid
            db.add(MartCustomerLTV(
                customer_id=_uuid.UUID(r["customer_id"]),
                code=r["customer_code"],
                full_name=r["customer_name"],
                tier=r["customer_tier"],
                total_orders=int(r["total_orders"]),
                total_spend=Decimal(str(round(r["total_spend"], 2))),
                avg_order_value=Decimal(str(round(aov, 2))),
                last_purchase_date=last_dt,
                rfm_recency_days=recency_days,
            ))
            mart_rows += 1

    db.flush()
    return mart_rows


def run_full_etl(db: Session) -> ETLPipelineRun:
    """Execute full ELT pipeline with quality checks and execution logging."""
    run = ETLPipelineRun(
        pipeline_name="nightly_retail_elt",
        status="RUNNING",
        started_at=datetime.now(timezone.utc)
    )
    db.add(run)
    db.flush()

    try:
        today = date.today()
        # Ensure date dimension covers 30 days back and 30 days forward
        populate_dim_date(db, today - timedelta(days=30), today + timedelta(days=30))

        p_count = sync_dim_product(db)
        c_count = sync_dim_customer(db)
        f_sales_count = load_fact_sales(db)
        f_inv_count = load_fact_inventory_snapshot(db)
        mart_count = refresh_marts(db)

        total_rows = p_count + c_count + f_sales_count + f_inv_count + mart_count

        # Run Data Quality checks
        passed, q_notes = validate_warehouse_quality(db)

        run.status = "SUCCESS" if passed else "WARNING"
        run.rows_processed = total_rows
        run.quality_check_passed = passed
        run.quality_notes = q_notes
        run.completed_at = datetime.now(timezone.utc)

        db.commit()
        db.refresh(run)
        logger.info(f"ETL completed: {total_rows} rows processed. Quality passed={passed}")
        return run

    except Exception as e:
        db.rollback()
        run.status = "FAILED"
        run.error_message = str(e)
        run.quality_check_passed = False
        run.completed_at = datetime.now(timezone.utc)
        db.add(run)
        db.commit()
        db.refresh(run)
        logger.error(f"ETL failed: {e}")
        raise
