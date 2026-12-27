from datetime import date

from sqlalchemy import ForeignKey, Index, Numeric, SmallInteger
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class VentaDiaria(Base):
    __tablename__ = "ventas_diarias"
    # La clave (fecha, tienda, producto) sirve para rangos de fechas; este índice, para una serie.
    __table_args__ = (Index(None, "producto_id", "tienda_id", "fecha"),)

    fecha: Mapped[date] = mapped_column(primary_key=True)
    tienda_id: Mapped[int] = mapped_column(ForeignKey("tiendas.id"), primary_key=True)
    producto_id: Mapped[int] = mapped_column(ForeignKey("productos.id"), primary_key=True)
    unidades: Mapped[int]
    precio_unitario: Mapped[float] = mapped_column(Numeric(10, 2, asdecimal=False))
    descuento_pct: Mapped[int] = mapped_column(SmallInteger)
    sin_stock: Mapped[bool]
