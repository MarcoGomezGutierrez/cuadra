from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    password_hash: Mapped[str]
    # Cambiar la contraseña sube la versión e invalida las sesiones anteriores.
    session_version: Mapped[int] = mapped_column(default=1)
