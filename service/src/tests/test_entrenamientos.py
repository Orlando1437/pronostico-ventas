import time

import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, func, select

from app.core import config
from app.core.database import SessionLocal
from app.main import app
from app.models.entrenamiento import Entrenamiento, Estado
from app.models.pronostico import Pronostico
from app.services import entrenamiento_service
from app.services.modelos import preparar


def test_entrenamiento_con_backtest(client, entrenamiento_base):
    e = client.get(f"/api/entrenamientos/{entrenamiento_base}").json()
    assert (e["estado"], e["modelo"], e["horizonte"], e["error"]) == ("COMPLETADO", "lightgbm", 12, None)
    assert e["ultima_semana"] == "2026-12-14"
    assert e["creado_en"].endswith("Z") and e["terminado_en"].endswith("Z") and e["segundos"] > 0
    assert len(e["metricas"]["origenes"]) == 2
    modelos = e["metricas"]["modelos"]
    assert {m["modelo"] for m in modelos} == {"naive_estacional", "media_movil_8", "estacional_ajustado", "lightgbm"}
    assert [m["wape"] for m in modelos] == sorted(m["wape"] for m in modelos)
    for m in modelos:
        assert (m["cobertura_80"] is not None) == (m["modelo"] == "lightgbm")
    assert e["importancia"][0].keys() == {"variable", "peso"}


def test_solo_series_vigentes(db, entrenamiento_base):
    base = select(func.count()).select_from(Pronostico).where(Pronostico.entrenamiento_id == entrenamiento_base)
    assert db.scalar(base) == 5 * 2 * 12  # 5 productos vigentes x 2 tiendas x 12 semanas
    assert db.scalar(base.where(Pronostico.producto_id == 1)) == 0


def test_lanzar_sin_backtest(client):
    r = client.post("/api/entrenamientos", json={"con_backtest": False})
    assert r.status_code == 202
    assert r.json()["estado"] == "EN_PROCESO" and r.json()["terminado_en"] is None
    e = client.get(f"/api/entrenamientos/{r.json()['id']}").json()
    assert e["estado"] == "COMPLETADO" and e["metricas"] is None and e["importancia"]
    lista = client.get("/api/entrenamientos").json()
    assert lista[0]["id"] == e["id"] and len(lista) == 2
    assert len(client.get("/api/entrenamientos?limite=1").json()) == 1


def test_lanzar_sin_cuerpo_hace_backtest(client):
    r = client.post("/api/entrenamientos")
    assert r.status_code == 202
    assert client.get(f"/api/entrenamientos/{r.json()['id']}").json()["metricas"]["modelos"]


def test_cuerpo_invalido(client):
    assert client.post("/api/entrenamientos", json={"con_backtest": "quizás"}).status_code == 422
    assert client.post("/api/entrenamientos", json={"otro": 1}).status_code == 422


def test_solo_uno_en_proceso(client, db):
    entrenamiento_service.crear(db)
    r = client.post("/api/entrenamientos")
    assert (r.status_code, r.json()["code"]) == (409, "ENTRENAMIENTO_EN_PROCESO")


@pytest.mark.parametrize("identificador, estado, codigo", [
    (999999, 404, "ENTRENAMIENTO_NO_ENCONTRADO"),
    (99999999999, 422, "DATOS_INVALIDOS"),
    ("abc", 422, "DATOS_INVALIDOS"),
])
def test_entrenamiento_inexistente_o_invalido(client, identificador, estado, codigo):
    r = client.get(f"/api/entrenamientos/{identificador}")
    assert (r.status_code, r.json()["code"]) == (estado, codigo)


def test_un_fallo_deja_estado_error(client, db, monkeypatch):
    def falla(*_):
        raise ValueError("se rompió a propósito")

    monkeypatch.setattr(entrenamiento_service, "calcular_pronostico", falla)
    identificador = client.post("/api/entrenamientos", json={"con_backtest": False}).json()["id"]
    e = client.get(f"/api/entrenamientos/{identificador}").json()
    assert e["estado"] == "ERROR" and "se rompió a propósito" in e["error"] and e["terminado_en"]
    assert db.scalar(select(func.count()).select_from(Pronostico)
                     .where(Pronostico.entrenamiento_id == identificador)) == 0
    # Un fallo no bloquea el siguiente intento.
    monkeypatch.undo()
    assert client.post("/api/entrenamientos", json={"con_backtest": False}).status_code == 202


def test_al_arrancar_cierra_los_interrumpidos(db, entrenamiento_base):
    colgado = entrenamiento_service.crear(db)
    assert entrenamiento_service.recuperar_al_arrancar(db) is None  # ya hay uno completado
    db.refresh(colgado)
    assert (colgado.estado, colgado.error) == (Estado.ERROR, "interrumpido")


def test_al_arrancar_sin_completados_crea_uno(db):
    db.execute(delete(Entrenamiento))
    nuevo = entrenamiento_service.recuperar_al_arrancar(db)
    assert db.get(Entrenamiento, nuevo).estado == Estado.EN_PROCESO


def test_en_segundo_plano_de_verdad(entrenamiento_base):
    """Sin reemplazos: el hilo real, con su propia sesión, sobre la base de pruebas."""
    with TestClient(app) as c:
        identificador = c.post("/api/entrenamientos", json={"con_backtest": False}).json()["id"]
        try:
            for _ in range(600):
                e = c.get(f"/api/entrenamientos/{identificador}").json()
                if e["estado"] != "EN_PROCESO":
                    break
                time.sleep(0.1)
            assert e["estado"] == "COMPLETADO", e["error"]
        finally:
            with SessionLocal() as db:
                db.execute(delete(Entrenamiento).where(Entrenamiento.id == identificador))
                db.commit()


def test_no_usa_datos_posteriores_al_origen(db):
    """Prueba de fuga: cambiar las ventas posteriores al origen no puede cambiar el pronóstico."""
    ventas, productos, tiendas, promos = entrenamiento_service.leer_datos(db)

    def pronosticar(v):
        d = preparar(v, productos, tiendas, promos)
        origen = d.n_obs - 1 - 12
        filas, _ = entrenamiento_service.calcular_pronostico(d, origen, config.ENTRENAMIENTO_RONDAS)
        return pd.DataFrame(filas), d.semanas[origen] + pd.Timedelta(days=6)

    base, corte = pronosticar(ventas)

    futuro = ventas.copy()
    despues = pd.to_datetime(futuro["fecha"]) > corte
    assert despues.sum() > 0
    futuro.loc[despues, "unidades"] = futuro.loc[despues, "unidades"] * 5 + 7
    futuro.loc[despues, "sin_stock"] = False
    pd.testing.assert_frame_equal(pronosticar(futuro)[0], base)

    # Control: cambiar el pasado sí lo cambia (la prueba es capaz de detectar diferencias).
    pasado = ventas.copy()
    pasado.loc[~despues, "unidades"] = pasado.loc[~despues, "unidades"] * 2
    assert not pronosticar(pasado)[0]["p50"].equals(base["p50"])


def test_leer_datos_no_depende_del_orden(db):
    ventas = entrenamiento_service.leer_datos(db)[0]
    assert ventas["fecha"].is_monotonic_increasing
    with SessionLocal() as otra:
        assert len(entrenamiento_service.leer_datos(otra)[0]) == len(ventas)
