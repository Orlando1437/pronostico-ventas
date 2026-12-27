import pandas as pd
import pytest

from app.services.serie_semanal import armar_panel


def _ventas(unidades: list[int], sin_stock: list[int], desde: str = "2026-03-02") -> pd.DataFrame:
    fechas = pd.date_range(desde, periods=len(unidades), freq="D")
    return pd.DataFrame({"fecha": fechas, "tienda_id": 1, "producto_id": 1, "unidades": unidades,
                         "descuento_pct": 0, "sin_stock": sin_stock})


def test_semana_completa():
    fila = armar_panel(_ventas([2] * 7, [0] * 7)).iloc[0]
    assert (fila["unidades"], fila["demanda"], fila["dias_sin_stock"]) == (14, 14, 0)


def test_corrige_los_dias_sin_stock():
    fila = armar_panel(_ventas([2] * 5 + [0, 0], [0] * 5 + [1, 1])).iloc[0]
    assert fila["unidades"] == 10 and fila["dias_sin_stock"] == 2
    assert fila["demanda"] == pytest.approx(10 * 7 / 5)


def test_cinco_dias_sin_stock_no_se_puede_estimar():
    fila = armar_panel(_ventas([3, 3, 0, 0, 0, 0, 0], [0, 0, 1, 1, 1, 1, 1])).iloc[0]
    assert fila["dias_sin_stock"] == 5 and pd.isna(fila["demanda"])


def test_semana_incompleta_se_lleva_a_siete_dias():
    fila = armar_panel(_ventas([2] * 4, [0] * 4)).iloc[0]
    assert fila["demanda"] == pytest.approx(14)


def test_las_semanas_empiezan_el_lunes():
    panel = armar_panel(_ventas([1] * 8, [0] * 8, desde="2026-03-08"))  # domingo
    assert [s.date().isoformat() for s in panel["semana"]] == ["2026-03-02", "2026-03-09"]


def test_la_semana_53_cuenta_como_la_1():
    # 2026 tiene semana ISO 53 (28 dic - 3 ene): su equivalente en otros años es la semana del 1 de enero.
    from datetime import date

    from app.services.serie_semanal import calendario_semanal, semana_del_anio
    assert semana_del_anio(date(2026, 12, 28)) == 1
    assert semana_del_anio(date(2025, 12, 29)) == 1
    assert semana_del_anio(date(2026, 12, 21)) == 52
    cal = calendario_semanal(date(2026, 12, 28), date(2026, 12, 28))
    assert cal.loc[0, "semana_anio"] == 1 and cal.loc[0, "mes"] == 1
