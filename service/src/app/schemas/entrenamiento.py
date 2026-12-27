from datetime import UTC, date, datetime

from pydantic import BaseModel, ConfigDict, field_validator


class EntrenamientoCrear(BaseModel):
    model_config = ConfigDict(extra="forbid")

    con_backtest: bool = True


class MetricaModelo(BaseModel):
    modelo: str
    descripcion: str
    wape: float | None
    mae: float | None
    sesgo: float | None
    cobertura_80: float | None


class Metricas(BaseModel):
    origenes: list[date]
    modelos: list[MetricaModelo]


class Importancia(BaseModel):
    variable: str
    peso: float


class EntrenamientoRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    estado: str
    modelo: str
    ultima_semana: date | None
    horizonte: int
    creado_en: datetime
    terminado_en: datetime | None
    segundos: float | None
    error: str | None
    metricas: Metricas | None
    importancia: list[Importancia] | None

    @field_validator("creado_en", "terminado_en")
    @classmethod
    def _en_utc(cls, valor: datetime | None) -> datetime | None:
        return valor.astimezone(UTC).replace(microsecond=0) if valor else None
