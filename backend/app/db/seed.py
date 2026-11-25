"""Seed script to populate initial roles, admin user, storage locations, and default categories."""
import logging
from decimal import Decimal
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.database import SessionLocal, engine, Base
from app.core.security import get_password_hash
from app.models import (
    Role, User, Category, StorageLocation
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def _initial_admin_password() -> str:
    is_local_development = (
        settings.ENVIRONMENT in ("development", "testing")
        and settings.sync_database_url.startswith("sqlite")
    )
    if is_local_development:
        return "1111"

    password = settings.INITIAL_ADMIN_PASSWORD
    if not password or len(password) < 12:
        raise ValueError(
            "Set INITIAL_ADMIN_PASSWORD to a value of at least 12 characters "
            "before seeding a non-local database."
        )
    return password


DEFAULT_ROLES = [
    {
        "name": "ADMIN",
        "description": "System administrator with full access to all modules and configurations",
        "permissions": {"all": True}
    },
    {
        "name": "STORE_MANAGER",
        "description": "Store manager overseeing POS, inventory, purchasing, customer lookup, and analytics",
        "permissions": {
            "pos": ["view", "create", "update", "refund", "void"],
            "inventory": ["view", "create", "update", "adjust", "transfer"],
            "purchasing": ["view", "create", "update", "approve", "receive"],
            "crm": ["view"],
            "reports": ["view", "export"]
        }
    },
    {
        "name": "CASHIER",
        "description": "Cashier staff processing checkout and returns",
        "permissions": {
            "pos": ["create", "refund_request"],
            "inventory": ["lookup"]
        }
    },
    {
        "name": "WAREHOUSE_STAFF",
        "description": "Warehouse and stock receiving staff",
        "permissions": {
            "inventory": ["view", "count", "transfer", "adjust"],
            "purchasing": ["view", "receive"]
        }
    },
    {
        "name": "DATA_ANALYST",
        "description": "Business intelligence and data analyst with read-only access to analytics",
        "permissions": {
            "reports": ["view", "export", "schedule"],
            "analytics": ["view", "forecast", "segmentation"]
        }
    }
]

DEFAULT_LOCATIONS = [
    {"code": "MAIN-WH", "name": "Central Warehouse", "description": "Primary receiving and storage facility"},
    {"code": "STORE-01", "name": "Store Front 01", "description": "Main retail sales floor and quick-pick shelf"}
]

DEFAULT_CATEGORIES = [
    {"name": "Food & Beverage", "description": "Packaged food, dry snacks, and beverages"},
    {"name": "Electronics & Accessories", "description": "Consumer gadgets, cables, and accessories"},
    {"name": "Household & Care", "description": "Cleaning supplies, personal care, and household items"}
]


def seed_database(db: Session = None) -> None:
    should_close = False
    if db is None:
        db = SessionLocal()
        should_close = True

    try:
        # 1. Seed Roles
        role_map = {}
        for r_data in DEFAULT_ROLES:
            existing = db.query(Role).filter(Role.name == r_data["name"]).first()
            if not existing:
                role = Role(
                    name=r_data["name"],
                    description=r_data["description"],
                    permissions=r_data["permissions"]
                )
                db.add(role)
                db.flush()
                role_map[r_data["name"]] = role
                logger.info(f"Created role: {role.name}")
            else:
                role_map[r_data["name"]] = existing

        # 2. Seed Default Admin User
        admin_role = role_map.get("ADMIN")
        if admin_role:
            admin_user = db.query(User).filter(User.username == "admin").first()
            if not admin_user:
                admin_user = User(
                    username="admin",
                    email="admin@retailstore.vn",
                    hashed_password=get_password_hash(_initial_admin_password()),
                    full_name="System Administrator",
                    role_id=admin_role.id,
                    is_active=True
                )
                db.add(admin_user)
                logger.info("Created initial admin user.")

        # 3. Seed Default Storage Locations
        for loc_data in DEFAULT_LOCATIONS:
            existing = db.query(StorageLocation).filter(StorageLocation.code == loc_data["code"]).first()
            if not existing:
                loc = StorageLocation(
                    code=loc_data["code"],
                    name=loc_data["name"],
                    description=loc_data["description"],
                    is_active=True
                )
                db.add(loc)
                logger.info(f"Created storage location: {loc.code}")

        # 4. Seed Default Categories
        for cat_data in DEFAULT_CATEGORIES:
            existing = db.query(Category).filter(Category.name == cat_data["name"]).first()
            if not existing:
                cat = Category(
                    name=cat_data["name"],
                    description=cat_data["description"],
                    is_active=True
                )
                db.add(cat)
                logger.info(f"Created category: {cat.name}")

        db.commit()
        logger.info("Database seeding completed successfully.")
    except Exception as e:
        db.rollback()
        logger.error(f"Error during seeding: {e}")
        raise
    finally:
        if should_close:
            db.close()


if __name__ == "__main__":
    seed_database()
