"""Tipos de parámetros compartidos por los routers."""
from typing import Annotated

from pydantic import BeforeValidator, Field

# Ids que caben en un INTEGER de PostgreSQL (uno más grande daría un 500 en la base).
Id = Annotated[int, Field(ge=1, le=2_147_483_647)]


def _vacio_es_nada(valor):
    return None if valor == "" else valor


# Un formulario puede mandar "tienda_id=" o "desde=": se toma como no enviado.
VacioEsNada = BeforeValidator(_vacio_es_nada)
