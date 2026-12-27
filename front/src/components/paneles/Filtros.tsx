import { Label } from '@/components/ui/label'
import { NativeSelect, NativeSelectOption } from '@/components/ui/native-select'
import type { Producto, Tienda } from '@/types'

interface Props {
  categorias: string[]
  productos: Producto[]
  tiendas: Tienda[]
  categoria: string
  productoId: number | null
  tiendaId: number | null
  cargandoProductos: boolean
  alCategoria: (c: string) => void
  alProducto: (id: number) => void
  alTienda: (id: number | null) => void
}

const CLASE = 'w-full [&_select]:h-10 pointer-coarse:[&_select]:h-11 pointer-coarse:[&_select]:text-base'

export function Filtros(p: Props) {
  return (
    <div role="group" aria-label="Filtros" className="grid gap-3 sm:grid-cols-[1fr_2fr_1fr]">
      <div className="min-w-0 space-y-1.5">
        <Label htmlFor="categoria">Categoría</Label>
        <NativeSelect id="categoria" className={CLASE} value={p.categoria} onChange={(e) => p.alCategoria(e.target.value)}>
          {p.categorias.map((c) => (
            <NativeSelectOption key={c} value={c}>
              {c}
            </NativeSelectOption>
          ))}
        </NativeSelect>
      </div>
      <div className="min-w-0 space-y-1.5">
        <Label htmlFor="producto">Producto</Label>
        <NativeSelect
          id="producto"
          className={CLASE}
          value={p.productoId ?? ''}
          disabled={p.cargandoProductos || !p.productos.length}
          onChange={(e) => p.alProducto(Number(e.target.value))}
        >
          {!p.productos.length && (
            <NativeSelectOption value="">
              {p.cargandoProductos ? 'Cargando…' : 'Sin productos vigentes'}
            </NativeSelectOption>
          )}
          {p.productos.map((x) => (
            <NativeSelectOption key={x.id} value={x.id}>
              {x.nombre} ({x.sku})
            </NativeSelectOption>
          ))}
        </NativeSelect>
      </div>
      <div className="min-w-0 space-y-1.5">
        <Label htmlFor="tienda">Tienda</Label>
        <NativeSelect
          id="tienda"
          className={CLASE}
          value={p.tiendaId ?? ''}
          onChange={(e) => p.alTienda(e.target.value ? Number(e.target.value) : null)}
        >
          <NativeSelectOption value="">Todas las tiendas</NativeSelectOption>
          {p.tiendas.map((t) => (
            <NativeSelectOption key={t.id} value={t.id}>
              {t.nombre}
            </NativeSelectOption>
          ))}
        </NativeSelect>
      </div>
    </div>
  )
}
