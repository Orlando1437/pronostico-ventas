"""Calendario comercial de Perú: feriados nacionales y fechas que mueven las ventas.

Todo se puede saber con anticipación, por eso el modelo puede usarlo para semanas futuras
sin hacer trampa (no depende de las ventas).
"""

from datetime import date, timedelta
from functools import lru_cache


def pascua(anio: int) -> date:
    """Domingo de Pascua (algoritmo gregoriano anónimo)."""
    a = anio % 19
    b, c = divmod(anio, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7  # noqa: E741
    m = (a + 11 * h + 22 * l) // 451
    mes = (h + l - 7 * m + 114) // 31
    dia = (h + l - 7 * m + 114) % 31 + 1
    return date(anio, mes, dia)


def _enesimo_dia_semana(anio: int, mes: int, dia_semana: int, n: int) -> date:
    """n-ésimo día de la semana del mes (dia_semana: lunes=0 ... domingo=6)."""
    primero = date(anio, mes, 1)
    desfase = (dia_semana - primero.weekday()) % 7
    return primero + timedelta(days=desfase + 7 * (n - 1))


@lru_cache(maxsize=None)
def feriados(anio: int) -> dict[date, str]:
    domingo_pascua = pascua(anio)
    fijos = {
        (1, 1): "Año Nuevo",
        (5, 1): "Día del Trabajo",
        (6, 7): "Batalla de Arica",
        (6, 29): "San Pedro y San Pablo",
        (7, 23): "Día de la Fuerza Aérea",
        (7, 28): "Fiestas Patrias",
        (7, 29): "Fiestas Patrias",
        (8, 6): "Batalla de Junín",
        (8, 30): "Santa Rosa de Lima",
        (10, 8): "Combate de Angamos",
        (11, 1): "Todos los Santos",
        (12, 8): "Inmaculada Concepción",
        (12, 9): "Batalla de Ayacucho",
        (12, 25): "Navidad",
    }
    resultado = {date(anio, m, d): nombre for (m, d), nombre in fijos.items()}
    resultado[domingo_pascua - timedelta(days=3)] = "Jueves Santo"
    resultado[domingo_pascua - timedelta(days=2)] = "Viernes Santo"
    return resultado


def es_feriado(fecha: date) -> bool:
    return fecha in feriados(fecha.year)


@lru_cache(maxsize=None)
def eventos_comerciales(anio: int) -> dict[str, tuple[date, date]]:
    """Ventanas (inicio, fin, ambos incluidos) de las fechas comerciales del año."""
    dia_madre = _enesimo_dia_semana(anio, 5, 6, 2)      # segundo domingo de mayo
    dia_padre = _enesimo_dia_semana(anio, 6, 6, 3)      # tercer domingo de junio
    black_friday = _enesimo_dia_semana(anio, 11, 4, 4)  # cuarto viernes de noviembre
    cyber_abril = _enesimo_dia_semana(anio, 4, 0, 3)    # tercer lunes de abril
    cyber_julio = _enesimo_dia_semana(anio, 7, 0, 2)
    cyber_noviembre = _enesimo_dia_semana(anio, 11, 0, 1)
    tres_dias = timedelta(days=2)
    return {
        "vuelta_a_clases": (date(anio, 2, 15), date(anio, 3, 20)),
        "dia_de_la_madre": (dia_madre - timedelta(days=7), dia_madre),
        "dia_del_padre": (dia_padre - timedelta(days=7), dia_padre),
        "gratificacion_julio": (date(anio, 7, 15), date(anio, 7, 31)),
        "cyber_abril": (cyber_abril, cyber_abril + tres_dias),
        "cyber_julio": (cyber_julio, cyber_julio + tres_dias),
        "cyber_noviembre": (cyber_noviembre, cyber_noviembre + tres_dias),
        "black_friday": (black_friday - timedelta(days=1), black_friday + timedelta(days=3)),
        "navidad": (date(anio, 12, 1), date(anio, 12, 24)),
    }


EVENTOS = tuple(eventos_comerciales(2024).keys())


def eventos_del_dia(fecha: date) -> list[str]:
    return [nombre for nombre, (ini, fin) in eventos_comerciales(fecha.year).items() if ini <= fecha <= fin]
