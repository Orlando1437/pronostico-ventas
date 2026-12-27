import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core import config
from app.core.database import SessionLocal
from app.dependencies.database import get_db
from app.exceptions.base import AppException
from app.exceptions.handlers import (
    app_exception_handler,
    generic_exception_handler,
    http_exception_handler,
    integrity_error_handler,
    validation_exception_handler,
)
from app.routers import catalogo, entrenamientos, pronosticos
from app.services import entrenamiento_service

logging.basicConfig(level=logging.INFO, format="%(levelname)s [%(name)s] %(message)s")


@asynccontextmanager
async def lifespan(_: FastAPI):
    if config.ENTRENAMIENTO_AL_ARRANCAR:
        with SessionLocal() as db:
            pendiente = entrenamiento_service.recuperar_al_arrancar(db)
        if pendiente:
            entrenamiento_service.lanzar_en_hilo(pendiente, True)
    yield


app = FastAPI(
    title=config.APP_NAME,
    description=(
        "Pronóstico de ventas semanal por producto y tienda (datos ficticios), con rango p10-p90. "
        "Los errores siguen el RFC 9457."
    ),
    version="1.0.0",
    redirect_slashes=False,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=False,  # no hay cookies ni sesiones
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_exception_handler(AppException, app_exception_handler)
app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(IntegrityError, integrity_error_handler)
app.add_exception_handler(Exception, generic_exception_handler)

app.include_router(catalogo.router)
app.include_router(entrenamientos.router)
app.include_router(pronosticos.router)


@app.get("/health", tags=["Estado"], summary="Estado del servicio y de la base")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok"}
