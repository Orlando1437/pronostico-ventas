from datetime import date

from sqlalchemy import Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Producto(Base):
    __tablename__ = "productos"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    sku: Mapped[str] = mapped_column(String(20), unique=True)
    nombre: Mapped[str] = mapped_column(String(150))
    categoria: Mapped[str] = mapped_column(String(60), index=True)
    precio_lista: Mapped[float] = mapped_column(Numeric(10, 2, asdecimal=False))
    fecha_lanzamiento: Mapped[date]
    fecha_baja: Mapped[date | None]
