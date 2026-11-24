import uuid
from decimal import Decimal
from datetime import date
import pytest
from sqlalchemy.orm import Session

from app.models import (
    Role, User, AuditLog,
    Category, Product, ProductVariant, StorageLocation, Inventory, InventoryTransaction, InvTransactionType,
    Supplier, PurchaseOrder, PurchaseOrderItem, POStatus,
    Customer, CustomerInteraction, CustomerTier, InteractionType,
    SalesOrder, SalesOrderItem, Return, ReturnItem, OrderStatus, PaymentMethod, ReturnStatus,
    Report, ScheduledReport, ReportType
)
from app.core.security import get_password_hash, verify_password


def test_auth_models(db_session: Session):
    """Test Role and User creation, relations, password verification and soft delete."""
    role = Role(
        name="STORE_MANAGER",
        description="Manager of store operations",
        permissions={"pos": ["create", "void"], "inventory": ["all"]}
    )
    db_session.add(role)
    db_session.flush()

    assert role.id is not None
    assert role.created_at is not None

    user = User(
        username="manager1",
        email="manager@retailstore.local",
        hashed_password=get_password_hash("SecretPassword123!"),
        full_name="Alice Nguyen",
        role_id=role.id,
        is_active=True
    )
    db_session.add(user)
    db_session.flush()

    assert user.id is not None
    assert verify_password("SecretPassword123!", user.hashed_password)
    assert not verify_password("WrongPassword", user.hashed_password)
    assert user.role.name == "STORE_MANAGER"

    # Soft delete test
    assert not user.is_deleted
    user.soft_delete()
    assert user.is_deleted
    assert user.deleted_at is not None
    user.restore()
    assert not user.is_deleted
    assert user.deleted_at is None


def test_inventory_models(db_session: Session):
    """Test Category hierarchy, Products, StorageLocation, and Inventory calculations."""
    cat_parent = Category(name="Beverages", description="All drinks")
    db_session.add(cat_parent)
    db_session.flush()

    cat_child = Category(name="Coffee", parent_id=cat_parent.id, description="Hot and cold coffee")
    db_session.add(cat_child)
    db_session.flush()

    assert cat_child.parent.name == "Beverages"

    product = Product(
        sku="COF-ESP-001",
        barcode="8938500123456",
        name="Espresso Dark Roast 500g",
        category_id=cat_child.id,
        unit_of_measure="bag",
        cost_price=Decimal("120000.00"),
        selling_price=Decimal("185000.00"),
        tax_rate=Decimal("0.0800"),
        is_active=True
    )
    db_session.add(product)
    db_session.flush()

    loc = StorageLocation(code="WH-MAIN", name="Central Warehouse")
    db_session.add(loc)
    db_session.flush()

    inv = Inventory(
        product_id=product.id,
        location_id=loc.id,
        quantity_on_hand=100,
        quantity_reserved=15,
        reorder_point=20,
        reorder_quantity=50
    )
    db_session.add(inv)
    db_session.flush()

    assert inv.quantity_available == 85

    tx = InventoryTransaction(
        product_id=product.id,
        location_id=loc.id,
        transaction_type=InvTransactionType.RECEIPT,
        quantity=50,
        reference_id="PO-2026-001",
        reference_type="PURCHASE_ORDER",
        notes="Received first shipment"
    )
    db_session.add(tx)
    db_session.flush()
    assert tx.id is not None


def test_purchasing_models(db_session: Session):
    """Test Supplier, PurchaseOrder and PurchaseOrderItem relationships."""
    supplier = Supplier(
        code="SUP-DALAT",
        name="Dalat Coffee Plantation Co.",
        contact_person="Tran Van B",
        email="contact@dalatcoffee.vn",
        phone="0901234567",
        payment_terms="NET30"
    )
    db_session.add(supplier)
    db_session.flush()

    product = Product(
        sku="COF-BEANS-RAW",
        name="Raw Arabica Beans 1kg",
        cost_price=Decimal("90000.00"),
        selling_price=Decimal("140000.00")
    )
    db_session.add(product)
    db_session.flush()

    po = PurchaseOrder(
        po_number="PO-2026-11-0001",
        supplier_id=supplier.id,
        status=POStatus.APPROVED,
        total_amount=Decimal("9000000.00")
    )
    db_session.add(po)
    db_session.flush()

    po_item = PurchaseOrderItem(
        po_id=po.id,
        product_id=product.id,
        quantity_ordered=100,
        quantity_received=0,
        unit_cost=Decimal("90000.00"),
        subtotal=Decimal("9000000.00")
    )
    db_session.add(po_item)
    db_session.flush()

    assert len(po.items) == 1
    assert po.items[0].product.sku == "COF-BEANS-RAW"
    assert po.supplier.name == "Dalat Coffee Plantation Co."


def test_crm_and_sales_models(db_session: Session):
    """Test Customer, SalesOrder, OrderItems, and Returns."""
    role = Role(name="CASHIER", permissions={"pos": ["create"]})
    db_session.add(role)
    db_session.flush()

    cashier = User(
        username="cashier1",
        email="cashier1@retail.local",
        hashed_password="hashed_pwd",
        full_name="Bob Cashier",
        role_id=role.id
    )
    db_session.add(cashier)

    customer = Customer(
        code="CUST-0001",
        first_name="Minh",
        last_name="Le",
        email="minh.le@example.com",
        phone="0987654321",
        tier=CustomerTier.SILVER,
        loyalty_points=120
    )
    db_session.add(customer)
    db_session.flush()

    assert customer.full_name == "Minh Le"

    product = Product(
        sku="TEA-OOLONG-100G",
        name="Oolong Tea Premium 100g",
        cost_price=Decimal("45000.00"),
        selling_price=Decimal("75000.00")
    )
    db_session.add(product)
    db_session.flush()

    order = SalesOrder(
        order_number="ORD-20261124-001",
        customer_id=customer.id,
        cashier_id=cashier.id,
        status=OrderStatus.COMPLETED,
        subtotal=Decimal("150000.00"),
        discount_amount=Decimal("15000.00"),
        tax_amount=Decimal("10800.00"),
        total_amount=Decimal("145800.00"),
        payment_method=PaymentMethod.CASH
    )
    db_session.add(order)
    db_session.flush()

    order_item = SalesOrderItem(
        order_id=order.id,
        product_id=product.id,
        quantity=2,
        unit_price=Decimal("75000.00"),
        unit_cost=Decimal("45000.00"),
        subtotal=Decimal("150000.00")
    )
    db_session.add(order_item)
    db_session.flush()

    assert len(order.items) == 1
    assert order.customer.full_name == "Minh Le"

    # Test Return flow
    ret = Return(
        return_number="RET-20261124-001",
        original_order_id=order.id,
        customer_id=customer.id,
        processed_by=cashier.id,
        reason="Wrong item selected by customer",
        total_refund=Decimal("72900.00"),
        status=ReturnStatus.COMPLETED
    )
    db_session.add(ret)
    db_session.flush()

    ret_item = ReturnItem(
        return_id=ret.id,
        product_id=product.id,
        quantity=1,
        unit_price=Decimal("75000.00"),
        restocked=True
    )
    db_session.add(ret_item)
    db_session.flush()

    assert len(ret.items) == 1
    assert ret.original_order.order_number == "ORD-20261124-001"


def test_reporting_models(db_session: Session):
    """Test Report and ScheduledReport metadata."""
    report = Report(
        name="Weekly Sales Summary",
        description="Weekly performance across stores",
        report_type=ReportType.SALES,
        config={"group_by": "week", "metrics": ["revenue", "profit", "order_count"]}
    )
    db_session.add(report)
    db_session.flush()

    sched = ScheduledReport(
        report_id=report.id,
        cron_expression="0 6 * * 1",
        recipients=["owner@retailstore.com", "manager@retailstore.com"]
    )
    db_session.add(sched)
    db_session.flush()

    assert len(report.schedules) == 1
    assert report.schedules[0].cron_expression == "0 6 * * 1"


def test_seed_database(db_session: Session):
    """Test database seed utility function."""
    from app.db.seed import seed_database
    seed_database(db_session)

    admin_role = db_session.query(Role).filter(Role.name == "ADMIN").first()
    assert admin_role is not None

    admin_user = db_session.query(User).filter(User.username == "admin").first()
    assert admin_user is not None
    assert admin_user.role_id == admin_role.id

    categories = db_session.query(Category).all()
    assert len(categories) >= 3

    locations = db_session.query(StorageLocation).all()
    assert len(locations) >= 2
