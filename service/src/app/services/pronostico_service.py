"""Lectura de pronósticos: la serie de un producto y el resumen agrupado."""

from datetime import date, timedelta

import numpy as np
import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.exceptions.pronosticos import (FechasFueraDelPronosticoException, ProductoNoEncontradoException,
                                        SinEntrenamientoException, TiendaNoEncontradaException)
from app.models.entrenamiento import Entrenamiento, Estado
from app.models.producto import Producto
from app.models.pronostico import Pronostico
from app.models.tienda import Tienda
from app.models.venta import VentaDiaria
from app.services import entrenamiento_service
from app.services.serie_semanal import armar_panel, lunes

SEMANAS_POR_DEFECTO = 4


def _entrenamiento(db: Session, entrenamiento_id: int | None) -> Entrenamiento:
    """El entrenamiento pedido o, si no se indica, el último completado."""
    if entrenamiento_id is None:
        elegido = db.scalar(select(Entrenamiento).where(Entrenamiento.estado == Estado.COMPLETADO)
                            .order_by(Entrenamiento.id.desc()).limit(1))
    else:
        elegido = entrenamiento_service.obtener(db, entrenamiento_id)
    if elegido is None or elegido.estado != Estado.COMPLETADO:
        raise SinEntrenamientoException()
    return elegido


def _tienda(db: Session, tienda_id: int | None) -> Tienda | None:
    if tienda_id is None:
        return None
    tienda = db.get(Tienda, tienda_id)
    if tienda is None:
        raise TiendaNoEncontradaException()
    return tienda


def _marco(db: Session, consulta) -> pd.DataFrame:
    resultado = db.execute(consulta)
    return pd.DataFrame(resultado.all(), columns=list(resultado.keys()))


def combinar_rango(filas: pd.DataFrame, por: str) -> pd.DataFrame:
    """Suma pronósticos. El p50 se suma; las distancias al p10 y al p90 se combinan en cuadratura.

    Supone que los errores son independientes entre las celdas que se suman.
    """
    g = filas.assign(bajo=(filas["p50"] - filas["p10"]) ** 2, alto=(filas["p90"] - filas["p50"]) ** 2)
    g = g.groupby(por)[["p50", "bajo", "alto"]].sum()
    return pd.DataFrame({"p10": g["p50"] - np.sqrt(g["bajo"]), "p50": g["p50"], "p90": g["p50"] + np.sqrt(g["alto"])})


def _historia(db: Session, producto_id: int, tienda_id: int | None, ultima: date, semanas: int) -> list[dict]:
    desde = ultima - timedelta(weeks=semanas - 1)
    v = VentaDiaria
    consulta = select(v.fecha, v.tienda_id, v.producto_id, v.unidades, v.descuento_pct, v.sin_stock).where(
        v.producto_id == producto_id, v.fecha >= desde, v.fecha <= ultima + timedelta(days=6))
    if tienda_id is not None:
        consulta = consulta.where(v.tienda_id == tienda_id)
    ventas = _marco(db, consulta)
    if ventas.empty:
        return []
    semanal = armar_panel(ventas).groupby("semana").agg(
        unidades=("unidades", "sum"), demanda=("demanda", "sum"), con_demanda=("demanda", "count"),
        tiendas=("tienda_id", "size"), dias_sin_stock=("dias_sin_stock", "max"), descuento=("descuento", "mean"))
    return [{
        "semana": semana.date(),
        "unidades": int(f.unidades),
        # Si a alguna tienda no se le puede estimar, la suma quedaría corta: se deja vacía.
        "demanda": round(float(f.demanda), 2) if f.con_demanda == f.tiendas else None,
        "dias_sin_stock": int(f.dias_sin_stock),
        "descuento": round(float(f.descuento) / 100, 4),
    } for semana, f in zip(semanal.index, semanal.itertuples(index=False))]


def serie(db: Session, producto_id: int, tienda_id: int | None, semanas_historia: int,
          entrenamiento_id: int | None) -> dict:
    producto = db.get(Producto, producto_id)
    if producto is None:
        raise ProductoNoEncontradoException()
    tienda = _tienda(db, tienda_id)
    entrenamiento = _entrenamiento(db, entrenamiento_id)

    p = Pronostico
    consulta = select(p.semana, p.p10, p.p50, p.p90, p.descuento_plan).where(
        p.entrenamiento_id == entrenamiento.id, p.producto_id == producto_id).order_by(p.semana, p.tienda_id)
    if tienda is not None:
        consulta = consulta.where(p.tienda_id == tienda.id)
    filas = _marco(db, consulta)
    pronostico = []
    if not filas.empty:
        # Con una sola tienda cada semana es una fila y la combinación devuelve los mismos valores.
        rango = combinar_rango(filas, "semana")
        descuento = filas.groupby("semana")["descuento_plan"].mean()
        pronostico = [{"semana": s, "p10": round(float(f.p10), 2), "p50": round(float(f.p50), 2),
                       "p90": round(float(f.p90), 2), "descuento_plan": round(float(descuento[s]), 4)}
                      for s, f in zip(rango.index, rango.itertuples(index=False))]
    return {
        "entrenamiento_id": entrenamiento.id,
        "producto": {"id": producto.id, "nombre": producto.nombre, "categoria": producto.categoria},
        "tienda": {"id": tienda.id, "nombre": tienda.nombre} if tienda else None,
        "historia": _historia(db, producto_id, tienda_id, entrenamiento.ultima_semana, semanas_historia),
        "pronostico": pronostico,
        "rango_aproximado": tienda is None,
    }


def _periodo(entrenamiento: Entrenamiento, desde: date | None, hasta: date | None) -> tuple[date, date]:
    """Lunes de la primera semana y domingo de la última. Una fecha cuenta por la semana que la contiene."""
    primera = entrenamiento.ultima_semana + timedelta(weeks=1)
    fin = entrenamiento.ultima_semana + timedelta(weeks=entrenamiento.horizonte, days=6)
    fuera = FechasFueraDelPronosticoException(
        f"El período debe estar entre {primera.isoformat()} y {fin.isoformat()}, con 'desde' antes que 'hasta'.")
    if any(f is not None and not primera <= f <= fin for f in (desde, hasta)):
        raise fuera
    if desde and hasta and desde > hasta:
        raise fuera
    inicio = lunes(desde) if desde else primera
    if hasta:
        final = lunes(hasta) + timedelta(days=6)
    else:
        final = min(inicio + timedelta(weeks=SEMANAS_POR_DEFECTO, days=-1), fin)
    if inicio > final:
        raise fuera
    return inicio, final


def resumen(db: Session, agrupar: str, desde: date | None, hasta: date | None, categoria: str | None,
            tienda_id: int | None, limite: int, entrenamiento_id: int | None) -> dict:
    tienda = _tienda(db, tienda_id)
    entrenamiento = _entrenamiento(db, entrenamiento_id)
    inicio, final = _periodo(entrenamiento, desde, hasta)

    def filtrar(consulta, tabla):
        if categoria:
            consulta = consulta.where(Producto.categoria == categoria)
        if tienda is not None:
            consulta = consulta.where(tabla.tienda_id == tienda.id)
        return consulta

    clave = {"producto": Producto.id, "categoria": Producto.categoria, "tienda": Tienda.id}[agrupar]

    p = Pronostico
    consulta = (select(clave.label("clave"), p.p10, p.p50, p.p90)
                .select_from(p).join(Producto, Producto.id == p.producto_id).join(Tienda, Tienda.id == p.tienda_id)
                .where(p.entrenamiento_id == entrenamiento.id, p.semana >= inicio, p.semana <= final)
                .order_by(p.producto_id, p.tienda_id, p.semana))
    filas = _marco(db, filtrar(consulta, p))
    salida = {"entrenamiento_id": entrenamiento.id, "desde": inicio, "hasta": final, "agrupar": agrupar, "filas": []}
    if filas.empty:
        return salida
    rango = combinar_rango(filas, "clave").sort_values("p50", ascending=False).head(limite)

    # Lo vendido en las mismas semanas, 52 semanas antes.
    v, un_anio = VentaDiaria, timedelta(weeks=52)
    base = (select(clave, func.sum(v.unidades))
            .select_from(v).join(Producto, Producto.id == v.producto_id).join(Tienda, Tienda.id == v.tienda_id)
            .where(v.fecha >= inicio - un_anio, v.fecha <= final - un_anio).group_by(clave))
    anterior = dict(db.execute(filtrar(base, v)).all())

    if agrupar == "producto":
        nombres = {i: (i, n, c) for i, n, c in db.execute(select(Producto.id, Producto.nombre, Producto.categoria))}
    elif agrupar == "tienda":
        nombres = {i: (i, n, None) for i, n in db.execute(select(Tienda.id, Tienda.nombre))}
    else:
        nombres = {c: (None, c, c) for c in rango.index}

    for valor, f in zip(rango.index.tolist(), rango.itertuples(index=False)):
        identificador, nombre, categoria_fila = nombres[valor]
        antes = anterior.get(valor)
        salida["filas"].append({
            "id": identificador, "nombre": nombre, "categoria": categoria_fila,
            "p50": round(float(f.p50), 2), "p10": round(float(f.p10), 2), "p90": round(float(f.p90), 2),
            "mismo_periodo_anio_pasado": None if antes is None else int(antes),
            "variacion": round(float(f.p50) / antes - 1, 4) if antes else None,
        })
    return salida
