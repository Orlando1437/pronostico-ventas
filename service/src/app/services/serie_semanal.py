"""Pasa las ventas diarias a un panel semanal (una fila por producto, tienda y semana).

Semanas de lunes a domingo. La columna clave es `demanda`: las unidades vendidas corregidas por los
días sin stock. Si una semana tuvo 2 de 7 días sin stock, la demanda estimada es unidades * 7/5;
si tuvo 5 o más días sin stock, no se puede estimar y queda vacía (NaN). Así el modelo no aprende
que "no había" significa "nadie quería".
"""

from datetime import date, timedelta

import numpy as np
import pandas as pd

from app.utils.calendario import EVENTOS, es_feriado, eventos_comerciales

DIAS_MIN_CON_STOCK = 3
LLAVE = ["producto_id", "tienda_id"]


def lunes(fecha: date) -> date:
    return fecha - timedelta(days=fecha.weekday())


def semana_del_anio(semana: date) -> int:
    """Semana ISO, pero la 53 cuenta como la 1.

    Algunos años (2026) tienen semana ISO 53: la del 28 dic al 3 ene. No existe en los años anteriores,
    así que el modelo la confundía con la semana de Navidad y pronosticaba casi el doble. Esa semana
    contiene el 1 de enero, igual que la semana 1 de los otros años, que es su equivalente real.
    """
    numero = semana.isocalendar()[1]
    return 1 if numero == 53 else numero


def armar_panel(ventas: pd.DataFrame) -> pd.DataFrame:
    """ventas: fecha, tienda_id, producto_id, unidades, descuento_pct, sin_stock (diario)."""
    df = ventas.copy()
    df["fecha"] = pd.to_datetime(df["fecha"])
    df["semana"] = df["fecha"] - pd.to_timedelta(df["fecha"].dt.day_of_week, unit="D")
    df["con_stock"] = 1 - df["sin_stock"].astype(int)
    semanal = (
        df.groupby(LLAVE + ["semana"], as_index=False)
        .agg(unidades=("unidades", "sum"), dias_activos=("fecha", "size"),
             dias_con_stock=("con_stock", "sum"), descuento=("descuento_pct", "mean"))
    )
    semanal["dias_sin_stock"] = semanal["dias_activos"] - semanal["dias_con_stock"]
    # Unidades vendidas en los días con stock (los días sin stock venden 0 por definición).
    factor = semanal["dias_activos"] / semanal["dias_con_stock"].where(semanal["dias_con_stock"] >= DIAS_MIN_CON_STOCK)
    semanal["demanda"] = semanal["unidades"] * factor
    # Semanas incompletas por lanzamiento o baja: se lleva a 7 días para que sean comparables.
    semanal["demanda"] = semanal["demanda"] * 7 / semanal["dias_activos"]
    return semanal.sort_values(LLAVE + ["semana"]).reset_index(drop=True)


def calendario_semanal(desde: date, hasta: date) -> pd.DataFrame:
    """Por semana: feriados y qué parte de la semana cae en cada fecha comercial (0 a 1)."""
    filas = []
    semana = lunes(desde)
    while semana <= hasta:
        dias = [semana + timedelta(days=i) for i in range(7)]
        fila = {"semana": pd.Timestamp(semana), "feriados": sum(es_feriado(d) for d in dias),
                "semana_anio": semana_del_anio(semana),
                # Mes del jueves (decide a qué mes "pertenece" la semana); la semana 1 siempre es enero.
                "mes": 1 if semana_del_anio(semana) == 1 else (semana + timedelta(days=3)).month}
        for evento in EVENTOS:
            dentro = 0
            for d in dias:
                ini, fin = eventos_comerciales(d.year)[evento]
                dentro += ini <= d <= fin
            fila[f"ev_{evento}"] = dentro / 7
        # Días de la semana en la recta final de Navidad (15-24 dic) y en la semana muerta (25-31 dic).
        fila["navidad_final"] = sum(d.month == 12 and 15 <= d.day <= 24 for d in dias) / 7
        fila["post_navidad"] = sum((d.month == 12 and d.day >= 25) or (d.month == 1 and d.day == 1) for d in dias) / 7
        filas.append(fila)
        semana += timedelta(days=7)
    return pd.DataFrame(filas)


def promociones_semanales(promos: pd.DataFrame, tiendas: list[int], desde: date, hasta: date) -> pd.DataFrame:
    """Descuento medio planificado por producto, tienda y semana (incluye semanas futuras).

    promos: producto_id, tienda_id (NaN = todas), fecha_inicio, fecha_fin, descuento_pct.
    """
    if promos.empty:
        return pd.DataFrame(columns=LLAVE + ["semana", "descuento_plan"])
    filas = []
    inicio, fin = pd.Timestamp(lunes(desde)), pd.Timestamp(hasta)
    for p in promos.itertuples(index=False):
        ini, ter = max(pd.Timestamp(p.fecha_inicio), inicio), min(pd.Timestamp(p.fecha_fin), fin)
        if ini > ter:
            continue
        aplica = tiendas if pd.isna(p.tienda_id) else [int(p.tienda_id)]
        for d in pd.date_range(ini, ter, freq="D"):
            for t in aplica:
                filas.append((p.producto_id, t, d, p.descuento_pct))
    diario = pd.DataFrame(filas, columns=LLAVE + ["fecha", "descuento_pct"])
    diario = diario.groupby(LLAVE + ["fecha"], as_index=False)["descuento_pct"].max()
    diario["semana"] = diario["fecha"] - pd.to_timedelta(diario["fecha"].dt.day_of_week, unit="D")
    semanal = diario.groupby(LLAVE + ["semana"], as_index=False)["descuento_pct"].sum()
    semanal["descuento_plan"] = semanal["descuento_pct"] / 7
    return semanal.drop(columns="descuento_pct")


def completar_semanas(panel: pd.DataFrame, hasta: pd.Timestamp) -> pd.DataFrame:
    """Rejilla completa por serie (desde su primera semana hasta `hasta`), con huecos en NaN."""
    partes = []
    for (prod, tienda), grupo in panel.groupby(LLAVE):
        semanas = pd.date_range(grupo["semana"].min(), hasta, freq="7D")
        base = pd.DataFrame({"producto_id": prod, "tienda_id": tienda, "semana": semanas})
        partes.append(base.merge(grupo, on=LLAVE + ["semana"], how="left"))
    return pd.concat(partes, ignore_index=True)


def wape(real: np.ndarray, pred: np.ndarray) -> float:
    total = float(np.sum(np.abs(real)))
    return float(np.sum(np.abs(real - pred)) / total) if total else float("nan")
