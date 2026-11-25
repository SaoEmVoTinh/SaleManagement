"""Demo dataset seeder for testing POS, Inventory, CRM, Purchasing, BI Analytics, and Data Warehouse."""
import logging
import uuid
from datetime import datetime, date, timedelta, timezone
from decimal import Decimal
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.core.database import SessionLocal, engine, Base
from app.db.seed import seed_database
from app.models.auth import User
from app.models.inventory import (
    Category, Product, StorageLocation, Inventory, InventoryTransaction, InvTransactionType
)
from app.models.crm import Customer, CustomerTier
from app.models.purchasing import Supplier, PurchaseOrder, PurchaseOrderItem, POStatus
from app.models.sales import (
    SalesOrder, SalesOrderItem, Return, ReturnItem, OrderStatus, PaymentMethod, ReturnStatus
)
from app.warehouse.pipeline import run_full_etl

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("seed_demo")


DEMO_CATEGORIES = [
    {"name": "Đồ uống", "description": "Cà phê, trà, nước giải khát"},
    {"name": "Đồ ăn vặt", "description": "Snack, bánh kẹo đóng gói"},
    {"name": "Nhu yếu phẩm", "description": "Gạo, gia vị, hàng tiêu dùng gia đình"},
]

DEMO_PRODUCTS = [
    {
        "sku": "COF-ESP-500",
        "barcode": "893850000101",
        "name": "Cà phê Espresso Dark Roast 500g",
        "category": "Đồ uống",
        "unit_of_measure": "gói",
        "cost_price": Decimal("120000.00"),
        "selling_price": Decimal("185000.00"),
        "tax_rate": Decimal("0.0800"),
        "store_qty": 45,
        "wh_qty": 100,
        "reorder_point": 15,
    },
    {
        "sku": "TEA-OOL-100",
        "barcode": "893850000102",
        "name": "Trà Ô Long Thượng Hạng 100g",
        "category": "Đồ uống",
        "unit_of_measure": "hộp",
        "cost_price": Decimal("45000.00"),
        "selling_price": Decimal("75000.00"),
        "tax_rate": Decimal("0.0800"),
        "store_qty": 30,
        "wh_qty": 60,
        "reorder_point": 10,
    },
    {
        "sku": "BEV-COL-330",
        "barcode": "893850000103",
        "name": "Nước ngọt Sparkling Cola 330ml",
        "category": "Đồ uống",
        "unit_of_measure": "lon",
        "cost_price": Decimal("6000.00"),
        "selling_price": Decimal("12000.00"),
        "tax_rate": Decimal("0.1000"),
        "store_qty": 120,
        "wh_qty": 240,
        "reorder_point": 24,
    },
    {
        "sku": "SNK-POT-150",
        "barcode": "893850000104",
        "name": "Khoai tây sấy BBQ 150g",
        "category": "Đồ ăn vặt",
        "unit_of_measure": "gói",
        "cost_price": Decimal("15000.00"),
        "selling_price": Decimal("25000.00"),
        "tax_rate": Decimal("0.0800"),
        "store_qty": 6,  # Intentionally below reorder_point=10 for Low-Stock Alert testing
        "wh_qty": 20,
        "reorder_point": 10,
    },
    {
        "sku": "RIC-ST25-5K",
        "barcode": "893850000105",
        "name": "Gạo ST25 Túi 5kg",
        "category": "Nhu yếu phẩm",
        "unit_of_measure": "túi",
        "cost_price": Decimal("135000.00"),
        "selling_price": Decimal("175000.00"),
        "tax_rate": Decimal("0.0000"),  # VAT 0%
        "store_qty": 25,
        "wh_qty": 50,
        "reorder_point": 10,
    },
    {
        "sku": "CLN-DIS-750",
        "barcode": "893850000106",
        "name": "Nước rửa chén Hương Chanh 750ml",
        "category": "Nhu yếu phẩm",
        "unit_of_measure": "chai",
        "cost_price": Decimal("22000.00"),
        "selling_price": Decimal("38000.00"),
        "tax_rate": Decimal("0.1000"),
        "store_qty": 0,  # Intentionally 0 at store for out-of-stock testing
        "wh_qty": 15,
        "reorder_point": 10,
    },
]

DEMO_CUSTOMERS = [
    {
        "code": "CUST-001",
        "first_name": "Minh",
        "last_name": "Lê",
        "email": "minh.le@example.com",
        "phone": "0987654321",
        "tier": CustomerTier.GOLD,
        "loyalty_points": 450,
    },
    {
        "code": "CUST-002",
        "first_name": "Thu",
        "last_name": "Trần",
        "email": "thu.tran@example.com",
        "phone": "0912345678",
        "tier": CustomerTier.SILVER,
        "loyalty_points": 180,
    },
    {
        "code": "CUST-003",
        "first_name": "Hùng",
        "last_name": "Nguyễn",
        "email": "hung.nguyen@example.com",
        "phone": "0909111222",
        "tier": CustomerTier.BRONZE,
        "loyalty_points": 30,
    },
    {
        "code": "CUST-004",
        "first_name": "Lan",
        "last_name": "Phạm",
        "email": "lan.pham@example.com",
        "phone": "0933444555",
        "tier": CustomerTier.PLATINUM,
        "loyalty_points": 1200,
    },
]

DEMO_SUPPLIERS = [
    {
        "code": "SUP-DALAT",
        "name": "Dalat Coffee Plantation Co.",
        "contact_person": "Nguyễn Văn An",
        "email": "sales@dalatcoffee.vn",
        "phone": "02633123456",
        "payment_terms": "NET30",
    },
    {
        "code": "SUP-FMCG",
        "name": "Công ty Phân phối Tiêu dùng Miền Nam",
        "contact_person": "Trần Thị Bình",
        "email": "order@fmcgsouth.vn",
        "phone": "02838123456",
        "payment_terms": "COD",
    },
]


def seed_demo_data(db: Session) -> dict:
    """Populate realistic retail test dataset idempotently and run ELT pipeline."""
    # 1. Ensure base roles, admin, default locations exist
    seed_database(db)

    admin_user = db.scalars(select(User).where(User.username == "admin")).first()
    store_loc = db.scalars(select(StorageLocation).where(StorageLocation.code == "STORE-01")).first()
    wh_loc = db.scalars(select(StorageLocation).where(StorageLocation.code == "MAIN-WH")).first()

    # 2. Categories
    cat_map = {}
    for c_data in DEMO_CATEGORIES:
        cat = db.scalars(select(Category).where(Category.name == c_data["name"])).first()
        if not cat:
            cat = Category(name=c_data["name"], description=c_data["description"], is_active=True)
            db.add(cat)
            db.flush()
        cat_map[c_data["name"]] = cat

    # 3. Products & Inventory
    prod_map = {}
    products_created = 0
    for p_data in DEMO_PRODUCTS:
        prod = db.scalars(select(Product).where(Product.sku == p_data["sku"])).first()
        if not prod:
            prod = Product(
                sku=p_data["sku"],
                barcode=p_data["barcode"],
                name=p_data["name"],
                category_id=cat_map[p_data["category"]].id,
                unit_of_measure=p_data["unit_of_measure"],
                cost_price=p_data["cost_price"],
                selling_price=p_data["selling_price"],
                tax_rate=p_data["tax_rate"],
                is_active=True,
            )
            db.add(prod)
            db.flush()
            products_created += 1

            # Seed inventory for STORE-01 and MAIN-WH
            if store_loc:
                db.add(Inventory(
                    product_id=prod.id,
                    location_id=store_loc.id,
                    quantity_on_hand=p_data["store_qty"],
                    quantity_reserved=0,
                    reorder_point=p_data["reorder_point"],
                    reorder_quantity=30,
                ))
                if p_data["store_qty"] > 0:
                    db.add(InventoryTransaction(
                        product_id=prod.id,
                        location_id=store_loc.id,
                        transaction_type=InvTransactionType.RECEIPT,
                        quantity=p_data["store_qty"],
                        reference_type="DEMO_SEED",
                        notes="Initial demo store stock",
                        created_by=admin_user.id if admin_user else None,
                    ))

            if wh_loc:
                db.add(Inventory(
                    product_id=prod.id,
                    location_id=wh_loc.id,
                    quantity_on_hand=p_data["wh_qty"],
                    quantity_reserved=0,
                    reorder_point=p_data["reorder_point"] * 2,
                    reorder_quantity=50,
                ))
        prod_map[p_data["sku"]] = prod

    # 4. Customers
    cust_map = {}
    customers_created = 0
    for cust_data in DEMO_CUSTOMERS:
        cust = db.scalars(select(Customer).where(Customer.code == cust_data["code"])).first()
        if not cust:
            cust = Customer(**cust_data, is_active=True)
            db.add(cust)
            db.flush()
            customers_created += 1
        cust_map[cust_data["code"]] = cust

    # 5. Suppliers & 1 Sample Purchase Order
    sup_map = {}
    for sup_data in DEMO_SUPPLIERS:
        sup = db.scalars(select(Supplier).where(Supplier.code == sup_data["code"])).first()
        if not sup:
            sup = Supplier(**sup_data, is_active=True)
            db.add(sup)
            db.flush()
        sup_map[sup_data["code"]] = sup

    po_number = "PO-DEMO-0001"
    if not db.scalars(select(PurchaseOrder).where(PurchaseOrder.po_number == po_number)).first():
        cof = prod_map["COF-ESP-500"]
        po = PurchaseOrder(
            po_number=po_number,
            supplier_id=sup_map["SUP-DALAT"].id,
            status=POStatus.APPROVED,
            order_date=date.today() - timedelta(days=2),
            expected_date=date.today() + timedelta(days=3),
            total_amount=cof.cost_price * 20,
            notes="Đơn nhập bổ sung cà phê tháng 11",
            created_by=admin_user.id if admin_user else None,
        )
        db.add(po)
        db.flush()
        db.add(PurchaseOrderItem(
            po_id=po.id,
            product_id=cof.id,
            quantity_ordered=20,
            quantity_received=0,
            unit_cost=cof.cost_price,
            subtotal=cof.cost_price * 20,
        ))

    # 6. Historical Sales Orders (past 7 days) for BI Dashboard & Data Warehouse
    orders_created = 0
    now = datetime.now(timezone.utc)
    demo_order_specs = [
        # (days_ago, cust_code, payment, items: [(sku, qty)])
        (6, "CUST-004", PaymentMethod.CREDIT_CARD, [("COF-ESP-500", 2), ("TEA-OOL-100", 2)]),
        (5, "CUST-001", PaymentMethod.BANK_TRANSFER, [("RIC-ST25-5K", 2), ("BEV-COL-330", 6)]),
        (4, "CUST-002", PaymentMethod.CASH, [("SNK-POT-150", 3), ("BEV-COL-330", 4)]),
        (3, "CUST-004", PaymentMethod.CREDIT_CARD, [("COF-ESP-500", 3), ("RIC-ST25-5K", 1)]),
        (2, "CUST-003", PaymentMethod.CASH, [("TEA-OOL-100", 1), ("SNK-POT-150", 2)]),
        (1, "CUST-001", PaymentMethod.BANK_TRANSFER, [("COF-ESP-500", 2), ("BEV-COL-330", 5)]),
        (0, "CUST-002", PaymentMethod.CASH, [("TEA-OOL-100", 2), ("BEV-COL-330", 3)]),
        (0, "CUST-004", PaymentMethod.CREDIT_CARD, [("COF-ESP-500", 1), ("RIC-ST25-5K", 2)]),
    ]

    for idx, (days_ago, c_code, pay_method, item_specs) in enumerate(demo_order_specs, start=1):
        order_dt = now - timedelta(days=days_ago, hours=idx % 5)
        ord_num = f"ORD-DEMO-{idx:04d}"
        if db.scalars(select(SalesOrder).where(SalesOrder.order_number == ord_num)).first():
            continue

        subtotal = Decimal("0.00")
        tax_total = Decimal("0.00")

        order = SalesOrder(
            order_number=ord_num,
            customer_id=cust_map[c_code].id,
            cashier_id=admin_user.id,
            status=OrderStatus.COMPLETED,
            payment_method=pay_method,
            discount_amount=Decimal("0.00"),
            notes="Đơn hàng mẫu kiểm thử",
            created_at=order_dt,
            updated_at=order_dt,
        )
        db.add(order)
        db.flush()

        for sku, qty in item_specs:
            p = prod_map[sku]
            net_line = p.selling_price * qty
            tax_line = net_line * p.tax_rate
            subtotal += net_line
            tax_total += tax_line

            db.add(SalesOrderItem(
                order_id=order.id,
                product_id=p.id,
                quantity=qty,
                unit_price=p.selling_price,
                unit_cost=p.cost_price,
                discount_pct=Decimal("0.0000"),
                tax_rate=p.tax_rate,
                subtotal=net_line + tax_line,
            ))

        order.subtotal = subtotal
        order.tax_amount = round(tax_total, 2)
        order.total_amount = round(subtotal + tax_total, 2)
        orders_created += 1

    db.commit()

    # 7. Run Data Warehouse ELT pipeline to populate Star Schema & Marts
    etl_run = run_full_etl(db)

    summary = {
        "products_created": products_created,
        "customers_created": customers_created,
        "orders_created": orders_created,
        "etl_status": etl_run.status,
        "etl_rows_processed": etl_run.rows_processed,
        "quality_check_passed": etl_run.quality_check_passed,
    }
    logger.info(f"Demo seed summary: {summary}")
    return summary


if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        res = seed_demo_data(db)
        print("SEED DEMO COMPLETED:", res)
    finally:
        db.close()
