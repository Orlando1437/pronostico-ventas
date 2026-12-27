"""Entrenamiento en segundo plano: lee de PostgreSQL, mide los modelos, entrena y guarda el pronóstico."""

import logging
import threading
import time
from collections.abc import Callable
from contextlib import AbstractContextManager
from datetime import UTC, datetime
from functools import partial

import numpy as np
import pandas as pd
from sqlalchemy import insert, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core import config
from app.core.database import SessionLocal
from app.exceptions.pronosticos import EntrenamientoEnProcesoException, EntrenamientoNoEncontradoException
from app.models.entrenamiento import Entrenamiento, Estado
from app.models.producto import Producto
from app.models.promocion import Promocion
from app.models.pronostico import Pronostico
from app.models.tienda import Tienda
from app.models.venta import VentaDiaria
from app.services.evaluacion import backtest, origenes_backtest, resumir
from app.services.modelos import HORIZONTE_MAX, MODELOS, PRIMER_ORIGEN, Datos, LightGBMGlobal, preparar

logger = logging.getLogger(__name__)

AbrirSesion = Callable[[], AbstractContextManager[Session]]


def _tabla(db: Session, *columnas) -> pd.DataFrame:
    resultado = db.execute(select(*columnas).order_by(*columnas[:3]))
    return pd.DataFrame(resultado.all(), columns=list(resultado.keys()))


def leer_datos(db: Session) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Ventas, productos, tiendas y promociones con los nombres de columna que espera `preparar`."""
    v, p = VentaDiaria, Promocion
    ventas = _tabla(db, v.fecha, v.tienda_id, v.producto_id, v.unidades, v.descuento_pct, v.sin_stock)
    productos = _tabla(db, Producto.id.label("producto_id"), Producto.categoria)
    tiendas = _tabla(db, Tienda.id.label("tienda_id"), Tienda.tipo)
    promos = _tabla(db, p.producto_id, p.tienda_id, p.fecha_inicio, p.fecha_fin, p.descuento_pct)
    return ventas, productos, tiendas, promos


def medir(d: Datos, rondas: int, cantidad: int) -> dict:
    """Backtest de los 4 modelos, listo para guardar en `metricas`."""
    # Cada origen necesita historia anterior suficiente para tener ejemplos de entrenamiento.
    origenes = [o for o in origenes_backtest(d, cantidad) if o > PRIMER_ORIGEN + HORIZONTE_MAX]
    if not origenes:
        raise ValueError("No hay historia suficiente para medir los modelos con períodos pasados.")
    resumen = resumir(backtest(d, list(MODELOS), origenes=origenes,
                               fabricas={"lightgbm": partial(LightGBMGlobal, rondas=rondas)}))

    def numero(valor) -> float | None:
        return round(float(valor), 4) if np.isfinite(valor) else None

    return {
        "origenes": [d.semanas[o].date().isoformat() for o in origenes],
        "modelos": [
            {"modelo": nombre, "descripcion": MODELOS[nombre].descripcion,
             **{m: numero(fila[m]) for m in ("wape", "mae", "sesgo", "cobertura_80")}}
            for nombre, fila in resumen.iterrows()
        ],
    }


def calcular_pronostico(d: Datos, origen: int, rondas: int) -> tuple[list[dict], list[dict]]:
    """Entrena con lo conocido hasta `origen` y pronostica las 12 semanas siguientes.

    Devuelve las filas del pronóstico (solo de series a la venta en `origen`) y la importancia.
    """
    modelo = LightGBMGlobal(rondas=rondas)
    modelo.ajustar(d, origen)
    pred = modelo.predecir(d, origen, HORIZONTE_MAX)
    productos = d.series["producto_id"].to_numpy()
    tiendas = d.series["tienda_id"].to_numpy()
    filas = []
    for k in np.flatnonzero(d.activo[:, origen]):
        for h in range(1, HORIZONTE_MAX + 1):
            filas.append({
                "producto_id": int(productos[k]), "tienda_id": int(tiendas[k]),
                "semana": d.semanas[origen + h].date(), "h": h,
                **{q: float(pred[q][k, h - 1]) for q in ("p10", "p50", "p90")},
                "descuento_plan": float(d.descuento[k, origen + h]),
            })
    importancia = [{"variable": v, "peso": p} for v, p in modelo.importancia()]
    return filas, importancia


def obtener(db: Session, entrenamiento_id: int) -> Entrenamiento:
    entrenamiento = db.get(Entrenamiento, entrenamiento_id)
    if entrenamiento is None:
        raise EntrenamientoNoEncontradoException()
    return entrenamiento


def listar(db: Session, limite: int) -> list[Entrenamiento]:
    return list(db.scalars(select(Entrenamiento).order_by(Entrenamiento.id.desc()).limit(limite)))


def crear(db: Session) -> Entrenamiento:
    """Registra un entrenamiento EN_PROCESO. El índice único de la base impide que haya dos."""
    nuevo = Entrenamiento(modelo=LightGBMGlobal.nombre, estado=Estado.EN_PROCESO, horizonte=HORIZONTE_MAX)
    db.add(nuevo)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise EntrenamientoEnProcesoException() from error
    db.refresh(nuevo)
    return nuevo


def ejecutar(entrenamiento_id: int, con_backtest: bool, abrir_sesion: AbrirSesion = SessionLocal) -> None:
    """Hace el entrenamiento completo con su propia sesión. Si algo falla, queda en ERROR."""
    inicio = time.perf_counter()
    with abrir_sesion() as db:
        try:
            ventas, productos, tiendas, promos = leer_datos(db)
            db.commit()  # no dejar una transacción abierta mientras se calcula
            if ventas.empty:
                raise ValueError("No hay ventas cargadas.")
            d = preparar(ventas, productos, tiendas, promos)
            origen = d.n_obs - 1
            # Medias de ventanas vacías (productos nuevos) dan NaN con avisos de numpy: se silencian.
            with np.errstate(divide="ignore", invalid="ignore"):
                metricas = medir(d, config.ENTRENAMIENTO_RONDAS, config.BACKTEST_ORIGENES) if con_backtest else None
                filas, importancia = calcular_pronostico(d, origen, config.ENTRENAMIENTO_RONDAS)

            # El pronóstico y el estado COMPLETADO se guardan juntos: o todo o nada.
            db.execute(insert(Pronostico), [{"entrenamiento_id": entrenamiento_id, **f} for f in filas])
            _terminar(db, entrenamiento_id, inicio, estado=Estado.COMPLETADO, metricas=metricas,
                      importancia=importancia, ultima_semana=d.semanas[origen].date())
            logger.info("Entrenamiento %s completado en %.1f s", entrenamiento_id, time.perf_counter() - inicio)
        except Exception as error:
            logger.exception("Falló el entrenamiento %s", entrenamiento_id)
            db.rollback()
            _terminar(db, entrenamiento_id, inicio, estado=Estado.ERROR,
                      error=f"{type(error).__name__}: {error}"[:500])


def _terminar(db: Session, entrenamiento_id: int, inicio: float, **valores) -> None:
    db.execute(update(Entrenamiento).where(Entrenamiento.id == entrenamiento_id).values(
        terminado_en=datetime.now(UTC), segundos=round(time.perf_counter() - inicio, 1), **valores))
    db.commit()


def lanzar_en_hilo(entrenamiento_id: int, con_backtest: bool) -> threading.Thread:
    hilo = threading.Thread(target=ejecutar, args=(entrenamiento_id, con_backtest),
                            name=f"entrenamiento-{entrenamiento_id}", daemon=True)
    hilo.start()
    return hilo


def recuperar_al_arrancar(db: Session) -> int | None:
    """Cierra los entrenamientos que quedaron a medias y, si no hay ninguno completado, crea uno (devuelve su id)."""
    db.execute(update(Entrenamiento).where(Entrenamiento.estado == Estado.EN_PROCESO).values(
        estado=Estado.ERROR, error="interrumpido", terminado_en=datetime.now(UTC)))
    db.commit()
    hay = db.scalar(select(Entrenamiento.id).where(Entrenamiento.estado == Estado.COMPLETADO).limit(1))
    return None if hay else crear(db).id
