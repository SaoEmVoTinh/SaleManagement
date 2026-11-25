import re
from datetime import datetime, timezone
from typing import Optional, List
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import func, or_, select
from app.crud.base import CRUDBase
from app.models.crm import Customer, CustomerInteraction
from app.schemas.crm import CustomerCreate, CustomerUpdate, CustomerInteractionCreate


def normalize_phone(phone: Optional[str]) -> Optional[str]:
    """Normalize phone number into E.164-like format (VN leading 0 -> +84)."""
    if not phone:
        return None
    digits = re.sub(r"[\s\-.()]", "", phone.strip())
    if not digits:
        return None
    if digits.startswith("0") and len(digits) >= 9:
        return f"+84{digits[1:]}"
    return digits[:20]


class CRUDCustomer(CRUDBase[Customer, CustomerCreate, CustomerUpdate]):
    def search_multi(
        self,
        db: Session,
        *,
        search: Optional[str] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> tuple[List[Customer], int]:
        filters = [Customer.is_deleted.is_(False)]
        if search:
            for term in search.split():
                pattern = f"%{term}%"
                filters.append(
                    or_(
                        Customer.code.ilike(pattern),
                        Customer.first_name.ilike(pattern),
                        Customer.last_name.ilike(pattern),
                        Customer.email.ilike(pattern),
                        Customer.phone.ilike(pattern),
                    )
                )

        statement = (
            select(Customer)
            .where(*filters)
            .order_by(Customer.last_name, Customer.first_name, Customer.id)
            .offset(skip)
            .limit(limit)
        )
        count_statement = select(func.count(Customer.id)).where(*filters)
        customers = list(db.scalars(statement).all())
        total = db.scalar(count_statement) or 0
        return customers, total

    def create(self, db: Session, *, obj_in: CustomerCreate) -> Customer:
        data = obj_in.model_dump()
        data["phone_normalized"] = normalize_phone(data.get("phone"))
        if data.get("marketing_consent") or data.get("data_processing_consent"):
            data["consent_updated_at"] = datetime.now(timezone.utc)
        db_obj = Customer(**data)
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def get_by_code(self, db: Session, *, code: str) -> Optional[Customer]:
        stmt = select(Customer).where(Customer.code == code, Customer.is_deleted == False)
        return db.scalars(stmt).first()

    def get_by_phone(self, db: Session, *, phone: str) -> Optional[Customer]:
        stmt = select(Customer).where(Customer.phone == phone, Customer.is_deleted == False)
        return db.scalars(stmt).first()

    def get_by_phone_any(self, db: Session, *, phone: str) -> Optional[Customer]:
        """Lookup active customer by raw phone or E.164 normalized phone."""
        raw = phone.strip()
        if not raw:
            return None
        norm = normalize_phone(raw)
        cond = Customer.phone == raw
        if norm:
            cond = or_(Customer.phone == raw, Customer.phone_normalized == norm)
        stmt = select(Customer).where(cond, Customer.is_deleted == False)
        return db.scalars(stmt).first()

    def add_loyalty_points(
        self, db: Session, *, customer_id: UUID, points: int
    ) -> Optional[Customer]:
        customer = self.get(db, id=customer_id)
        if customer:
            customer.loyalty_points += points
            db.add(customer)
            db.commit()
            db.refresh(customer)
        return customer


class CRUDCustomerInteraction(CRUDBase[CustomerInteraction, CustomerInteractionCreate, CustomerInteractionCreate]):
    def get_by_customer(
        self, db: Session, *, customer_id: UUID
    ) -> List[CustomerInteraction]:
        stmt = select(CustomerInteraction).where(
            CustomerInteraction.customer_id == customer_id
        ).order_by(CustomerInteraction.created_at.desc())
        return list(db.scalars(stmt).all())


crud_customer = CRUDCustomer(Customer)
crud_customer_interaction = CRUDCustomerInteraction(CustomerInteraction)
