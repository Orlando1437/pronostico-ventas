"""Medición con períodos pasados (backtest de origen móvil).

Se "vuelve al pasado": se elige una semana de origen, se entrena solo con lo anterior, se
pronostican las 12 semanas siguientes y se compara con lo que de verdad se vendió. Se repite con
varios orígenes y se promedia. Solo se mide en semanas limpias (completas y sin días sin stock),
porque ahí la venta real sí es la demanda.
"""

import time

import numpy as np
import pandas as pd

from app.services.modelos import HORIZONTE_MAX, MODELOS, Datos

ORIGENES = 8
SEPARACION = 4  # semanas entre orígenes


def origenes_backtest(d: Datos, cantidad: int = ORIGENES, horizonte: int = HORIZONTE_MAX) -> list[int]:
    ultimo = d.n_obs - 1 - horizonte
    return sorted(ultimo - SEPARACION * k for k in range(cantidad))


def backtest(d: Datos, nombres: list[str], horizonte: int = HORIZONTE_MAX,
             origenes: list[int] | None = None, fabricas: dict | None = None) -> pd.DataFrame:
    """`fabricas` permite construir algún modelo con otra configuración (p. ej. menos rondas)."""
    origenes = origenes or origenes_backtest(d, horizonte=horizonte)
    fabricas = MODELOS | (fabricas or {})
    filas = []
    for nombre in nombres:
        for o in origenes:
            modelo = fabricas[nombre]()
            inicio = time.perf_counter()
            modelo.ajustar(d, o)
            pred = modelo.predecir(d, o, horizonte)
            segundos = time.perf_counter() - inicio
            vigentes = d.activo[:, o]
            for h in range(1, horizonte + 1):
                t = o + h
                medir = vigentes & d.limpio[:, t]
                k = np.flatnonzero(medir)
                filas.append(pd.DataFrame({
                    "modelo": nombre, "origen": d.semanas[o], "h": h, "serie": k,
                    "real": d.demanda[k, t], "p50": pred["p50"][k, h - 1],
                    "p10": pred.get("p10", np.full_like(pred["p50"], np.nan))[k, h - 1],
                    "p90": pred.get("p90", np.full_like(pred["p50"], np.nan))[k, h - 1],
                    "segundos": segundos,
                }))
    return pd.concat(filas, ignore_index=True)


def resumir(res: pd.DataFrame) -> pd.DataFrame:
    def metricas(g: pd.DataFrame) -> pd.Series:
        real, pred = g["real"].to_numpy(), g["p50"].to_numpy()
        total = real.sum()
        dentro = ((g["real"] >= g["p10"]) & (g["real"] <= g["p90"])).mean() if g["p10"].notna().any() else np.nan
        return pd.Series({
            "wape": np.abs(real - pred).sum() / total,
            "mae": np.abs(real - pred).mean(),
            "sesgo": (pred - real).sum() / total,
            "cobertura_80": dentro,
            "n": len(g),
        })
    return res.groupby("modelo").apply(metricas, include_groups=False).sort_values("wape")


def por_horizonte(res: pd.DataFrame) -> pd.DataFrame:
    def w(g: pd.DataFrame) -> float:
        return np.abs(g["real"] - g["p50"]).sum() / g["real"].sum()
    return res.groupby(["modelo", "h"]).apply(w, include_groups=False).unstack("h")
