from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.dependencies.database import get_db
from app.routers.parametros import SIN_CONTROL, Id, VacioEsNada
from app.schemas.pronostico import ResumenRead, SerieRead
from app.services import pronostico_service

router = APIRouter(prefix="/api/pronosticos", tags=["Pronósticos"])


@router.get("/serie", response_model=SerieRead, summary="Historia y pronóstico de un producto")
def serie(
    producto_id: Annotated[Id, Query()],
    tienda_id: Annotated[Id | None, VacioEsNada, Query()] = None,
    semanas_historia: Annotated[int, Query(ge=1, le=520)] = 52,
    entrenamiento_id: Annotated[Id | None, VacioEsNada, Query()] = None,
    db: Session = Depends(get_db),
):
    return pronostico_service.serie(db, producto_id, tienda_id, semanas_historia, entrenamiento_id)


@router.get("/resumen", response_model=ResumenRead, summary="Pronóstico sumado por producto, categoría o tienda")
def resumen(
    agrupar: Literal["producto", "categoria", "tienda"] = "producto",
    desde: Annotated[date | None, VacioEsNada, Query()] = None,
    hasta: Annotated[date | None, VacioEsNada, Query()] = None,
    categoria: Annotated[str | None, Query(max_length=60, pattern=SIN_CONTROL)] = None,
    tienda_id: Annotated[Id | None, VacioEsNada, Query()] = None,
    limite: Annotated[int, Query(ge=1, le=500)] = 20,
    entrenamiento_id: Annotated[Id | None, VacioEsNada, Query()] = None,
    db: Session = Depends(get_db),
):
    return pronostico_service.resumen(db, agrupar, desde, hasta, categoria, tienda_id, limite, entrenamiento_id)
