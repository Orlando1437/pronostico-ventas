from datetime import date, datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, DateTime, Index, String, Text, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Estado(StrEnum):
    EN_PROCESO = "EN_PROCESO"
    COMPLETADO = "COMPLETADO"
    ERROR = "ERROR"


class Entrenamiento(Base):
    __tablename__ = "entrenamientos"
    __table_args__ = (
        CheckConstraint("estado IN ('EN_PROCESO', 'COMPLETADO', 'ERROR')", name="estado"),
        # La propia base garantiza que solo haya uno en proceso, aunque lleguen dos peticiones a la vez.
        Index("uq_entrenamientos_en_proceso", "estado", unique=True,
              postgresql_where=text("estado = 'EN_PROCESO'")),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    modelo: Mapped[str] = mapped_column(String(40))
    estado: Mapped[str] = mapped_column(String(20))
    ultima_semana: Mapped[date | None]
    horizonte: Mapped[int]
    metricas: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True))
    importancia: Mapped[list | None] = mapped_column(JSONB(none_as_null=True))
    segundos: Mapped[float | None]
    error: Mapped[str | None] = mapped_column(Text)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    terminado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
