from sqlalchemy import func, select

import cargar_datos
from app.models.producto import Producto
from app.models.promocion import Promocion
from app.models.tienda import Tienda
from app.models.venta import VentaDiaria


def _cuentas(db):
    return [db.scalar(select(func.count()).select_from(m)) for m in (Tienda, Producto, Promocion, VentaDiaria)]


def test_carga_idempotente(db, datos_dir):
    antes = _cuentas(db)
    assert antes[:2] == [2, 6] and antes[2] > 0 and antes[3] > 5000
    assert cargar_datos.cargar(datos_dir) is False
    assert _cuentas(db) == antes


def test_promociones_para_todas_las_tiendas_quedan_vacias(db):
    assert db.scalar(select(func.count()).select_from(Promocion).where(Promocion.tienda_id.is_(None))) > 0


def test_carpeta_de_datos_por_variable(monkeypatch, tmp_path):
    monkeypatch.setenv("DATOS_DIR", str(tmp_path))
    assert cargar_datos.carpeta_datos() == tmp_path
    monkeypatch.delenv("DATOS_DIR")
    assert (cargar_datos.carpeta_datos() / "productos.csv").exists()
