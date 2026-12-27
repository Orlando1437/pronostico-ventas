"""Formato de los errores: "Problem Details" del RFC 9457 (application/problem+json).

Además de los campos del estándar (type, title, status, detail, instance) se agrega `code`,
que identifica el error para quien consume la API. Las respuestas correctas van sin envoltura.
"""
from http import HTTPStatus

from fastapi import Request
from fastapi.responses import JSONResponse

from app.core.config import ERRORES_URL_BASE

PROBLEM_JSON = "application/problem+json"


def problema(
    request: Request,
    http_status: int,
    detalle: str,
    codigo: str,
    titulo: str | None = None,
    extra: dict | None = None,
) -> JSONResponse:
    contenido = {
        "type": f"{ERRORES_URL_BASE}:{codigo}",
        "title": titulo or HTTPStatus(http_status).phrase,
        "status": http_status,
        "detail": detalle,
        "code": codigo,
        "instance": request.url.path,
        **(extra or {}),
    }
    return JSONResponse(status_code=http_status, content=contenido, media_type=PROBLEM_JSON)
