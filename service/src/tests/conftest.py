"""Las pruebas usan la base pronostico_test (nunca la de trabajo).

Una vez por sesión se crean las tablas con las migraciones, se cargan 6 productos y 2 tiendas de datos/
y se hace un entrenamiento con pocas rondas. Cada prueba corre en una transacción que se deshace.
"""
import contextlib
import csv
import gzip
import os
from pathlib import Path

from dotenv import dotenv_values

_SRC = Path(__file__).resolve().parents[1]
_DATOS = _SRC.parents[1] / "datos"

# Antes de importar la app: apuntar DATABASE_URL a la base de pruebas.
_url = os.environ.get("TEST_DATABASE_URL")
if not _url:
    _base = dotenv_values(_SRC / ".env").get("DATABASE_URL")
    if not _base:
        raise RuntimeError("Define TEST_DATABASE_URL o DATABASE_URL en src/.env (ver .env.example)")
    _url = _base.rsplit("/", 1)[0] + "/pronostico_test"
if not _url.rsplit("/", 1)[-1].endswith("_test"):
    raise RuntimeError("Las pruebas solo corren contra una base cuyo nombre termine en _test")
os.environ["DATABASE_URL"] = _url
os.environ["ENTRENAMIENTO_RONDAS"] = "20"
os.environ["BACKTEST_ORIGENES"] = "2"
os.environ["ENTRENAMIENTO_AL_ARRANCAR"] = "false"

import psycopg  # noqa: E402
import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from psycopg import sql  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

import cargar_datos  # noqa: E402
from app.core.database import SessionLocal, engine  # noqa: E402
from app.dependencies.database import get_db  # noqa: E402
from app.dependencies.entrenamiento import get_lanzador  # noqa: E402
from app.main import app  # noqa: E402
from app.services import entrenamiento_service  # noqa: E402

PRODUCTOS = {"1", "2", "18", "19", "28", "36"}  # el 1 está dado de baja; el 28 se lanzó en 2026
TIENDAS = {"1", "2"}


def _crear_base_si_falta() -> None:
    url = make_url(_url)
    with psycopg.connect(host=url.host, port=url.port, user=url.username, password=url.password,
                         dbname="postgres", autocommit=True) as conexion:
        if not conexion.execute("SELECT 1 FROM pg_database WHERE datname = %s", (url.database,)).fetchone():
            conexion.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(url.database)))


def _recortar(origen: Path, destino: Path, filtro) -> None:
    abrir = gzip.open if origen.suffix == ".gz" else open
    with abrir(origen, "rt", encoding="utf-8", newline="") as entrada, \
            abrir(destino, "wt", encoding="utf-8", newline="") as salida:
        lector = csv.DictReader(entrada)
        escritor = csv.DictWriter(salida, fieldnames=lector.fieldnames)
        escritor.writeheader()
        escritor.writerows(f for f in lector if filtro(f))


@pytest.fixture(scope="session")
def datos_dir(tmp_path_factory) -> Path:
    destino = tmp_path_factory.mktemp("datos")
    filtros = {
        "tiendas.csv": lambda f: f["tienda_id"] in TIENDAS,
        "productos.csv": lambda f: f["producto_id"] in PRODUCTOS,
        "promociones.csv": lambda f: f["producto_id"] in PRODUCTOS and f["tienda_id"] in TIENDAS | {""},
        "ventas_diarias.csv.gz": lambda f: f["producto_id"] in PRODUCTOS and f["tienda_id"] in TIENDAS,
    }
    for archivo, filtro in filtros.items():
        _recortar(_DATOS / archivo, destino / archivo, filtro)
    return destino


@pytest.fixture(scope="session")
def entrenamiento_base(datos_dir) -> int:
    """Recrea las tablas con las migraciones (así también se prueban), carga y entrena."""
    _crear_base_si_falta()
    cfg = Config(str(_SRC / "alembic.ini"))
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    cargar_datos.cargar(datos_dir)
    with SessionLocal() as db:
        identificador = entrenamiento_service.crear(db).id
    entrenamiento_service.ejecutar(identificador, con_backtest=True)
    return identificador


@pytest.fixture
def db(entrenamiento_base):
    conexion = engine.connect()
    transaccion = conexion.begin()
    sesion = Session(bind=conexion, join_transaction_mode="create_savepoint",
                     autoflush=False, expire_on_commit=False)
    yield sesion
    sesion.close()
    transaccion.rollback()
    conexion.close()


@pytest.fixture
def abrir_sesion(db):
    @contextlib.contextmanager
    def _abrir():
        yield db  # la misma sesión de la prueba (se deshace al terminar)

    return _abrir


@pytest.fixture
def client(db, abrir_sesion):
    def _get_db():
        yield db

    def _lanzar(identificador, con_backtest):  # sin hilo: termina antes de responder
        entrenamiento_service.ejecutar(identificador, con_backtest, abrir_sesion)

    app.dependency_overrides[get_db] = _get_db
    app.dependency_overrides[get_lanzador] = lambda: _lanzar
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
    app.dependency_overrides.clear()
