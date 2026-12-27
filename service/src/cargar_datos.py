"""Carga los CSV de datos/ en PostgreSQL con COPY, solo si ventas_diarias está vacía.

Todo va en una transacción: o se carga completo o no queda nada.
demanda_esperada.csv.gz no se carga: es la "respuesta" del generador y solo sirve para las evaluaciones.

Uso: python cargar_datos.py   (carpeta por la variable DATOS_DIR)
"""
import gzip
import logging
import os
import sys
from pathlib import Path

from psycopg import sql

from app.core.database import engine

logger = logging.getLogger("cargar_datos")

# (tabla, archivo, encabezado del CSV, columnas de la tabla en el mismo orden). El orden respeta las claves foráneas.
CARGAS = (
    ("tiendas", "tiendas.csv",
     "tienda_id,nombre,ciudad,tipo", ("id", "nombre", "ciudad", "tipo")),
    ("productos", "productos.csv",
     "producto_id,sku,nombre,categoria,precio_lista,fecha_lanzamiento,fecha_baja",
     ("id", "sku", "nombre", "categoria", "precio_lista", "fecha_lanzamiento", "fecha_baja")),
    ("promociones", "promociones.csv",
     "promocion_id,producto_id,tienda_id,fecha_inicio,fecha_fin,descuento_pct",
     ("id", "producto_id", "tienda_id", "fecha_inicio", "fecha_fin", "descuento_pct")),
    ("ventas_diarias", "ventas_diarias.csv.gz",
     "fecha,tienda_id,producto_id,unidades,precio_unitario,descuento_pct,sin_stock",
     ("fecha", "tienda_id", "producto_id", "unidades", "precio_unitario", "descuento_pct", "sin_stock")),
)


def carpeta_datos() -> Path:
    if os.getenv("DATOS_DIR"):
        return Path(os.environ["DATOS_DIR"])
    # Fuera de Docker: la carpeta datos/ de la raíz del repo.
    return Path(__file__).resolve().parents[2] / "datos"


def _copiar(cursor, tabla: str, ruta: Path, encabezado: str, columnas: tuple[str, ...]) -> None:
    abrir = gzip.open if ruta.suffix == ".gz" else open
    with abrir(ruta, "rt", encoding="utf-8", newline="") as archivo:
        primera = archivo.readline().strip()
        if primera != encabezado:
            raise ValueError(f"Encabezado inesperado en {ruta.name}: {primera}")
        orden = sql.SQL("COPY {} ({}) FROM STDIN WITH (FORMAT csv)").format(
            sql.Identifier(tabla), sql.SQL(", ").join(map(sql.Identifier, columnas)))
        with cursor.copy(orden) as copia:
            while bloque := archivo.read(1 << 20):
                copia.write(bloque)


def cargar(directorio: Path | None = None) -> bool:
    """Devuelve True si cargó los datos y False si ya estaban."""
    directorio = directorio or carpeta_datos()
    conexion = engine.raw_connection()
    try:
        with conexion.cursor() as cursor:
            cursor.execute("SELECT EXISTS (SELECT 1 FROM ventas_diarias)")
            if cursor.fetchone()[0]:
                logger.info("La base ya tiene datos: no se carga nada.")
                return False
            for tabla, archivo, encabezado, columnas in CARGAS:
                _copiar(cursor, tabla, directorio / archivo, encabezado, columnas)
                logger.info("%s: %s filas cargadas", tabla, cursor.rowcount)
        conexion.commit()
        return True
    finally:
        conexion.close()  # sin commit, el pool deshace la transacción


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s [%(name)s] %(message)s", stream=sys.stdout)
    cargar()
