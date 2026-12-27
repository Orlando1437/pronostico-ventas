from datetime import date

from sqlalchemy import ForeignKey, Index, SmallInteger
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Pronostico(Base):
    __tablename__ = "pronosticos"
    __table_args__ = (Index(None, "entrenamiento_id", "semana"),)

    entrenamiento_id: Mapped[int] = mapped_column(
        ForeignKey("entrenamientos.id", ondelete="CASCADE"), primary_key=True)
    producto_id: Mapped[int] = mapped_column(ForeignKey("productos.id"), primary_key=True)
    tienda_id: Mapped[int] = mapped_column(ForeignKey("tiendas.id"), primary_key=True)
    semana: Mapped[date] = mapped_column(primary_key=True)
    h: Mapped[int] = mapped_column(SmallInteger)
    p10: Mapped[float]
    p50: Mapped[float]
    p90: Mapped[float]
    descuento_plan: Mapped[float]  # de 0 a 1
