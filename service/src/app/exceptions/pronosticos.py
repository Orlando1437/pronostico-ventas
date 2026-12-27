from app.exceptions.base import ConflictException, NotFoundException, ValidacionException


class ProductoNoEncontradoException(NotFoundException):
    codigo = "PRODUCTO_NO_ENCONTRADO"
    titulo = "Producto no encontrado"
    mensaje = "El producto indicado no existe."


class TiendaNoEncontradaException(NotFoundException):
    codigo = "TIENDA_NO_ENCONTRADA"
    titulo = "Tienda no encontrada"
    mensaje = "La tienda indicada no existe."


class EntrenamientoNoEncontradoException(NotFoundException):
    codigo = "ENTRENAMIENTO_NO_ENCONTRADO"
    titulo = "Entrenamiento no encontrado"
    mensaje = "El entrenamiento indicado no existe."


class EntrenamientoEnProcesoException(ConflictException):
    codigo = "ENTRENAMIENTO_EN_PROCESO"
    titulo = "Ya hay un entrenamiento en proceso"
    mensaje = "Espera a que termine el entrenamiento en proceso antes de lanzar otro."


class SinEntrenamientoException(ConflictException):
    codigo = "SIN_ENTRENAMIENTO"
    titulo = "Todavía no hay pronósticos"
    mensaje = "No hay ningún entrenamiento completado. Espera a que termine o lanza uno."


class FechasFueraDelPronosticoException(ValidacionException):
    codigo = "FECHAS_FUERA_DEL_PRONOSTICO"
    titulo = "Fechas fuera del pronóstico"
