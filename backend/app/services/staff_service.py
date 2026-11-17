"""Door-staff accounts: created and switched on/off by an admin.

A staff account can only check tickets at the door (see api/routes/door.py);
every other admin endpoint refuses it because it is not role 'admin'.
"""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.core.security import hash_password
from app.models.user import User
from app.schemas.user import StaffCreate, StaffUpdate


def list_staff(db: Session) -> list[User]:
    return list(db.scalars(select(User).where(User.role == "staff").order_by(User.created_at.desc(), User.id.desc())))


def create_staff(db: Session, data: StaffCreate) -> User:
    if db.scalar(select(User).where(User.email == data.email)):
        raise ConflictError("An account with this e-mail already exists.")
    user = User(
        full_name=data.full_name,
        email=data.email,
        password_hash=hash_password(data.password),
        role="staff",
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ConflictError("An account with this e-mail already exists.")
    db.refresh(user)
    return user


def update_staff(db: Session, user_id: int, data: StaffUpdate) -> User:
    user = db.get(User, user_id)
    if user is None or user.role != "staff":
        raise NotFoundError("Door-staff account not found.")
    user.is_active = data.is_active
    db.commit()
    db.refresh(user)
    return user
