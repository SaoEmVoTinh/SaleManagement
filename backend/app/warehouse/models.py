import uuid
from datetime import datetime, date, timezone
from sqlalchemy import (
    Column, String, Integer, Numeric, Boolean, Date, DateTime, Text, Index, ForeignKey, UniqueConstraint, desc, text
)
from app.core.database import Base, GUID, JSONType
from app.models.base import utc_now


# ==============================================================================
# Dimension Tables
# ==============================================================================
class DimDate(Base):
    __tablename__ = "dw_dim_date"

    date_key = Column(Integer, primary_key=True)  # YYYYMMDD e.g. 20261125
    full_date = Column(Date, unique=True, nullable=False, index=True)
    year = Column(Integer, nullable=False, index=True)
    quarter = Column(Integer, nullable=False)
    month = Column(Integer, nullable=False, index=True)
    week = Column(Integer, nullable=False)
    day_of_week = Column(Integer, nullable=False)  # 0=Monday .. 6=Sunday
    is_weekend = Column(Boolean, nullable=False, default=False, server_default=text("false"))
    day_name = Column(String(15), nullable=True)
    month_name = Column(String(15), nullable=True)
    is_holiday = Column(Boolean, nullable=False, default=False, server_default=text("false"))
    holiday_name = Column(String(100), nullable=True)


class DimProduct(Base):
    __tablename__ = "dw_dim_product"

    product_key = Column(GUID, primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    product_id = Column(GUID, nullable=False, index=True)
    sku = Column(String(64), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    category_name = Column(String(100), nullable=True)
    unit_of_measure = Column(String(20), nullable=False)
    effective_from = Column(DateTime(timezone=True), default=utc_now, server_default=text("now()"), nullable=False)
    effective_to = Column(DateTime(timezone=True), nullable=True)
    is_current = Column(Boolean, default=True, server_default=text("true"), nullable=False, index=True)
    loaded_at = Column(DateTime(timezone=True), default=utc_now, server_default=text("now()"), nullable=False)
    pipeline_run_id = Column(GUID, ForeignKey("dw_pipeline_runs.run_id", ondelete="SET NULL"), nullable=True, index=True)

    __table_args__ = (
        Index(
            "uq_dw_dim_product_current",
            "product_id",
            unique=True,
            postgresql_where=text("is_current = true"),
            sqlite_where=text("is_current = 1"),
        ),
    )


class DimCustomer(Base):
    __tablename__ = "dw_dim_customer"

    customer_key = Column(GUID, primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    customer_id = Column(GUID, nullable=False, index=True)
    code = Column(String(32), nullable=False)
    full_name = Column(String(200), nullable=False)
    tier = Column(String(32), nullable=False)
    effective_from = Column(DateTime(timezone=True), default=utc_now, server_default=text("now()"), nullable=False)
    effective_to = Column(DateTime(timezone=True), nullable=True)
    is_current = Column(Boolean, default=True, server_default=text("true"), nullable=False, index=True)
    loaded_at = Column(DateTime(timezone=True), default=utc_now, server_default=text("now()"), nullable=False)
    pipeline_run_id = Column(GUID, ForeignKey("dw_pipeline_runs.run_id", ondelete="SET NULL"), nullable=True, index=True)

    __table_args__ = (
        Index(
            "uq_dw_dim_customer_current",
            "customer_id",
            unique=True,
            postgresql_where=text("is_current = true"),
            sqlite_where=text("is_current = 1"),
        ),
    )


class DimLocation(Base):
    __tablename__ = "dw_dim_location"

    location_key = Column(GUID, primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    location_id = Column(GUID, nullable=False, index=True)
    code = Column(String(32), nullable=False)
    name = Column(String(100), nullable=False)
    effective_from = Column(DateTime(timezone=True), default=utc_now, server_default=text("now()"), nullable=False)
    effective_to = Column(DateTime(timezone=True), nullable=True)
    is_current = Column(Boolean, default=True, server_default=text("true"), nullable=False, index=True)
    loaded_at = Column(DateTime(timezone=True), default=utc_now, server_default=text("now()"), nullable=False)
    pipeline_run_id = Column(GUID, ForeignKey("dw_pipeline_runs.run_id", ondelete="SET NULL"), nullable=True, index=True)

    __table_args__ = (
        Index(
            "uq_dw_dim_location_current",
            "location_id",
            unique=True,
            postgresql_where=text("is_current = true"),
            sqlite_where=text("is_current = 1"),
        ),
    )


# ==============================================================================
# Fact Tables
# ==============================================================================
class FactSales(Base):
    __tablename__ = "dw_fact_sales"

    sale_key = Column(GUID, primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    date_key = Column(Integer, ForeignKey("dw_dim_date.date_key"), nullable=False, index=True)
    product_key = Column(GUID, ForeignKey("dw_dim_product.product_key"), nullable=False, index=True)
    customer_key = Column(GUID, ForeignKey("dw_dim_customer.customer_key"), nullable=True, index=True)
    order_id = Column(GUID, nullable=False, index=True)
    order_item_id = Column(GUID, unique=True, nullable=False, index=True)  # idempotency key
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Numeric(12, 2), nullable=False)
    unit_cost = Column(Numeric(12, 2), nullable=False)
    discount_amount = Column(Numeric(12, 2), default=0.00, server_default=text("0.00"), nullable=False)
    tax_amount = Column(Numeric(12, 2), default=0.00, server_default=text("0.00"), nullable=False)
    net_revenue = Column(Numeric(12, 2), nullable=False)
    cost_amount = Column(Numeric(12, 2), nullable=False)
    gross_profit = Column(Numeric(12, 2), nullable=False)
    loaded_at = Column(DateTime(timezone=True), default=utc_now, server_default=text("now()"), nullable=False)
    pipeline_run_id = Column(GUID, ForeignKey("dw_pipeline_runs.run_id", ondelete="SET NULL"), nullable=True, index=True)

    __table_args__ = (
        Index("ix_dw_fact_sales_date_product", "date_key", "product_key"),
    )


class FactInventorySnapshot(Base):
    __tablename__ = "dw_fact_inventory_snapshot"

    snapshot_key = Column(GUID, primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    date_key = Column(Integer, ForeignKey("dw_dim_date.date_key"), nullable=False, index=True)
    product_key = Column(GUID, ForeignKey("dw_dim_product.product_key"), nullable=False, index=True)
    location_code = Column(String(32), nullable=False)
    quantity_on_hand = Column(Integer, nullable=False)
    reorder_point = Column(Integer, nullable=False)
    inventory_value = Column(Numeric(14, 2), nullable=False)
    loaded_at = Column(DateTime(timezone=True), default=utc_now, server_default=text("now()"), nullable=False)
    pipeline_run_id = Column(GUID, ForeignKey("dw_pipeline_runs.run_id", ondelete="SET NULL"), nullable=True, index=True)

    __table_args__ = (
        UniqueConstraint("date_key", "product_key", "location_code", name="uq_dw_fact_inv_snapshot_date_prod_loc"),
    )


class FactReturns(Base):
    __tablename__ = "dw_fact_returns"

    return_key = Column(GUID, primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    date_key = Column(Integer, ForeignKey("dw_dim_date.date_key"), nullable=False, index=True)
    product_key = Column(GUID, ForeignKey("dw_dim_product.product_key"), nullable=False, index=True)
    customer_key = Column(GUID, ForeignKey("dw_dim_customer.customer_key"), nullable=True, index=True)
    location_key = Column(GUID, ForeignKey("dw_dim_location.location_key"), nullable=True, index=True)
    return_id = Column(GUID, nullable=False, index=True)
    return_item_id = Column(GUID, unique=True, nullable=False, index=True)
    quantity = Column(Integer, nullable=False)
    refund_amount = Column(Numeric(12, 2), nullable=False)
    restocked = Column(Boolean, nullable=False, default=True, server_default=text("true"))
    loaded_at = Column(DateTime(timezone=True), default=utc_now, server_default=text("now()"), nullable=False)
    pipeline_run_id = Column(GUID, ForeignKey("dw_pipeline_runs.run_id", ondelete="SET NULL"), nullable=True, index=True)


# ==============================================================================
# Data Mart Tables (Pre-Aggregated for BI Speed)
# ==============================================================================
class MartDailySalesSummary(Base):
    __tablename__ = "dw_mart_daily_sales"

    date_key = Column(Integer, primary_key=True)
    sale_date = Column(Date, nullable=False, index=True)
    total_orders = Column(Integer, nullable=False, default=0, server_default=text("0"))
    total_units_sold = Column(Integer, nullable=False, default=0, server_default=text("0"))
    total_revenue = Column(Numeric(14, 2), nullable=False, default=0.00, server_default=text("0.00"))
    total_cost = Column(Numeric(14, 2), nullable=False, default=0.00, server_default=text("0.00"))
    total_gross_profit = Column(Numeric(14, 2), nullable=False, default=0.00, server_default=text("0.00"))
    avg_order_value = Column(Numeric(12, 2), nullable=False, default=0.00, server_default=text("0.00"))


class MartProductPerformance(Base):
    __tablename__ = "dw_mart_product_performance"

    product_id = Column(GUID, primary_key=True)
    period_key = Column(String(16), nullable=False, default="ALL_TIME", server_default=text("'ALL_TIME'"), index=True)
    sku = Column(String(64), nullable=False, index=True)
    product_name = Column(String(200), nullable=False)
    category_name = Column(String(100), nullable=True)
    total_sold_qty = Column(Integer, nullable=False, default=0, server_default=text("0"))
    total_revenue = Column(Numeric(14, 2), nullable=False, default=0.00, server_default=text("0.00"))
    total_cost = Column(Numeric(14, 2), nullable=False, default=0.00, server_default=text("0.00"))
    total_gross_profit = Column(Numeric(14, 2), nullable=False, default=0.00, server_default=text("0.00"))
    gross_margin_pct = Column(Numeric(6, 2), nullable=False, default=0.00, server_default=text("0.00"))


class MartCustomerLTV(Base):
    __tablename__ = "dw_mart_customer_ltv"

    customer_id = Column(GUID, primary_key=True)
    period_key = Column(String(16), nullable=False, default="ALL_TIME", server_default=text("'ALL_TIME'"), index=True)
    code = Column(String(32), nullable=False)
    full_name = Column(String(200), nullable=False)
    tier = Column(String(32), nullable=False)
    total_orders = Column(Integer, nullable=False, default=0, server_default=text("0"))
    total_spend = Column(Numeric(14, 2), nullable=False, default=0.00, server_default=text("0.00"))
    avg_order_value = Column(Numeric(12, 2), nullable=False, default=0.00, server_default=text("0.00"))
    last_purchase_date = Column(Date, nullable=True)
    rfm_recency_days = Column(Integer, nullable=True)


# ==============================================================================
# ETL Pipeline Execution Metadata
# ==============================================================================
class ETLPipelineRun(Base):
    __tablename__ = "dw_pipeline_runs"

    run_id = Column(GUID, primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    pipeline_name = Column(String(100), nullable=False, index=True)
    status = Column(String(20), nullable=False, index=True)  # RUNNING, SUCCESS, FAILED
    trigger_type = Column(String(20), default="MANUAL", server_default=text("'MANUAL'"), nullable=False)
    duration_ms = Column(Integer, nullable=True)
    rows_processed = Column(Integer, default=0, server_default=text("0"), nullable=False)
    quality_check_passed = Column(Boolean, default=True, server_default=text("true"), nullable=False)
    quality_notes = Column(Text, nullable=True)
    run_metadata = Column("metadata", JSONType, default=dict, server_default=text("'{}'::jsonb"), nullable=False)
    started_at = Column(DateTime(timezone=True), default=utc_now, server_default=text("now()"), nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    error_message = Column(Text, nullable=True)

    __table_args__ = (
        Index("ix_dw_pipeline_runs_name_started_at", "pipeline_name", desc("started_at")),
    )
