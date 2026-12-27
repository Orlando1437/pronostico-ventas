from datetime import date

from pydantic import BaseModel, ConfigDict, Field, computed_field


class TiendaRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    ciudad: str
    tipo: str


class ProductoRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sku: str
    nombre: str
    categoria: str
    precio_lista: float
    fecha_baja: date | None = Field(exclude=True)

    @computed_field
    @property
    def vigente(self) -> bool:
        return self.fecha_baja is None
