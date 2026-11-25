from decimal import Decimal
import pytest
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.crud import (
    crud_role, crud_user, crud_category, crud_storage_location,
    crud_product, crud_customer, crud_sales_order
)
from app.schemas.auth import RoleCreate, UserCreate
from app.schemas.inventory import CategoryCreate, StorageLocationCreate, ProductCreate
from app.schemas.crm import CustomerCreate
from app.schemas.sales import SalesOrderCreate, SalesOrderItemCreate
from app.models.crm import CustomerTier
from app.models.sales import PaymentMethod
from app.warehouse import (
    DimDate, DimProduct, DimCustomer, FactSales,
    MartDailySalesSummary, MartProductPerformance, MartCustomerLTV,
    run_full_etl
)


def test_full_elt_pipeline_and_scd2(db_session: Session):
    """Test complete ELT pipeline: OLTP -> Dimensions (SCD2) -> Facts -> Marts -> Quality Check."""
    # 1. Setup OLTP data
    role = crud_role.create(db_session, obj_in=RoleCreate(name="DW_CASHIER", permissions={}))
    cashier = crud_user.create(
        db_session,
        obj_in=UserCreate(
            username="dw_cashier",
            email="dw_cashier@example.com",
            password="Password123!",
            full_name="DW Cashier",
            role_id=role.id
        )
    )
    cat = crud_category.create(db_session, obj_in=CategoryCreate(name="Specialty Coffee"))
    loc = crud_storage_location.create(db_session, obj_in=StorageLocationCreate(code="DW-WH", name="DW Store"))

    product = crud_product.create(
        db_session,
        obj_in=ProductCreate(
            sku="DW-COF-01",
            name="Arabica Single Origin 250g",
            category_id=cat.id,
            cost_price=Decimal("100000.00"),
            selling_price=Decimal("180000.00"),
            tax_rate=Decimal("0.0000"),
            initial_quantity=50,
            initial_location_id=loc.id
        )
    )

    customer = crud_customer.create(
        db_session,
        obj_in=CustomerCreate(
            code="DW-CUST-01",
            first_name="Lan",
            last_name="Pham",
            email="lan.pham@example.com",
            tier=CustomerTier.GOLD
        )
    )

    # Create a completed sales order
    crud_sales_order.create_order(
        db_session,
        order_in=SalesOrderCreate(
            customer_id=customer.id,
            location_id=loc.id,
            payment_method=PaymentMethod.CREDIT_CARD,
            items=[
                SalesOrderItemCreate(
                    product_id=product.id,
                    quantity=4,
                    unit_price=Decimal("180000.00"),
                    tax_rate=Decimal("0.0000")
                )
            ]
        ),
        cashier_id=cashier.id
    )

    # 2. Run Full ETL Pipeline
    run1 = run_full_etl(db_session)
    assert run1.status == "SUCCESS"
    assert run1.quality_check_passed is True

    # Verify Facts & Marts
    fact_sales = list(db_session.scalars(select(FactSales)).all())
    assert len(fact_sales) == 1
    assert fact_sales[0].quantity == 4
    assert fact_sales[0].net_revenue == Decimal("720000.00")
    assert fact_sales[0].cost_amount == Decimal("400000.00")
    assert fact_sales[0].gross_profit == Decimal("320000.00")

    daily_marts = list(db_session.scalars(select(MartDailySalesSummary)).all())
    assert len(daily_marts) == 1
    assert daily_marts[0].total_orders == 1
    assert daily_marts[0].total_revenue == Decimal("720000.00")

    prod_marts = list(db_session.scalars(select(MartProductPerformance)).all())
    assert len(prod_marts) == 1
    assert prod_marts[0].total_sold_qty == 4
    # Margin = 320,000 / 720,000 = 44.44%
    assert prod_marts[0].gross_margin_pct == Decimal("44.44")

    cust_marts = list(db_session.scalars(select(MartCustomerLTV)).all())
    assert len(cust_marts) == 1
    assert cust_marts[0].total_spend == Decimal("720000.00")
    assert cust_marts[0].rfm_recency_days == 0

    # 3. Test Idempotency & SCD Type 2
    # Rename product -> should create new SCD2 row, keep FactSales count at 1
    product.name = "Arabica Single Origin Reserve 250g"
    db_session.add(product)
    db_session.commit()

    run2 = run_full_etl(db_session)
    assert run2.status == "SUCCESS"
    assert run2.quality_check_passed is True

    # FactSales must still be 1 (no duplicates)
    assert len(list(db_session.scalars(select(FactSales)).all())) == 1

    # DimProduct should now have 2 versions for this product (1 historical, 1 current)
    dim_versions = list(
        db_session.scalars(select(DimProduct).where(DimProduct.product_id == product.id)).all()
    )
    assert len(dim_versions) == 2
    assert sum(1 for d in dim_versions if d.is_current) == 1
    assert sum(1 for d in dim_versions if not d.is_current) == 1
