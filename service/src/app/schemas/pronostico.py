from datetime import date

from pydantic import BaseModel


class ProductoResumido(BaseModel):
    id: int
    nombre: str
    categoria: str


class TiendaResumida(BaseModel):
    id: int
    nombre: str


class SemanaHistoria(BaseModel):
    semana: date
    unidades: int
    demanda: float | None
    dias_sin_stock: int
    descuento: float


class SemanaPronostico(BaseModel):
    semana: date
    p10: float
    p50: float
    p90: float
    descuento_plan: float


class SerieRead(BaseModel):
    entrenamiento_id: int
    producto: ProductoResumido
    tienda: TiendaResumida | None
    historia: list[SemanaHistoria]
    pronostico: list[SemanaPronostico]
    rango_aproximado: bool


class FilaResumen(BaseModel):
    id: int | None
    nombre: str
    categoria: str | None
    p50: float
    p10: float
    p90: float
    mismo_periodo_anio_pasado: int | None
    variacion: float | None


class ResumenRead(BaseModel):
    entrenamiento_id: int
    desde: date
    hasta: date
    agrupar: str
    filas: list[FilaResumen]
