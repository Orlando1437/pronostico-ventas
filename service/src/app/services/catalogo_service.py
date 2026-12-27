from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.producto import Producto
from app.models.tienda import Tienda


def tiendas(db: Session) -> list[Tienda]:
    return list(db.scalars(select(Tienda).order_by(Tienda.id)))


def productos(db: Session, categoria: str | None = None) -> list[Producto]:
    consulta = select(Producto).order_by(Producto.id)
    if categoria:
        consulta = consulta.where(Producto.categoria == categoria)
    return list(db.scalars(consulta))


def categorias(db: Session) -> list[str]:
    return list(db.scalars(select(Producto.categoria).distinct().order_by(Producto.categoria)))
