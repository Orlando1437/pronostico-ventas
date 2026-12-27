from collections.abc import Callable

from app.services import entrenamiento_service

Lanzador = Callable[[int, bool], object]


def get_lanzador() -> Lanzador:
    """Cómo se ejecuta un entrenamiento: en un hilo (las pruebas lo reemplazan por uno directo)."""
    return entrenamiento_service.lanzar_en_hilo
