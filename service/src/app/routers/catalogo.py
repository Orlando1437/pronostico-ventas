from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.dependencies.database import get_db
from app.routers.parametros import SIN_CONTROL
from app.schemas.catalogo import ProductoRead, TiendaRead
from app.services import catalogo_service

router = APIRouter(prefix="/api", tags=["Catálogo"])


@router.get("/tiendas", response_model=list[TiendaRead], summary="Tiendas")
def tiendas(db: Session = Depends(get_db)):
    return catalogo_service.tiendas(db)


@router.get("/productos", response_model=list[ProductoRead], summary="Productos")
def productos(categoria: str | None = Query(None, max_length=60, pattern=SIN_CONTROL), db: Session = Depends(get_db)):
    return catalogo_service.productos(db, categoria)


@router.get("/categorias", response_model=list[str], summary="Categorías")
def categorias(db: Session = Depends(get_db)):
    return catalogo_service.categorias(db)
