import uuid
from typing import Optional, List
from datetime import datetime, timezone, date
from decimal import Decimal
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.crud.base import CRUDBase
from app.models.purchasing import Supplier, PurchaseOrder, PurchaseOrderItem, POStatus
from app.models.inventory import Product, Inventory, InventoryTransaction, InvTransactionType
from app.schemas.purchasing import SupplierCreate, SupplierUpdate, PurchaseOrderCreate


class CRUDSupplier(CRUDBase[Supplier, SupplierCreate, SupplierUpdate]):
    def get_by_code(self, db: Session, *, code: str) -> Optional[Supplier]:
        stmt = select(Supplier).where(Supplier.code == code, Supplier.is_deleted == False)
        return db.scalars(stmt).first()


class CRUDPurchaseOrder(CRUDBase[PurchaseOrder, PurchaseOrderCreate, PurchaseOrderCreate]):
    def create_po(
        self, db: Session, *, po_in: PurchaseOrderCreate, created_by: Optional[uuid.UUID] = None
    ) -> PurchaseOrder:
        today_str = datetime.now(timezone.utc).strftime("%Y%m%d")
        short_id = uuid.uuid4().hex[:6].upper()
        po_number = f"PO-{today_str}-{short_id}"

        total_amount = Decimal("0.00")
        db_po = PurchaseOrder(
            po_number=po_number,
            supplier_id=po_in.supplier_id,
            status=POStatus.DRAFT,
            order_date=po_in.order_date or date.today(),
            expected_date=po_in.expected_date,
            notes=po_in.notes,
            created_by=created_by
        )
        db.add(db_po)
        db.flush()

        for item_in in po_in.items:
            product = db.get(Product, item_in.product_id)
            if not product or product.is_deleted:
                raise ValueError(f"Product {item_in.product_id} not found or inactive")

            item_subtotal = item_in.unit_cost * item_in.quantity_ordered
            total_amount += item_subtotal

            db_item = PurchaseOrderItem(
                po_id=db_po.id,
                product_id=item_in.product_id,
                quantity_ordered=item_in.quantity_ordered,
                quantity_received=0,
                unit_cost=item_in.unit_cost,
                subtotal=item_subtotal
            )
            db.add(db_item)

        db_po.total_amount = total_amount
        db.commit()
        db.refresh(db_po)
        return db_po

    def receive_stock(
        self,
        db: Session,
        *,
        po_id: uuid.UUID,
        location_id: uuid.UUID,
        received_items: List[dict],
        received_by: Optional[uuid.UUID] = None
    ) -> PurchaseOrder:
        po = db.get(PurchaseOrder, po_id)
        if not po:
            raise ValueError(f"Purchase Order {po_id} not found")

        all_received = True

        for item_data in received_items:
            prod_id = uuid.UUID(str(item_data["product_id"]))
            qty_received = int(item_data["quantity_received"])

            # Find matching PO item
            po_item = next((i for i in po.items if i.product_id == prod_id), None)
            if not po_item:
                continue

            po_item.quantity_received += qty_received

            if po_item.quantity_received < po_item.quantity_ordered:
                all_received = False

            # Add to Inventory stock
            inv = db.scalars(
                select(Inventory).where(
                    Inventory.product_id == prod_id,
                    Inventory.location_id == location_id
                )
            ).first()

            if not inv:
                inv = Inventory(
                    product_id=prod_id,
                    location_id=location_id,
                    quantity_on_hand=0,
                    quantity_reserved=0
                )
                db.add(inv)
                db.flush()

            inv.quantity_on_hand += qty_received

            # Record Inventory transaction
            tx = InventoryTransaction(
                product_id=prod_id,
                location_id=location_id,
                transaction_type=InvTransactionType.RECEIPT,
                quantity=qty_received,
                reference_id=str(po.id),
                reference_type="PURCHASE_ORDER",
                notes=f"Received PO {po.po_number}",
                created_by=received_by
            )
            db.add(tx)

        po.status = POStatus.RECEIVED if all_received else POStatus.PARTIALLY_RECEIVED
        po.received_date = date.today()
        db.commit()
        db.refresh(po)
        return po


crud_supplier = CRUDSupplier(Supplier)
crud_purchase_order = CRUDPurchaseOrder(PurchaseOrder)
