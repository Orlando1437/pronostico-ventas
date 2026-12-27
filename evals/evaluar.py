"""Mide todos los modelos con períodos pasados y guarda el resultado.

Además del error de cada modelo calcula el "piso": el error que tendría alguien que conociera la
demanda media verdadera (la que usó el generador antes de agregar ruido). Ningún modelo puede bajar
de ese piso, así que dice cuánto margen de mejora queda de verdad.

Uso (desde la raíz del repo):
    service/.venv/Scripts/python evals/evaluar.py --etiqueta "v1"
"""

import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "service" / "src"))
from app.services.evaluacion import backtest, origenes_backtest, por_horizonte, resumir  # noqa: E402
from app.services.modelos import MODELOS, preparar  # noqa: E402
from app.services.serie_semanal import LLAVE  # noqa: E402

DATOS = RAIZ / "datos"


def piso(d, res: pd.DataFrame) -> dict:
    """WAPE de usar la demanda media verdadera como pronóstico, en las mismas celdas medidas."""
    esperada = pd.read_csv(DATOS / "demanda_esperada.csv.gz", parse_dates=["fecha"])
    esperada["semana"] = esperada["fecha"] - pd.to_timedelta(esperada["fecha"].dt.weekday, unit="D")
    semanal = esperada.groupby(LLAVE + ["semana"], as_index=False)["media"].sum()
    series = d.series.reset_index().rename(columns={"index": "serie"})[["serie"] + LLAVE]
    celdas = res[res["modelo"] == res["modelo"].iloc[0]].copy()
    celdas["semana"] = celdas["origen"] + pd.to_timedelta(celdas["h"] * 7, unit="D")
    celdas = celdas.merge(series, on="serie").merge(semanal, on=LLAVE + ["semana"])
    real, media = celdas["real"].to_numpy(), celdas["media"].to_numpy()
    return {"wape": float(np.abs(real - media).sum() / real.sum()), "n": len(celdas)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--etiqueta", default="")
    parser.add_argument("--modelos", default=",".join(MODELOS))
    args = parser.parse_args()

    d = preparar(pd.read_csv(DATOS / "ventas_diarias.csv.gz"), pd.read_csv(DATOS / "productos.csv"),
                 pd.read_csv(DATOS / "tiendas.csv"), pd.read_csv(DATOS / "promociones.csv"))
    origenes = origenes_backtest(d)
    inicio = time.perf_counter()
    res = backtest(d, args.modelos.split(","), origenes=origenes)
    resumen = resumir(res)
    piso_ = piso(d, res)
    horizonte = por_horizonte(res)

    pd.set_option("display.width", 160)
    print(f"Orígenes: {[str(d.semanas[o].date()) for o in origenes]}")
    print(resumen.round(3))
    print(f"Piso (demanda media verdadera): WAPE {piso_['wape']:.3f}")
    print(horizonte.round(3))

    salida = {
        "etiqueta": args.etiqueta,
        "fecha": datetime.now().isoformat(timespec="seconds"),
        "origenes": [str(d.semanas[o].date()) for o in origenes],
        "segundos": round(time.perf_counter() - inicio, 1),
        "piso_wape": round(piso_["wape"], 4),
        "modelos": {m: {k: (int(v) if k == "n" else None if pd.isna(v) else round(float(v), 4))
                        for k, v in fila.items()}
                    for m, fila in resumen.iterrows()},
        "wape_por_horizonte": {m: [round(float(x), 4) for x in fila] for m, fila in horizonte.iterrows()},
    }
    carpeta = RAIZ / "evals" / "resultados"
    carpeta.mkdir(exist_ok=True)
    nombre = datetime.now().strftime("%Y%m%d-%H%M%S") + (f"-{args.etiqueta}" if args.etiqueta else "")
    (carpeta / f"{nombre}.json").write_text(json.dumps(salida, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Guardado en evals/resultados/{nombre}.json")


if __name__ == "__main__":
    main()
