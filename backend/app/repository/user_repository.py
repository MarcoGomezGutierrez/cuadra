from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User


def first(db: Session) -> User | None:
    return db.scalars(select(User)).first()


def get(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def add(db: Session, user: User) -> User:
    db.add(user)
    return user
