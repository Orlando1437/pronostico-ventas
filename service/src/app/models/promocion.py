from datetime import date

from sqlalchemy import ForeignKey, SmallInteger
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Promocion(Base):
    __tablename__ = "promociones"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    producto_id: Mapped[int] = mapped_column(ForeignKey("productos.id"), index=True)
    tienda_id: Mapped[int | None] = mapped_column(ForeignKey("tiendas.id"))  # vacío = todas las tiendas
    fecha_inicio: Mapped[date]
    fecha_fin: Mapped[date]
    descuento_pct: Mapped[int] = mapped_column(SmallInteger)
