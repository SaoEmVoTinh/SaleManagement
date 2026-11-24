from typing import Optional, Union, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.crud.base import CRUDBase
from app.models.auth import User, Role
from app.schemas.auth import UserCreate, UserUpdate, RoleCreate, RoleUpdate
from app.core.security import get_password_hash, verify_password


class CRUDRole(CRUDBase[Role, RoleCreate, RoleUpdate]):
    def get_by_name(self, db: Session, *, name: str) -> Optional[Role]:
        stmt = select(Role).where(Role.name == name)
        return db.scalars(stmt).first()


class CRUDUser(CRUDBase[User, UserCreate, UserUpdate]):
    def get_by_email(self, db: Session, *, email: str) -> Optional[User]:
        stmt = select(User).where(User.email == email, User.is_deleted == False)
        return db.scalars(stmt).first()

    def get_by_username(self, db: Session, *, username: str) -> Optional[User]:
        stmt = select(User).where(User.username == username, User.is_deleted == False)
        return db.scalars(stmt).first()

    def create(self, db: Session, *, obj_in: UserCreate) -> User:
        user_data = obj_in.model_dump()
        raw_password = user_data.pop("password")
        hashed_password = get_password_hash(raw_password)
        db_user = User(**user_data, hashed_password=hashed_password)
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        return db_user

    def authenticate(self, db: Session, *, username: str, password: str) -> Optional[User]:
        user = self.get_by_username(db, username=username)
        if not user:
            # Also allow logging in with email
            user = self.get_by_email(db, email=username)
        if not user:
            return None
        if not user.is_active:
            return None
        if not verify_password(password, user.hashed_password):
            return None
        return user

    def update_password(self, db: Session, *, db_user: User, new_password: str) -> User:
        db_user.hashed_password = get_password_hash(new_password)
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        return db_user


crud_role = CRUDRole(Role)
crud_user = CRUDUser(User)
