from typing import Optional, List
from uuid import UUID
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.crud.base import CRUDBase
from app.models.inventory import (
    Category, Product, StorageLocation, Inventory, InventoryTransaction, InvTransactionType
)
from app.schemas.inventory import (
    CategoryCreate, CategoryUpdate,
    ProductCreate, ProductUpdate,
    StorageLocationCreate,
    StockAdjustmentRequest
)


class CRUDCategory(CRUDBase[Category, CategoryCreate, CategoryUpdate]):
    def get_by_name(self, db: Session, *, name: str) -> Optional[Category]:
        stmt = select(Category).where(Category.name == name)
        return db.scalars(stmt).first()

    def get_root_categories(self, db: Session) -> List[Category]:
        stmt = select(Category).where(Category.parent_id == None, Category.is_active == True)
        return list(db.scalars(stmt).all())


class CRUDStorageLocation(CRUDBase[StorageLocation, StorageLocationCreate, StorageLocationCreate]):
    def get_by_code(self, db: Session, *, code: str) -> Optional[StorageLocation]:
        stmt = select(StorageLocation).where(StorageLocation.code == code)
        return db.scalars(stmt).first()


class CRUDProduct(CRUDBase[Product, ProductCreate, ProductUpdate]):
    def get_by_sku(self, db: Session, *, sku: str) -> Optional[Product]:
        stmt = select(Product).where(Product.sku == sku, Product.is_deleted == False)
        return db.scalars(stmt).first()

    def get_by_barcode(self, db: Session, *, barcode: str) -> Optional[Product]:
        stmt = select(Product).where(Product.barcode == barcode, Product.is_deleted == False)
        return db.scalars(stmt).first()

    def create(self, db: Session, *, obj_in: ProductCreate, user_id: Optional[UUID] = None) -> Product:
        product_data = obj_in.model_dump()
        initial_qty = product_data.pop("initial_quantity", 0)
        initial_loc_id = product_data.pop("initial_location_id", None)

        product = Product(**product_data)
        db.add(product)
        db.flush()

        if initial_qty and initial_qty > 0 and initial_loc_id:
            inv = Inventory(
                product_id=product.id,
                location_id=initial_loc_id,
                quantity_on_hand=initial_qty,
                quantity_reserved=0,
                reorder_point=10,
                reorder_quantity=50
            )
            db.add(inv)

            tx = InventoryTransaction(
                product_id=product.id,
                location_id=initial_loc_id,
                transaction_type=InvTransactionType.RECEIPT,
                quantity=initial_qty,
                reference_type="INITIAL_STOCK",
                notes="Initial inventory setup",
                created_by=user_id
            )
            db.add(tx)

        db.commit()
        db.refresh(product)
        return product


class CRUDInventory:
    def get_by_product_and_location(
        self, db: Session, *, product_id: UUID, location_id: UUID
    ) -> Optional[Inventory]:
        stmt = select(Inventory).where(
            Inventory.product_id == product_id,
            Inventory.location_id == location_id
        )
        return db.scalars(stmt).first()

    def get_by_product(self, db: Session, *, product_id: UUID) -> List[Inventory]:
        stmt = select(Inventory).where(Inventory.product_id == product_id)
        return list(db.scalars(stmt).all())

    def get_low_stock(self, db: Session, *, location_id: Optional[UUID] = None) -> List[Inventory]:
        stmt = select(Inventory).where(Inventory.quantity_on_hand <= Inventory.reorder_point)
        if location_id:
            stmt = stmt.where(Inventory.location_id == location_id)
        return list(db.scalars(stmt).all())

    def adjust_stock(
        self, db: Session, *, adjustment: StockAdjustmentRequest, user_id: Optional[UUID] = None
    ) -> Inventory:
        inv = self.get_by_product_and_location(
            db, product_id=adjustment.product_id, location_id=adjustment.location_id
        )

        if not inv:
            inv = Inventory(
                product_id=adjustment.product_id,
                location_id=adjustment.location_id,
                quantity_on_hand=0,
                quantity_reserved=0
            )
            db.add(inv)
            db.flush()

        new_quantity = inv.quantity_on_hand + adjustment.quantity_change
        if new_quantity < 0:
            raise ValueError(
                f"Cannot reduce stock below 0. Current on hand: {inv.quantity_on_hand}, Requested change: {adjustment.quantity_change}"
            )

        inv.quantity_on_hand = new_quantity
        inv.last_counted_at = datetime.now(timezone.utc)

        tx = InventoryTransaction(
            product_id=adjustment.product_id,
            location_id=adjustment.location_id,
            transaction_type=adjustment.adjustment_type,
            quantity=adjustment.quantity_change,
            reference_id=adjustment.reference_id,
            reference_type="STOCK_ADJUSTMENT",
            notes=adjustment.reason,
            created_by=user_id
        )
        db.add(tx)
        db.commit()
        db.refresh(inv)
        return inv


crud_category = CRUDCategory(Category)
crud_storage_location = CRUDStorageLocation(StorageLocation)
crud_product = CRUDProduct(Product)
crud_inventory = CRUDInventory()
