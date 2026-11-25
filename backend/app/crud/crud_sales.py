import uuid
from typing import Optional, List
from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import select, func, or_
from app.crud.base import CRUDBase
from app.crud.crud_crm import crud_customer
from app.models.crm import Customer
from app.models.sales import (
    SalesOrder, SalesOrderItem, Return, ReturnItem, Payment, OrderStatus, PaymentMethod, ReturnStatus
)
from app.models.inventory import Product, Inventory, InventoryTransaction, InvTransactionType
from app.schemas.sales import SalesOrderCreate, ReturnCreate


class CRUDSalesOrder(CRUDBase[SalesOrder, SalesOrderCreate, SalesOrderCreate]):
    def get_by_order_number(self, db: Session, *, order_number: str) -> Optional[SalesOrder]:
        stmt = select(SalesOrder).where(SalesOrder.order_number == order_number)
        return db.scalars(stmt).first()

    def get_with_details(self, db: Session, *, id: uuid.UUID) -> Optional[SalesOrder]:
        stmt = (
            select(SalesOrder)
            .options(
                joinedload(SalesOrder.customer),
                joinedload(SalesOrder.cashier),
                joinedload(SalesOrder.location),
                joinedload(SalesOrder.items).joinedload(SalesOrderItem.product),
            )
            .where(SalesOrder.id == id)
        )
        return db.scalars(stmt).unique().first()

    def search_orders(
        self,
        db: Session,
        *,
        search: Optional[str] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[List[SalesOrder], int]:
        stmt = (
            select(SalesOrder)
            .outerjoin(Customer, SalesOrder.customer_id == Customer.id)
            .options(
                joinedload(SalesOrder.customer),
                joinedload(SalesOrder.cashier),
                joinedload(SalesOrder.location),
                joinedload(SalesOrder.items).joinedload(SalesOrderItem.product),
            )
        )
        count_stmt = select(func.count(SalesOrder.id)).outerjoin(
            Customer, SalesOrder.customer_id == Customer.id
        )

        if search:
            pattern = f"%{search.strip()}%"
            cond = or_(
                SalesOrder.order_number.ilike(pattern),
                SalesOrder.notes.ilike(pattern),
                SalesOrder.payment_reference.ilike(pattern),
                Customer.code.ilike(pattern),
                Customer.phone.ilike(pattern),
                Customer.first_name.ilike(pattern),
                Customer.last_name.ilike(pattern),
            )
            stmt = stmt.where(cond)
            count_stmt = count_stmt.where(cond)

        stmt = stmt.order_by(SalesOrder.created_at.desc()).offset(skip).limit(limit)
        orders = list(db.scalars(stmt).unique().all())
        total = db.scalar(count_stmt) or 0
        return orders, total

    def create_order(
        self, db: Session, *, order_in: SalesOrderCreate, cashier_id: uuid.UUID
    ) -> SalesOrder:
        # Generate human-readable unique order number
        today_str = datetime.now(timezone.utc).strftime("%Y%m%d")
        short_id = uuid.uuid4().hex[:6].upper()
        order_number = f"ORD-{today_str}-{short_id}"

        subtotal_sum = Decimal("0.00")
        tax_sum = Decimal("0.00")

        resolved_customer_id = order_in.customer_id
        if not resolved_customer_id and order_in.customer_phone and order_in.customer_phone.strip():
            matched_customer = crud_customer.get_by_phone_any(db, phone=order_in.customer_phone)
            if not matched_customer:
                raise ValueError(
                    f"Không tìm thấy khách hàng với số điện thoại '{order_in.customer_phone.strip()}'"
                )
            resolved_customer_id = matched_customer.id

        db_order = SalesOrder(
            order_number=order_number,
            customer_id=resolved_customer_id,
            cashier_id=cashier_id,
            location_id=order_in.location_id,
            status=OrderStatus.COMPLETED,
            payment_method=order_in.payment_method,
            payment_reference=order_in.payment_reference,
            notes=order_in.notes,
            discount_amount=order_in.discount_amount
        )
        db.add(db_order)
        db.flush()

        for item_in in order_in.items:
            product = db.get(Product, item_in.product_id)
            if not product or product.is_deleted:
                raise ValueError(f"Product {item_in.product_id} not found or inactive")

            # Check inventory if location provided
            if order_in.location_id:
                inv = db.scalars(
                    select(Inventory).where(
                        Inventory.product_id == item_in.product_id,
                        Inventory.location_id == order_in.location_id
                    )
                ).first()

                if not inv or inv.quantity_on_hand < item_in.quantity:
                    avail = inv.quantity_on_hand if inv else 0
                    raise ValueError(
                        f"Insufficient inventory for product '{product.name}' (SKU: {product.sku}). Available: {avail}, requested: {item_in.quantity}"
                    )

                # Deduct inventory
                inv.quantity_on_hand -= item_in.quantity

                # Record transaction
                tx = InventoryTransaction(
                    product_id=item_in.product_id,
                    location_id=order_in.location_id,
                    transaction_type=InvTransactionType.SALE,
                    quantity=-item_in.quantity,
                    unit_cost=product.cost_price,
                    reference_id=str(db_order.id),
                    reference_type="SALES_ORDER",
                    notes=f"Order {order_number}",
                    created_by=cashier_id
                )
                db.add(tx)

            # Item financial calculations
            base_item_price = item_in.unit_price * item_in.quantity
            item_discount = base_item_price * item_in.discount_pct
            net_item_price = base_item_price - item_discount
            item_tax = net_item_price * item_in.tax_rate
            item_subtotal = net_item_price + item_tax

            subtotal_sum += net_item_price
            tax_sum += item_tax

            db_item = SalesOrderItem(
                order_id=db_order.id,
                product_id=item_in.product_id,
                quantity=item_in.quantity,
                unit_price=item_in.unit_price,
                unit_cost=product.cost_price,  # freeze snapshot of cost price at sale
                discount_pct=item_in.discount_pct,
                tax_rate=item_in.tax_rate,
                subtotal=item_subtotal
            )
            db.add(db_item)

        db_order.subtotal = subtotal_sum
        db_order.tax_amount = tax_sum
        db_order.total_amount = max(Decimal("0.00"), subtotal_sum - order_in.discount_amount + tax_sum)

        if db_order.total_amount > Decimal("0.00"):
            db.add(
                Payment(
                    order_id=db_order.id,
                    method=order_in.payment_method,
                    amount=db_order.total_amount,
                    reference=order_in.payment_reference,
                    status="CAPTURED",
                    created_by=cashier_id,
                )
            )

        db.commit()
        db.refresh(db_order)
        return db_order


class CRUDReturn(CRUDBase[Return, ReturnCreate, ReturnCreate]):
    def get_by_return_number(self, db: Session, *, return_number: str) -> Optional[Return]:
        stmt = select(Return).where(Return.return_number == return_number)
        return db.scalars(stmt).first()

    def create_return(
        self,
        db: Session,
        *,
        return_in: ReturnCreate,
        processed_by: uuid.UUID,
        restock_location_id: Optional[uuid.UUID] = None
    ) -> Return:
        original_order = db.get(SalesOrder, return_in.original_order_id)
        if not original_order:
            raise ValueError(f"Sales order {return_in.original_order_id} not found")

        today_str = datetime.now(timezone.utc).strftime("%Y%m%d")
        short_id = uuid.uuid4().hex[:6].upper()
        return_number = f"RET-{today_str}-{short_id}"

        total_refund = Decimal("0.00")

        # Map order items by product_id
        order_item_map = {item.product_id: item for item in original_order.items}

        db_return = Return(
            return_number=return_number,
            original_order_id=original_order.id,
            customer_id=original_order.customer_id,
            processed_by=processed_by,
            reason=return_in.reason,
            status=ReturnStatus.COMPLETED
        )
        db.add(db_return)
        db.flush()

        for ret_item in return_in.items:
            orig_item = order_item_map.get(ret_item.product_id)
            if not orig_item:
                raise ValueError(f"Product {ret_item.product_id} was not in original order {original_order.order_number}")

            if ret_item.quantity > orig_item.quantity:
                raise ValueError(
                    f"Return quantity {ret_item.quantity} exceeds ordered quantity {orig_item.quantity} for product {ret_item.product_id}"
                )

            item_refund = orig_item.unit_price * ret_item.quantity * (1 - orig_item.discount_pct) * (1 + orig_item.tax_rate)
            total_refund += item_refund

            db_ret_item = ReturnItem(
                return_id=db_return.id,
                original_item_id=orig_item.id,
                product_id=ret_item.product_id,
                location_id=restock_location_id if ret_item.restocked else None,
                quantity=ret_item.quantity,
                unit_price=orig_item.unit_price,
                restocked=ret_item.restocked
            )
            db.add(db_ret_item)

            # Restock inventory if requested
            if ret_item.restocked and restock_location_id:
                inv = db.scalars(
                    select(Inventory).where(
                        Inventory.product_id == ret_item.product_id,
                        Inventory.location_id == restock_location_id
                    )
                ).first()

                if inv:
                    inv.quantity_on_hand += ret_item.quantity
                    tx = InventoryTransaction(
                        product_id=ret_item.product_id,
                        location_id=restock_location_id,
                        transaction_type=InvTransactionType.RETURN,
                        quantity=ret_item.quantity,
                        reference_id=str(db_return.id),
                        reference_type="RETURN",
                        notes=f"Return {return_number}",
                        created_by=processed_by
                    )
                    db.add(tx)

        db_return.total_refund = total_refund
        db.commit()
        db.refresh(db_return)
        return db_return


crud_sales_order = CRUDSalesOrder(SalesOrder)
crud_return = CRUDReturn(Return)
