import logging

from fastapi import Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.responses import problema
from app.exceptions.base import AppException

logger = logging.getLogger(__name__)


def app_exception_handler(request: Request, exc: AppException):
    return problema(request, exc.http_status, exc.message, exc.codigo, exc.titulo)


def http_exception_handler(request: Request, exc: StarletteHTTPException):
    conocidos = {404: ("La ruta solicitada no existe.", "RUTA_NO_ENCONTRADA"),
                 405: ("Método no permitido.", "METODO_NO_PERMITIDO")}
    mensaje, codigo = conocidos.get(exc.status_code, (str(exc.detail), "SOLICITUD_INVALIDA"))
    return problema(request, exc.status_code, mensaje, codigo)


def validation_exception_handler(request: Request, exc: RequestValidationError):
    # Sin "input" ni "ctx": repetirían lo enviado (hasta megas) y un NaN ahí convertía el 422 en 500.
    errores = jsonable_encoder([{k: e[k] for k in ("type", "loc", "msg") if k in e} for e in exc.errors()])
    primero = errores[0] if errores else {}
    campo = ".".join(str(p) for p in primero.get("loc", []) if p not in ("body", "query", "path"))
    mensaje = primero.get("msg", "Datos no válidos.").removeprefix("Value error, ")
    if campo:
        mensaje = f"{campo}: {mensaje}"
    return problema(request, 422, mensaje, "DATOS_INVALIDOS", "Datos inválidos", {"errores": errores})


def integrity_error_handler(request: Request, exc: IntegrityError):
    logger.exception("Error de integridad en %s %s", request.method, request.url.path)
    return problema(request, 409, "No se pudo guardar el registro.", "CONFLICTO", "Conflicto")


def generic_exception_handler(request: Request, exc: Exception):
    logger.exception("Error no controlado en %s %s", request.method, request.url.path)
    return problema(request, 500, "Error interno del servidor.", "ERROR_INTERNO")
