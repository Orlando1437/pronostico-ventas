import math
from datetime import date

import pandas as pd
import pytest
from sqlalchemy import delete, func, select

from app.models.entrenamiento import Entrenamiento
from app.models.venta import VentaDiaria
from app.services.pronostico_service import combinar_rango

SERIE = "/api/pronosticos/serie"
RESUMEN = "/api/pronosticos/resumen"


def test_serie_de_una_tienda(client, entrenamiento_base):
    r = client.get(f"{SERIE}?producto_id=2&tienda_id=2")
    assert r.status_code == 200, r.text
    s = r.json()
    assert s["entrenamiento_id"] == entrenamiento_base
    assert s["producto"] == {"id": 2, "nombre": "Nimbus 15 Pro", "categoria": "Laptops"}
    assert s["tienda"] == {"id": 2, "nombre": "Miraflores"}
    assert s["rango_aproximado"] is False
    assert len(s["historia"]) == 52 and s["historia"][-1]["semana"] == "2026-12-14"
    assert len(s["pronostico"]) == 12 and s["pronostico"][0]["semana"] == "2026-12-21"
    for p in s["pronostico"]:
        assert 0 <= p["p10"] <= p["p50"] <= p["p90"] and 0 <= p["descuento_plan"] <= 1
    assert all(0 <= h["descuento"] <= 1 and 0 <= h["dias_sin_stock"] <= 7 for h in s["historia"])


def test_suma_de_tiendas_y_rango_aproximado(client):
    una, dos, suma = (client.get(f"{SERIE}?producto_id=18&{t}semanas_historia=8").json()
                      for t in ("tienda_id=1&", "tienda_id=2&", "tienda_id=&"))
    assert suma["tienda"] is None and suma["rango_aproximado"] is True
    for a, b, s in zip(una["pronostico"], dos["pronostico"], suma["pronostico"], strict=True):
        assert s["p50"] == pytest.approx(a["p50"] + b["p50"], abs=0.02)
        assert s["p10"] == pytest.approx(s["p50"] - math.hypot(a["p50"] - a["p10"], b["p50"] - b["p10"]), abs=0.05)
        assert s["p90"] == pytest.approx(s["p50"] + math.hypot(a["p90"] - a["p50"], b["p90"] - b["p50"]), abs=0.05)
    assert [h["unidades"] for h in suma["historia"]] == [
        a["unidades"] + b["unidades"] for a, b in zip(una["historia"], dos["historia"], strict=True)]


def test_producto_dado_de_baja_no_se_pronostica(client):
    s = client.get(f"{SERIE}?producto_id=1&semanas_historia=104").json()
    assert s["pronostico"] == [] and s["historia"]


@pytest.mark.parametrize("consulta, estado, codigo", [
    ("producto_id=999", 404, "PRODUCTO_NO_ENCONTRADO"),
    ("producto_id=2&tienda_id=99", 404, "TIENDA_NO_ENCONTRADA"),
    ("producto_id=2&entrenamiento_id=999999", 404, "ENTRENAMIENTO_NO_ENCONTRADO"),
    ("", 422, "DATOS_INVALIDOS"),
    ("producto_id=0", 422, "DATOS_INVALIDOS"),
    ("producto_id=99999999999", 422, "DATOS_INVALIDOS"),
    ("producto_id=2&semanas_historia=0", 422, "DATOS_INVALIDOS"),
    ("producto_id=2&semanas_historia=100000", 422, "DATOS_INVALIDOS"),
])
def test_serie_errores(client, consulta, estado, codigo):
    r = client.get(f"{SERIE}?{consulta}")
    assert (r.status_code, r.json()["code"]) == (estado, codigo)


@pytest.mark.parametrize("ruta", [f"{SERIE}?producto_id=2", RESUMEN])
def test_sin_entrenamiento(client, db, ruta):
    db.execute(delete(Entrenamiento))
    db.commit()
    r = client.get(ruta)
    assert (r.status_code, r.json()["code"]) == (409, "SIN_ENTRENAMIENTO")


def test_resumen_por_defecto(client):
    r = client.get(RESUMEN)
    assert r.status_code == 200, r.text
    s = r.json()
    assert (s["desde"], s["hasta"], s["agrupar"]) == ("2026-12-21", "2027-01-17", "producto")
    assert sorted(f["id"] for f in s["filas"]) == [2, 18, 19, 28, 36]
    assert [f["p50"] for f in s["filas"]] == sorted((f["p50"] for f in s["filas"]), reverse=True)
    for f in s["filas"]:
        assert f["p10"] <= f["p50"] <= f["p90"]


def test_resumen_variacion_contra_el_anio_pasado(client, db):
    filas = {f["id"]: f for f in client.get(RESUMEN).json()["filas"]}
    antes = db.scalar(select(func.sum(VentaDiaria.unidades)).where(
        VentaDiaria.producto_id == 2,
        VentaDiaria.fecha.between(date(2025, 12, 22), date(2026, 1, 18))))  # 52 semanas antes
    assert filas[2]["mismo_periodo_anio_pasado"] == antes
    assert filas[2]["variacion"] == pytest.approx(filas[2]["p50"] / antes - 1, abs=0.001)
    # El producto 28 se lanzó en febrero de 2026: no hay base.
    assert filas[28]["mismo_periodo_anio_pasado"] is None and filas[28]["variacion"] is None


def test_resumen_por_categoria_y_tienda(client):
    por_producto = sum(f["p50"] for f in client.get(RESUMEN).json()["filas"])
    categorias = client.get(f"{RESUMEN}?agrupar=categoria").json()["filas"]
    assert {f["nombre"] for f in categorias} == {"Accesorios", "Audio", "Gaming", "Laptops"}
    assert all(f["id"] is None and f["categoria"] == f["nombre"] for f in categorias)
    tiendas = client.get(f"{RESUMEN}?agrupar=tienda").json()["filas"]
    assert {f["id"] for f in tiendas} == {1, 2} and all(f["categoria"] is None for f in tiendas)
    for filas in (categorias, tiendas):
        assert sum(f["p50"] for f in filas) == pytest.approx(por_producto, abs=0.1)


def test_resumen_filtros(client):
    s = client.get(f"{RESUMEN}?categoria=Accesorios&tienda_id=1&limite=1&desde=2027-01-04&hasta=2027-01-10").json()
    assert (s["desde"], s["hasta"]) == ("2027-01-04", "2027-01-10")
    assert len(s["filas"]) == 1 and s["filas"][0]["categoria"] == "Accesorios"
    assert client.get(f"{RESUMEN}?categoria=Nada").json()["filas"] == []
    vacios = client.get(f"{RESUMEN}?categoria=&tienda_id=&desde=&hasta=")
    assert vacios.status_code == 200 and len(vacios.json()["filas"]) == 5


def test_resumen_extremos_del_pronostico(client):
    s = client.get(f"{RESUMEN}?desde=2027-03-08").json()
    assert (s["desde"], s["hasta"]) == ("2027-03-08", "2027-03-14")  # última semana: no hay 4
    s = client.get(f"{RESUMEN}?desde=2026-12-23&hasta=2027-03-14").json()
    assert (s["desde"], s["hasta"]) == ("2026-12-21", "2027-03-14")


@pytest.mark.parametrize("consulta, codigo", [
    ("desde=2026-12-14", "FECHAS_FUERA_DEL_PRONOSTICO"),
    ("hasta=2027-03-15", "FECHAS_FUERA_DEL_PRONOSTICO"),
    ("desde=2027-02-01&hasta=2027-01-01", "FECHAS_FUERA_DEL_PRONOSTICO"),
    ("desde=ayer", "DATOS_INVALIDOS"),
    ("agrupar=marca", "DATOS_INVALIDOS"),
    ("limite=0", "DATOS_INVALIDOS"),
])
def test_resumen_422(client, consulta, codigo):
    r = client.get(f"{RESUMEN}?{consulta}")
    assert (r.status_code, r.json()["code"]) == (422, codigo)


def test_resumen_tienda_inexistente(client):
    r = client.get(f"{RESUMEN}?tienda_id=99")
    assert (r.status_code, r.json()["code"]) == (404, "TIENDA_NO_ENCONTRADA")


def test_combinar_rango():
    filas = pd.DataFrame({"k": ["a", "a"], "p10": [7.0, 6.0], "p50": [10.0, 10.0], "p90": [13.0, 14.0]})
    r = combinar_rango(filas, "k").loc["a"]
    assert (r["p10"], r["p50"], r["p90"]) == (15.0, 20.0, 25.0)
