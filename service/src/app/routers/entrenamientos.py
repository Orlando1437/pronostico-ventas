from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.orm import Session

from app.dependencies.database import get_db
from app.dependencies.entrenamiento import Lanzador, get_lanzador
from app.schemas.entrenamiento import EntrenamientoCrear, EntrenamientoRead
from app.services import entrenamiento_service

router = APIRouter(prefix="/api/entrenamientos", tags=["Entrenamientos"])


@router.post("", response_model=EntrenamientoRead, status_code=status.HTTP_202_ACCEPTED,
             summary="Lanzar un entrenamiento en segundo plano")
def crear(cuerpo: EntrenamientoCrear | None = None, db: Session = Depends(get_db),
          lanzar: Lanzador = Depends(get_lanzador)):
    nuevo = entrenamiento_service.crear(db)
    respuesta = EntrenamientoRead.model_validate(nuevo)  # antes de lanzar: siempre "EN_PROCESO"
    lanzar(nuevo.id, (cuerpo or EntrenamientoCrear()).con_backtest)
    return respuesta


@router.get("", response_model=list[EntrenamientoRead], summary="Entrenamientos, el más reciente primero")
def listar(limite: int = Query(10, ge=1, le=100), db: Session = Depends(get_db)):
    return entrenamiento_service.listar(db, limite)


@router.get("/{entrenamiento_id}", response_model=EntrenamientoRead, summary="Un entrenamiento")
def obtener(entrenamiento_id: int = Path(ge=1, le=2_147_483_647), db: Session = Depends(get_db)):
    return entrenamiento_service.obtener(db, entrenamiento_id)
