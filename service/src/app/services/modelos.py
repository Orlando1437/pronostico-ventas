"""Modelos de pronóstico semanal, de menor a mayor complejidad.

Todos trabajan sobre la misma matriz `Datos.demanda` (series x semanas) y responden lo mismo:
para un `origen` (última semana conocida) y un horizonte H, una predicción por serie y semana futura.
Un modelo nuevo solo vale si le gana a `naive_estacional` en la medición con períodos pasados.
"""

import warnings
from dataclasses import dataclass, field

import lightgbm as lgb
import numpy as np
import pandas as pd

from app.services.serie_semanal import (LLAVE, armar_panel, calendario_semanal, completar_semanas,
                                        promociones_semanales)

HORIZONTE_MAX = 12
EVENTOS_CLAVE = ("ev_black_friday", "ev_cyber_noviembre", "ev_dia_de_la_madre", "ev_dia_del_padre",
                 "ev_vuelta_a_clases", "navidad_final")


@dataclass
class Datos:
    series: pd.DataFrame            # una fila por serie: producto_id, tienda_id, categoria, tipo_tienda, inicio
    semanas: pd.DatetimeIndex       # semanas observadas + las H futuras
    n_obs: int                      # cuántas semanas tienen datos (las demás son futuro)
    demanda: np.ndarray             # [S, W] demanda estimada; NaN si no se conoce
    activo: np.ndarray              # [S, W] la serie estaba a la venta esa semana
    limpio: np.ndarray              # [S, W] semana completa y sin días sin stock (sirve para medir)
    descuento: np.ndarray           # [S, W] descuento planificado (0-1), también en semanas futuras
    calendario: pd.DataFrame        # una fila por semana (mismo orden que `semanas`)
    extra: dict = field(default_factory=dict)


def preparar(ventas: pd.DataFrame, productos: pd.DataFrame, tiendas: pd.DataFrame, promos: pd.DataFrame,
             horizonte: int = HORIZONTE_MAX) -> Datos:
    panel = armar_panel(ventas)
    ultima = panel["semana"].max()
    futuro = ultima + pd.Timedelta(weeks=horizonte)
    panel = completar_semanas(panel, ultima)
    semanas = pd.date_range(panel["semana"].min(), futuro, freq="7D")
    pos = {s: i for i, s in enumerate(semanas)}

    series = panel.groupby(LLAVE, as_index=False)["semana"].min().rename(columns={"semana": "inicio"})
    series = (series.merge(productos[["producto_id", "categoria"]], on="producto_id")
                    .merge(tiendas[["tienda_id", "tipo"]].rename(columns={"tipo": "tipo_tienda"}), on="tienda_id"))
    fila = {(p, t): i for i, (p, t) in enumerate(zip(series["producto_id"], series["tienda_id"]))}
    S, W = len(series), len(semanas)

    demanda = np.full((S, W), np.nan)
    activo = np.zeros((S, W), dtype=bool)
    limpio = np.zeros((S, W), dtype=bool)
    i = panel[LLAVE].apply(tuple, axis=1).map(fila).to_numpy()
    j = panel["semana"].map(pos).to_numpy()
    demanda[i, j] = panel["demanda"].to_numpy()
    activo[i, j] = panel["dias_activos"].notna().to_numpy()
    limpio[i, j] = ((panel["dias_activos"] == 7) & (panel["dias_sin_stock"] == 0)).to_numpy()

    descuento = np.zeros((S, W))
    plan = promociones_semanales(promos, tiendas["tienda_id"].tolist(), semanas[0].date(),
                                 (futuro + pd.Timedelta(days=6)).date())
    for p in plan.itertuples(index=False):
        k = fila.get((p.producto_id, p.tienda_id))
        if k is not None and p.semana in pos:
            descuento[k, pos[p.semana]] = p.descuento_plan / 100

    cal = calendario_semanal(semanas[0].date(), semanas[-1].date())
    return Datos(series=series, semanas=semanas, n_obs=pos[ultima] + 1, demanda=demanda, activo=activo,
                 limpio=limpio, descuento=descuento, calendario=cal.reset_index(drop=True))


def _media(m: np.ndarray, desde: int, hasta: int) -> np.ndarray:
    """Media por fila de las columnas [desde, hasta] ignorando NaN (NaN si no hay ninguna)."""
    desde = max(desde, 0)
    if hasta < desde:
        return np.full(m.shape[0], np.nan)
    bloque = m[:, desde:hasta + 1]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return np.nanmean(bloque, axis=1)


def _col(m: np.ndarray, k: int) -> np.ndarray:
    return m[:, k] if 0 <= k < m.shape[1] else np.full(m.shape[0], np.nan)


def series_vigentes(d: Datos, origen: int) -> np.ndarray:
    """Series que siguen a la venta en la semana de origen (las dadas de baja no se pronostican)."""
    return np.flatnonzero(d.activo[:, origen])


# ---------------------------------------------------------------- modelos base

class NaiveEstacional:
    """La misma semana del año pasado. Si no existe (producto nuevo), la media de las últimas 8."""
    nombre = "naive_estacional"
    descripcion = "Lo mismo que se vendió la misma semana del año pasado"

    def ajustar(self, d: Datos, origen: int) -> None:
        pass

    def predecir(self, d: Datos, origen: int, horizonte: int) -> dict[str, np.ndarray]:
        respaldo = _media(d.demanda, origen - 7, origen)
        pred = np.column_stack([_col(d.demanda, origen + h - 52) for h in range(1, horizonte + 1)])
        pred = np.where(np.isnan(pred), respaldo[:, None], pred)
        return {"p50": np.nan_to_num(pred)}


class MediaMovil:
    nombre = "media_movil_8"
    descripcion = "Promedio de las últimas 8 semanas, igual para todo el horizonte"

    def ajustar(self, d: Datos, origen: int) -> None:
        pass

    def predecir(self, d: Datos, origen: int, horizonte: int) -> dict[str, np.ndarray]:
        media = np.nan_to_num(_media(d.demanda, origen - 7, origen))
        return {"p50": np.repeat(media[:, None], horizonte, axis=1)}


class EstacionalAjustado:
    """La semana del año pasado, escalada por cuánto creció o cayó la serie desde entonces.

    Es el modelo estadístico clásico de esta lista: un índice estacional por categoría (lo que pesa
    cada semana del año, con dos años de historia para que sea estable) por el nivel actual de la serie.
    """
    nombre = "estacional_ajustado"
    descripcion = "Nivel actual de la serie por el peso de esa semana del año en su categoría"

    def ajustar(self, d: Datos, origen: int) -> None:
        # Índice estacional por categoría y semana: demanda de la categoría / su media móvil de 52 semanas.
        self.indice = {}
        cats = d.series["categoria"].to_numpy()
        for cat in np.unique(cats):
            total = np.nansum(d.demanda[cats == cat, :origen + 1], axis=0)
            suav = pd.Series(total).rolling(52, center=True, min_periods=26).mean().to_numpy()
            rel = total / suav
            semana_anio = d.calendario["semana_anio"].to_numpy()[:origen + 1]
            tabla = pd.Series(rel).groupby(semana_anio).median()
            self.indice[cat] = tabla.reindex(range(1, 54)).interpolate(limit_direction="both").to_numpy()

    def predecir(self, d: Datos, origen: int, horizonte: int) -> dict[str, np.ndarray]:
        semana_anio = d.calendario["semana_anio"].to_numpy()
        cats = d.series["categoria"].to_numpy()
        idx = np.vstack([self.indice[c] for c in cats])                     # [S, 53]
        ult = [origen - k for k in range(8)]
        nivel = np.nanmean(np.column_stack([d.demanda[:, k] / idx[:, semana_anio[k] - 1] for k in ult]), axis=1)
        pred = np.column_stack([nivel * idx[:, semana_anio[origen + h] - 1] for h in range(1, horizonte + 1)])
        return {"p50": np.nan_to_num(pred)}


# ---------------------------------------------------------------- LightGBM

PARAMS = {"learning_rate": 0.05, "num_leaves": 31, "min_data_in_leaf": 50, "feature_fraction": 0.8,
          "bagging_fraction": 0.8, "bagging_freq": 1, "lambda_l2": 1.0, "verbose": -1, "seed": 7}
RONDAS = 400
PRIMER_ORIGEN = 30  # semanas de historia mínima antes del primer ejemplo de entrenamiento


def caracteristicas(d: Datos, origen: int, h: int, filas: np.ndarray) -> tuple[pd.DataFrame, np.ndarray]:
    """Variables para pronosticar la semana origen+h desde `origen`, solo con lo conocido en `origen`.

    Las cantidades se dividen por la escala de la serie (su media de 13 semanas) para que un solo
    modelo sirva para un mouse que vende 50 por semana y una laptop que vende 2.
    """
    D = d.demanda[filas]
    t = origen + h
    m4, m8, m13, m26 = (_media(D, origen - w + 1, origen) for w in (4, 8, 13, 26))
    escala = np.where(np.isnan(m13), m4, m13)
    escala = np.maximum(np.nan_to_num(escala, nan=0.5), 0.5)
    hace_un_anio = _media(D, origen - 59, origen - 52)
    cal = d.calendario
    X = {
        "h": np.full(len(filas), h),
        "categoria": d.series["categoria"].to_numpy()[filas],
        "tienda_id": d.series["tienda_id"].to_numpy()[filas],
        "producto_id": d.series["producto_id"].to_numpy()[filas],
        "online": (d.series["tipo_tienda"].to_numpy()[filas] == "ONLINE").astype(int),
        "edad": origen - np.argmax(d.activo[filas], axis=1),
        "escala_log": np.log1p(escala),
        "lag1": _col(D, origen) / escala, "lag2": _col(D, origen - 1) / escala,
        "lag3": _col(D, origen - 2) / escala, "lag4": _col(D, origen - 3) / escala,
        "m4": m4 / escala, "m8": m8 / escala, "m26": m26 / escala,
        "tendencia_anual": np.divide(m8, hace_un_anio, out=np.full(len(filas), np.nan),
                                     where=hace_un_anio > 0),  # sin ventas hace un año: desconocida
        "est52": _col(D, t - 52) / escala,
        "est52_ventana": _media(D, t - 53, t - 51) / escala,
        "est104": _col(D, t - 104) / escala,
        "descuento": d.descuento[filas, t], "descuento_previo": d.descuento[filas, t - 1],
        "descuento_origen": d.descuento[filas, origen],
    }
    fila_cal = cal.iloc[t]
    for col in cal.columns.drop("semana"):
        X[col] = np.full(len(filas), fila_cal[col])
    if t - 52 >= 0:  # las fechas móviles (Semana Santa, Black Friday) caen en otra semana cada año
        for col in EVENTOS_CLAVE:
            X[f"{col}_hace52"] = np.full(len(filas), cal.iloc[t - 52][col])
    X = pd.DataFrame(X)
    X["categoria"] = X["categoria"].astype("category")
    return X, escala


class LightGBMGlobal:
    """Un solo modelo para todas las series y horizontes (estrategia directa: h es una variable más).

    Tres modelos en realidad: la mediana (p50) y los cuantiles 10 y 90, que forman el rango
    donde debería caer la venta 8 de cada 10 veces.
    """
    nombre = "lightgbm"
    descripcion = "Gradient boosting con historia reciente, misma semana del año pasado, calendario y promociones"
    # Con 0.10/0.90 nominales el rango acertó el 76 % en la medición; con 0.08/0.92, el 80 %
    # (los cuantiles de árboles suelen quedar angostos). Las claves siguen llamándose p10/p90.
    CUANTILES = {"p10": 0.08, "p50": 0.5, "p90": 0.92}

    def __init__(self, rondas: int = RONDAS):
        self.rondas = rondas
        self.modelos: dict[str, lgb.Booster] = {}
        self.columnas: list[str] = []

    def _ejemplos(self, d: Datos, origen_max: int, horizonte: int) -> tuple[pd.DataFrame, np.ndarray]:
        partes, objetivos = [], []
        for o in range(PRIMER_ORIGEN, origen_max):
            for h in range(1, horizonte + 1):
                t = o + h
                if t > origen_max:
                    break
                filas = np.flatnonzero(d.activo[:, o] & d.activo[:, t] & ~np.isnan(d.demanda[:, t]))
                if not len(filas):
                    continue
                X, escala = caracteristicas(d, o, h, filas)
                partes.append(X)
                objetivos.append(d.demanda[filas, t] / escala)
        X = pd.concat(partes, ignore_index=True)
        X["categoria"] = X["categoria"].astype("category")
        return X, np.concatenate(objetivos)

    def ajustar(self, d: Datos, origen: int, horizonte: int = HORIZONTE_MAX) -> None:
        X, y = self._ejemplos(d, origen, horizonte)
        self.columnas = list(X.columns)
        self.categorias = X["categoria"].cat.categories
        for nombre, alfa in self.CUANTILES.items():
            params = PARAMS | {"objective": "quantile", "alpha": alfa}
            conjunto = lgb.Dataset(X, y, categorical_feature=["categoria"], free_raw_data=False)
            self.modelos[nombre] = lgb.train(params, conjunto, num_boost_round=self.rondas)
        self.n_ejemplos = len(y)

    def predecir(self, d: Datos, origen: int, horizonte: int) -> dict[str, np.ndarray]:
        filas = np.arange(len(d.series))
        salida = {k: np.zeros((len(filas), horizonte)) for k in self.CUANTILES}
        for h in range(1, horizonte + 1):
            X, escala = caracteristicas(d, origen, h, filas)
            X["categoria"] = pd.Categorical(X["categoria"].astype(str), categories=self.categorias)
            X = X.reindex(columns=self.columnas)
            for nombre, modelo in self.modelos.items():
                salida[nombre][:, h - 1] = np.maximum(modelo.predict(X), 0) * escala
        # Los cuantiles se entrenan por separado y pueden cruzarse: se ordenan.
        orden = np.sort(np.stack([salida["p10"], salida["p50"], salida["p90"]]), axis=0)
        return {"p10": orden[0], "p50": orden[1], "p90": orden[2]}

    def importancia(self, top: int = 12) -> list[tuple[str, float]]:
        modelo = self.modelos["p50"]
        gan = modelo.feature_importance("gain")
        total = gan.sum() or 1
        pares = sorted(zip(modelo.feature_name(), gan / total), key=lambda x: -x[1])
        return [(n, round(float(g), 4)) for n, g in pares[:top]]


MODELOS = {m.nombre: m for m in (NaiveEstacional, MediaMovil, EstacionalAjustado, LightGBMGlobal)}
