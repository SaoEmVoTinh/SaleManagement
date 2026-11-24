import uuid
from decimal import Decimal
import pytest
from sqlalchemy.orm import Session

from app.crud import (
    crud_role, crud_user, crud_category, crud_storage_location,
    crud_product, crud_inventory, crud_sales_order, crud_return
)
from app.schemas.auth import RoleCreate, UserCreate
from app.schemas.inventory import (
    CategoryCreate, StorageLocationCreate, ProductCreate, StockAdjustmentRequest
)
from app.schemas.sales import (
    SalesOrderCreate, SalesOrderItemCreate, ReturnCreate, ReturnItemCreate
)
from app.models.inventory import InvTransactionType
from app.models.sales import PaymentMethod


def test_crud_auth_and_user_lifecycle(db_session: Session):
    """Test full CRUD operations for Role and User including authentication."""
    # 1. Create Role
    role = crud_role.create(
        db_session,
        obj_in=RoleCreate(
            name="TEST_CASHIER",
            description="Testing Cashier Role",
            permissions={"pos": ["create", "view"]}
        )
    )
    assert role.id is not None
    assert role.name == "TEST_CASHIER"

    # Query role by name
    queried_role = crud_role.get_by_name(db_session, name="TEST_CASHIER")
    assert queried_role is not None
    assert queried_role.id == role.id

    # 2. Create User
    user = crud_user.create(
        db_session,
        obj_in=UserCreate(
            username="cashier_test",
            email="cashier_test@example.com",
            password="SecurePassword2026!",
            full_name="Cashier Test User",
            role_id=role.id
        )
    )
    assert user.id is not None
    assert user.username == "cashier_test"
    # Password should be hashed, not stored plaintext
    assert user.hashed_password != "SecurePassword2026!"

    # 3. Authenticate User
    # Correct credentials
    auth_user = crud_user.authenticate(
        db_session, username="cashier_test", password="SecurePassword2026!"
    )
    assert auth_user is not None
    assert auth_user.id == user.id

    # Email-based login
    auth_by_email = crud_user.authenticate(
        db_session, username="cashier_test@example.com", password="SecurePassword2026!"
    )
    assert auth_by_email is not None

    # Wrong password
    assert crud_user.authenticate(
        db_session, username="cashier_test", password="WrongPassword"
    ) is None

    # 4. Update Password
    crud_user.update_password(db_session, db_user=user, new_password="NewSecurePassword789!")
    assert crud_user.authenticate(
        db_session, username="cashier_test", password="NewSecurePassword789!"
    ) is not None
    assert crud_user.authenticate(
        db_session, username="cashier_test", password="SecurePassword2026!"
    ) is None

    # 5. Soft Delete
    crud_user.soft_delete(db_session, id=user.id)
    assert crud_user.get(db_session, id=user.id) is None
    # Authentication must fail when soft-deleted
    assert crud_user.authenticate(
        db_session, username="cashier_test", password="NewSecurePassword789!"
    ) is None


def test_crud_inventory_lifecycle(db_session: Session):
    """Test Category, StorageLocation, Product with initial stock, and Stock Adjustments."""
    # 1. Categories
    root_cat = crud_category.create(
        db_session,
        obj_in=CategoryCreate(name="Grocery", description="All grocery items")
    )
    child_cat = crud_category.create(
        db_session,
        obj_in=CategoryCreate(name="Snacks", parent_id=root_cat.id, description="Packaged snacks")
    )
    assert child_cat.parent_id == root_cat.id

    roots = crud_category.get_root_categories(db_session)
    assert any(c.name == "Grocery" for c in roots)

    # 2. Storage Location
    wh = crud_storage_location.create(
        db_session,
        obj_in=StorageLocationCreate(code="WH-NORTH", name="North Warehouse")
    )
    assert wh.code == "WH-NORTH"

    # 3. Product with initial inventory
    product = crud_product.create(
        db_session,
        obj_in=ProductCreate(
            sku="SNK-CHIP-BBQ",
            barcode="893000000001",
            name="Barbecue Potato Chips 150g",
            category_id=child_cat.id,
            cost_price=Decimal("15000.00"),
            selling_price=Decimal("25000.00"),
            tax_rate=Decimal("0.0800"),
            initial_quantity=50,
            initial_location_id=wh.id
        )
    )
    assert product.id is not None
    assert product.sku == "SNK-CHIP-BBQ"

    # Verify inventory was created
    inv = crud_inventory.get_by_product_and_location(
        db_session, product_id=product.id, location_id=wh.id
    )
    assert inv is not None
    assert inv.quantity_on_hand == 50
    assert inv.quantity_available == 50

    # 4. Stock Adjustment: Add more stock
    crud_inventory.adjust_stock(
        db_session,
        adjustment=StockAdjustmentRequest(
            product_id=product.id,
            location_id=wh.id,
            adjustment_type=InvTransactionType.RECEIPT,
            quantity_change=30,
            reason="Supplier delivery received"
        )
    )
    inv = crud_inventory.get_by_product_and_location(
        db_session, product_id=product.id, location_id=wh.id
    )
    assert inv.quantity_on_hand == 80

    # 5. Stock Adjustment: Write-off damaged stock
    crud_inventory.adjust_stock(
        db_session,
        adjustment=StockAdjustmentRequest(
            product_id=product.id,
            location_id=wh.id,
            adjustment_type=InvTransactionType.WRITE_OFF,
            quantity_change=-5,
            reason="Damaged bags discarded"
        )
    )
    inv = crud_inventory.get_by_product_and_location(
        db_session, product_id=product.id, location_id=wh.id
    )
    assert inv.quantity_on_hand == 75

    # 6. Negative inventory prevention
    with pytest.raises(ValueError, match="Cannot reduce stock below 0"):
        crud_inventory.adjust_stock(
            db_session,
            adjustment=StockAdjustmentRequest(
                product_id=product.id,
                location_id=wh.id,
                adjustment_type=InvTransactionType.ADJUSTMENT,
                quantity_change=-100,
                reason="Invalid deduction test"
            )
        )


def test_crud_sales_order_and_return_flow(db_session: Session):
    """Test complete sales checkout and return flow with inventory updates."""
    # Setup Role, User, Location, Product
    role = crud_role.create(
        db_session,
        obj_in=RoleCreate(name="POS_OPERATOR", permissions={"pos": ["all"]})
    )
    cashier = crud_user.create(
        db_session,
        obj_in=UserCreate(
            username="cashier_pos",
            email="pos@example.com",
            password="CashierPass123!",
            full_name="POS Clerk",
            role_id=role.id
        )
    )
    location = crud_storage_location.create(
        db_session,
        obj_in=StorageLocationCreate(code="STORE-FRONT", name="Store Front Checkout")
    )
    product = crud_product.create(
        db_session,
        obj_in=ProductCreate(
            sku="BEV-COLA-330ML",
            name="Sparkling Cola 330ml Can",
            cost_price=Decimal("6000.00"),
            selling_price=Decimal("12000.00"),
            tax_rate=Decimal("0.1000"),  # 10% VAT
            initial_quantity=20,
            initial_location_id=location.id
        )
    )

    # 1. Successful Sales Order Checkout (buying 3 cans)
    order_in = SalesOrderCreate(
        location_id=location.id,
        payment_method=PaymentMethod.CASH,
        discount_amount=Decimal("2000.00"),  # 2,000 VND discount voucher
        items=[
            SalesOrderItemCreate(
                product_id=product.id,
                quantity=3,
                unit_price=Decimal("12000.00"),
                discount_pct=Decimal("0.0000"),
                tax_rate=Decimal("0.1000")
            )
        ]
    )

    order = crud_sales_order.create_order(
        db_session, order_in=order_in, cashier_id=cashier.id
    )

    assert order.id is not None
    assert order.order_number.startswith("ORD-")
    # Subtotal: 3 * 12,000 = 36,000
    assert order.subtotal == Decimal("36000.00")
    # Tax: 36,000 * 10% = 3,600
    assert order.tax_amount == Decimal("3600.00")
    # Total: 36,000 - 2,000 + 3,600 = 37,600
    assert order.total_amount == Decimal("37600.00")

    # Inventory must be reduced from 20 to 17
    inv = crud_inventory.get_by_product_and_location(
        db_session, product_id=product.id, location_id=location.id
    )
    assert inv.quantity_on_hand == 17

    # 2. Insufficient Inventory Checkout should fail
    with pytest.raises(ValueError, match="Insufficient inventory"):
        crud_sales_order.create_order(
            db_session,
            order_in=SalesOrderCreate(
                location_id=location.id,
                items=[
                    SalesOrderItemCreate(
                        product_id=product.id,
                        quantity=100,  # Only 17 available
                        unit_price=Decimal("12000.00")
                    )
                ]
            ),
            cashier_id=cashier.id
        )

    # 3. Process Return (Customer returns 1 can with restock)
    ret_in = ReturnCreate(
        original_order_id=order.id,
        reason="Customer bought too many cans",
        items=[
            ReturnItemCreate(
                product_id=product.id,
                quantity=1,
                restocked=True
            )
        ]
    )

    ret = crud_return.create_return(
        db_session,
        return_in=ret_in,
        processed_by=cashier.id,
        restock_location_id=location.id
    )

    assert ret.id is not None
    assert ret.return_number.startswith("RET-")
    # 1 item refund: 12,000 + 10% tax = 13,200
    assert ret.total_refund == Decimal("13200.00")

    # Inventory must increase back to 18 (17 + 1)
    inv = crud_inventory.get_by_product_and_location(
        db_session, product_id=product.id, location_id=location.id
    )
    assert inv.quantity_on_hand == 18
