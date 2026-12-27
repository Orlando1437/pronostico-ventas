"""Genera ventas diarias ficticias (2024-01-01 a 2026-12-20) de una cadena de tecnología.

Todo es inventado (productos, tiendas, cifras). Lo que se simula a propósito, para que pronosticar
no sea trivial:
- tendencia propia de cada producto, lanzamientos a mitad de período y productos dados de baja;
- patrón semanal (sábado fuerte; la tienda online es más pareja);
- fechas comerciales de Perú (vuelta a clases, Día de la Madre y del Padre, gratificación de julio,
  Cyber, Black Friday, Navidad) y feriados;
- promociones con descuento (suben la venta y dejan un bajón la semana siguiente);
- días sin stock: la venta es 0 aunque haya demanda (el modelo no debe aprender ese 0);
- ruido con más varianza que una Poisson.

Las promociones se guardan también hacia adelante (hasta marzo de 2027): son el calendario
planificado que el modelo puede usar para pronosticar.

Uso: service/.venv/Scripts/python scripts/crear_datos.py  ->  datos/*.csv(.gz)
"""

import csv
import gzip
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "service" / "src"))
from app.utils.calendario import eventos_comerciales, es_feriado  # noqa: E402

SEMILLA = 2026
INICIO = date(2024, 1, 1)          # lunes
FIN = date(2026, 12, 20)           # domingo: última semana completa
FIN_PROMOS = date(2027, 3, 31)     # calendario de promociones planificadas
DATOS = RAIZ / "datos"

TIENDAS = [
    # id, nombre, ciudad, tipo, factor, crecimiento anual
    (1, "Lima Centro", "Lima", "FISICA", 1.30, 0.00),
    (2, "Miraflores", "Lima", "FISICA", 1.10, 0.03),
    (3, "Arequipa", "Arequipa", "FISICA", 0.80, 0.05),
    (4, "Trujillo", "Trujillo", "FISICA", 0.70, 0.04),
    (5, "Tienda online", "Lima", "ONLINE", 1.00, 0.25),
]

CATEGORIAS = {
    # nombre: (demanda diaria base por tienda, precio base, nombres)
    "Laptops": (0.8, 3200, ["Nimbus 14", "Nimbus 15 Pro", "Atlas 13", "Atlas 16", "Vértice 14", "Vértice Gamer 15",
                           "Lumen Air", "Lumen 14 Plus"]),
    "Celulares": (2.0, 1400, ["Kora A12", "Kora A24", "Kora Max", "Pulsar 5", "Pulsar 5 Lite", "Pulsar 6",
                             "Orbe S", "Orbe S Plus", "Orbe Mini"]),
    "Accesorios": (6.0, 60, ["Mouse inalámbrico M2", "Teclado K5", "Mochila 15\"", "Hub USB-C 6 en 1",
                            "Cargador 65 W", "Cable USB-C 2 m", "Funda laptop 14\"", "Soporte de laptop",
                            "Memoria USB 128 GB"]),
    "Audio": (3.0, 180, ["Audífonos Onda", "Audífonos Onda Pro", "Parlante Eco", "Parlante Eco Max",
                        "Barra de sonido S1", "Micrófono Voz"]),
    "Gaming": (1.2, 900, ["Consola Nexo", "Mando Nexo", "Silla Gamer R1", "Monitor 27\" 165 Hz",
                         "Teclado mecánico T7", "Headset G3"]),
    "Hogar": (1.5, 450, ["Router WiFi 6", "Cámara de seguridad C2", "Foco inteligente", "Enchufe inteligente",
                        "Aspiradora robot V1", "Smart TV 50\"", "Smart TV 43\"", "Tablet Kora Tab",
                        "Reloj inteligente W2", "Impresora P10", "Disco externo 2 TB", "Proyector Mini"]),
}

# Cuánto pesa cada fecha comercial según la categoría (multiplicador de la demanda).
EFECTO_EVENTO = {
    "vuelta_a_clases": {"Laptops": 1.35, "Accesorios": 1.40, "Hogar": 1.10},
    "dia_de_la_madre": {"Celulares": 1.30, "Hogar": 1.40, "Audio": 1.15},
    "dia_del_padre": {"Audio": 1.30, "Gaming": 1.35, "Celulares": 1.15},
    "gratificacion_julio": {"*": 1.20},
    "black_friday": {"*": 1.60},
}
CYBER = ("cyber_abril", "cyber_julio", "cyber_noviembre")  # solo la tienda online
DIA_SEMANA = {"FISICA": [0.85, 0.85, 0.90, 0.95, 1.10, 1.40, 1.00], "ONLINE": [1.05, 1.05, 1.00, 1.00, 1.00, 0.95, 0.95]}
ELASTICIDAD = 2.5


def dias(desde: date, hasta: date) -> list[date]:
    return [desde + timedelta(days=i) for i in range((hasta - desde).days + 1)]


def efecto_temporada(fecha: date) -> float:
    """Curva anual suave (enero flojo, diciembre fuerte) más los días puntuales de fin de año."""
    if fecha.month == 12 and fecha.day <= 24:
        return 1.15 + 1.1 * (fecha.day / 24) ** 2      # sube hasta Nochebuena
    if fecha.month == 12 and fecha.day == 25:
        return 0.30
    if fecha.month == 12:
        return 0.90
    if fecha.month == 1 and fecha.day == 1:
        return 0.20
    return {1: 0.82, 2: 0.90, 3: 1.00, 4: 0.95, 5: 1.00, 6: 0.98, 7: 1.10, 8: 0.92, 9: 0.93, 10: 0.97,
            11: 1.08}[fecha.month]


def crear_productos(rng: np.random.Generator) -> list[dict]:
    productos = []
    pid = 0
    for categoria, (demanda, precio, nombres) in CATEGORIAS.items():
        for nombre in nombres:
            pid += 1
            lanzamiento = INICIO
            baja = None
            sorteo = rng.random()
            if sorteo < 0.12:   # lanzado a mitad de período
                lanzamiento = INICIO + timedelta(days=int(rng.integers(150, 800)))
            elif sorteo < 0.20:  # dado de baja
                baja = INICIO + timedelta(days=int(rng.integers(450, 950)))
            productos.append({
                "producto_id": pid,
                "sku": f"SKU-{pid:04d}",
                "nombre": nombre,
                "categoria": categoria,
                "precio_lista": round(precio * float(rng.lognormal(0, 0.35)), -1) or 10,
                "fecha_lanzamiento": lanzamiento,
                "fecha_baja": baja,
                "_demanda": demanda * float(rng.lognormal(0, 0.5)),
                "_tendencia": float(rng.normal(0.05, 0.15)),
            })
    return productos


def crear_promociones(rng: np.random.Generator, productos: list[dict]) -> list[dict]:
    promos = []
    for p in productos:
        fecha = INICIO + timedelta(days=int(rng.integers(0, 60)))
        while fecha <= FIN_PROMOS:
            duracion = int(rng.integers(7, 15))
            promos.append({
                "producto_id": p["producto_id"],
                "tienda_id": None if rng.random() < 0.6 else int(rng.integers(1, 6)),  # None = todas
                "fecha_inicio": fecha,
                "fecha_fin": fecha + timedelta(days=duracion - 1),
                "descuento_pct": int(rng.choice([10, 15, 20, 25, 30])),
            })
            fecha += timedelta(days=duracion + int(rng.integers(40, 110)))
    for i, promo in enumerate(promos, start=1):
        promo["promocion_id"] = i
    return promos


def main() -> None:
    rng = np.random.default_rng(SEMILLA)
    productos = crear_productos(rng)
    promos = crear_promociones(rng, productos)
    calendario = dias(INICIO, FIN)
    n = len(calendario)
    anios = np.array([(f - INICIO).days / 365.25 for f in calendario])
    temporada = np.array([efecto_temporada(f) for f in calendario])
    feriado = np.array([es_feriado(f) and not (f.month == 12 and f.day == 25) for f in calendario])
    eventos_por_dia = []
    for f in calendario:
        activos = [nombre for nombre, (ini, fin) in eventos_comerciales(f.year).items() if ini <= f <= fin]
        eventos_por_dia.append(activos)

    filas = []
    esperada = []  # demanda media sin ruido: solo para saber cuál es el error mínimo posible (evals)
    for tienda_id, _, _, tipo, factor_tienda, crecimiento_tienda in TIENDAS:
        semana = np.array([DIA_SEMANA[tipo][f.weekday()] for f in calendario])
        efecto_feriado = np.where(feriado, 0.65 if tipo == "FISICA" else 1.10, 1.0)
        for p in productos:
            afinidad = float(rng.lognormal(0, 0.25))
            efecto_evento = np.ones(n)
            for i, activos in enumerate(eventos_por_dia):
                for evento in activos:
                    if evento in CYBER:
                        efecto_evento[i] *= 1.8 if tipo == "ONLINE" else 1.0
                    elif evento in EFECTO_EVENTO:
                        tabla = EFECTO_EVENTO[evento]
                        mult = tabla.get(p["categoria"], tabla.get("*", 1.0))
                        if evento == "black_friday" and tipo == "ONLINE":
                            mult = 2.2
                        efecto_evento[i] *= mult

            # Ciclo de vida: subida de 8 semanas tras el lanzamiento; nada después de la baja.
            dias_desde_lanzamiento = np.array([(f - p["fecha_lanzamiento"]).days for f in calendario])
            vida = np.clip(dias_desde_lanzamiento / 56, 0, 1)
            if p["fecha_baja"]:
                despues_de_baja = np.array([f > p["fecha_baja"] for f in calendario])
                vida = np.where(despues_de_baja, 0, vida)
                # liquidación: el último mes vende más lento
                ultimo_mes = np.array([0 <= (p["fecha_baja"] - f).days < 30 for f in calendario])
                vida = np.where(ultimo_mes, vida * 0.6, vida)

            # Promociones de este producto en esta tienda.
            descuento = np.zeros(n)
            for promo in promos:
                if promo["producto_id"] != p["producto_id"] or promo["tienda_id"] not in (None, tienda_id):
                    continue
                ini = (promo["fecha_inicio"] - INICIO).days
                fin = (promo["fecha_fin"] - INICIO).days
                if ini >= n:
                    continue
                descuento[max(ini, 0):min(fin, n - 1) + 1] = promo["descuento_pct"]
            efecto_promo = (1 - descuento / 100) ** (-ELASTICIDAD)
            termino = np.r_[False, (descuento[:-1] > 0) & (descuento[1:] == 0)]
            bajon = np.zeros(n, dtype=bool)
            for i in np.flatnonzero(termino):
                bajon[i:i + 7] = True
            efecto_promo = np.where(bajon & (descuento == 0), 0.85, efecto_promo)

            tendencia = (1 + p["_tendencia"]) ** anios * (1 + crecimiento_tienda) ** anios
            media = (p["_demanda"] * factor_tienda * afinidad * tendencia * semana * temporada
                     * efecto_feriado * efecto_evento * efecto_promo * vida)
            # Ruido con sobredispersión: Poisson con media que varía según una gamma (binomial negativa).
            unidades = rng.poisson(media * rng.gamma(5.0, 1 / 5.0, n))

            # Quiebres de stock: unos 3 al año, de 2 a 12 días; ese día no se vende nada.
            sin_stock = np.zeros(n, dtype=bool)
            for _ in range(rng.poisson(3 * n / 365)):
                ini = int(rng.integers(0, n))
                sin_stock[ini:ini + int(rng.integers(2, 13))] = True
            sin_stock &= vida > 0
            unidades = np.where(sin_stock, 0, unidades)

            precio = np.round(p["precio_lista"] * (1 - descuento / 100), 2)
            for i, fecha in enumerate(calendario):
                if vida[i] == 0:
                    continue
                filas.append((fecha.isoformat(), tienda_id, p["producto_id"], int(unidades[i]), float(precio[i]),
                              int(descuento[i]), int(sin_stock[i])))
                esperada.append((fecha.isoformat(), tienda_id, p["producto_id"], round(float(media[i]), 3)))

    DATOS.mkdir(exist_ok=True)
    with gzip.open(DATOS / "ventas_diarias.csv.gz", "wt", newline="", encoding="utf-8", compresslevel=9) as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["fecha", "tienda_id", "producto_id", "unidades", "precio_unitario", "descuento_pct", "sin_stock"])
        w.writerows(filas)
    with gzip.open(DATOS / "demanda_esperada.csv.gz", "wt", newline="", encoding="utf-8", compresslevel=9) as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["fecha", "tienda_id", "producto_id", "media"])
        w.writerows(esperada)
    with open(DATOS / "productos.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["producto_id", "sku", "nombre", "categoria", "precio_lista", "fecha_lanzamiento", "fecha_baja"])
        for p in productos:
            w.writerow([p["producto_id"], p["sku"], p["nombre"], p["categoria"], p["precio_lista"],
                        p["fecha_lanzamiento"], p["fecha_baja"] or ""])
    with open(DATOS / "tiendas.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["tienda_id", "nombre", "ciudad", "tipo"])
        w.writerows([t[:4] for t in TIENDAS])
    with open(DATOS / "promociones.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["promocion_id", "producto_id", "tienda_id", "fecha_inicio", "fecha_fin", "descuento_pct"])
        for pr in promos:
            w.writerow([pr["promocion_id"], pr["producto_id"], pr["tienda_id"] or "", pr["fecha_inicio"],
                        pr["fecha_fin"], pr["descuento_pct"]])
    total = sum(f[3] for f in filas)
    print(f"{len(productos)} productos, {len(TIENDAS)} tiendas, {len(promos)} promociones, "
          f"{len(filas)} filas diarias, {total} unidades")


if __name__ == "__main__":
    main()
