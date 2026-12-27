class AppException(Exception):
    """Error de negocio: el manejador global lo convierte en un error RFC 9457.

    Cada subclase define su estado HTTP, un `codigo` (va en `code` y forma el "type")
    y un `titulo` corto. El mensaje concreto (`detail`) se pasa al lanzarla.
    """

    http_status: int = 400
    codigo: str = "SOLICITUD_INVALIDA"
    titulo: str = "Solicitud inválida"
    mensaje: str = "La solicitud no es válida."

    def __init__(self, message: str | None = None):
        self.message = message or self.mensaje
        super().__init__(self.message)


class NotFoundException(AppException):
    http_status = 404
    codigo = "NO_ENCONTRADO"
    titulo = "Recurso no encontrado"
    mensaje = "El recurso solicitado no existe."


class ConflictException(AppException):
    http_status = 409
    codigo = "CONFLICTO"
    titulo = "Conflicto"
    mensaje = "La operación entra en conflicto con el estado actual."


class ValidacionException(AppException):
    http_status = 422
    codigo = "DATOS_INVALIDOS"
    titulo = "Datos inválidos"
    mensaje = "Algún dato no es válido."
