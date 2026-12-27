import { useState } from 'react'
import { AvisoError } from '@/components/paneles/Avisos'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import { useRecurso } from '@/hooks/useRecurso'
import { api } from '@/lib/api'
import { formatoFecha, formatoUnidades, formatoVariacion } from '@/lib/format'
import type { Agrupacion, FilaResumen, Tienda } from '@/types'

const GRUPOS: { valor: Agrupacion; nombre: string; columna: string }[] = [
  { valor: 'producto', nombre: 'Producto', columna: 'Producto' },
  { valor: 'categoria', nombre: 'Categoría', columna: 'Categoría' },
  { valor: 'tienda', nombre: 'Tienda', columna: 'Tienda' },
]

function Variacion({ valor }: { valor: number | null }) {
  if (valor === null) return <span className="text-muted-foreground">Sin base</span>
  // Sin verde ni rojo: vender más no siempre es "bueno" (puede exigir reponer). El signo ya lo dice.
  return <span className="font-medium tabular-nums">{formatoVariacion(valor)}</span>
}

interface PropsFila {
  fila: FilaResumen
  conCategoria: boolean
  elegida: boolean
  /** `conTeclado`: la activó el teclado, así que no se anima el desplazamiento. */
  alElegir: (conTeclado: boolean) => void
}

function Fila({ fila, conCategoria, elegida, alElegir }: PropsFila) {
  return (
    // El clic de toda la fila es atajo para ratón y dedo; con teclado se usa el botón del nombre.
    <TableRow
      className={`cursor-pointer active:bg-muted ${elegida ? 'bg-accent' : ''}`}
      onClick={(e) => alElegir(e.detail === 0)}
    >
      <th scope="row" className="p-2 px-1 text-left align-middle font-normal whitespace-normal sm:px-2">
        <button
          type="button"
          aria-current={elegida ? 'true' : undefined}
          className="block w-full min-w-28 rounded-sm text-left outline-none focus-visible:ring-3 focus-visible:ring-ring/50 pointer-coarse:min-h-11"
        >
          <span className="block font-medium wrap-anywhere text-primary underline decoration-primary/40 underline-offset-4">
            {fila.nombre}
          </span>
          {conCategoria && fila.categoria && <span className="block text-xs wrap-anywhere text-muted-foreground">{fila.categoria}</span>}
          <span className="sr-only">. Ver en el gráfico</span>
        </button>
      </th>
      <TableCell className="text-right tabular-nums">
        <span className="font-medium">{formatoUnidades(fila.p50)}</span>
        <span className="block text-xs text-muted-foreground">
          {formatoUnidades(fila.p10)} a {formatoUnidades(fila.p90)}
        </span>
      </TableCell>
      <TableCell className="text-right tabular-nums">
        {fila.mismo_periodo_anio_pasado === null ? '—' : formatoUnidades(fila.mismo_periodo_anio_pasado)}
      </TableCell>
      <TableCell className="text-right tabular-nums">
        <Variacion valor={fila.variacion} />
      </TableCell>
    </TableRow>
  )
}

interface Props {
  entrenamientoId: number
  tiendaId: number | null
  tiendas: Tienda[]
  /** Lo que muestra ahora el gráfico, para marcar su fila. */
  categoria: string
  productoId: number | null
  alElegir: (fila: FilaResumen, agrupar: Agrupacion, conTeclado: boolean) => void
}

export function TablaResumen({ entrenamientoId, tiendaId, tiendas, categoria, productoId, alElegir }: Props) {
  const [agrupar, setAgrupar] = useState<Agrupacion>('producto')
  // Al agrupar por tienda se comparan todas: el filtro de tienda no aplica.
  const tienda = agrupar === 'tienda' ? null : tiendaId
  const resumen = useRecurso(`${entrenamientoId}|${agrupar}|${tienda}`, (signal) =>
    api.resumen({ agrupar, tiendaId: tienda, entrenamientoId }, signal),
  )
  const datos = resumen.datos
  const nombreTienda = tienda === null ? 'Todas las tiendas' : (tiendas.find((t) => t.id === tienda)?.nombre ?? 'Una tienda')

  return (
    <Card>
      <CardHeader className="gap-2">
        <CardTitle><h2>Próximas 4 semanas</h2></CardTitle>
        <CardDescription>
          {datos && `Del ${formatoFecha(datos.desde)} al ${formatoFecha(datos.hasta)}. `}
          {nombreTienda}, todas las categorías
          {agrupar === 'producto' && datos && datos.filas.length > 1 ? ` (${datos.filas.length} productos con más unidades)` : ''}.
          {agrupar === 'tienda' && tiendaId !== null && ' Al comparar tiendas no se aplica el filtro de tienda.'}
          {' '}Toca una fila para verla en el gráfico.
        </CardDescription>
        <ToggleGroup
          type="single"
          variant="outline"
          spacing={0}
          value={agrupar}
          onValueChange={(v) => v && setAgrupar(v as Agrupacion)}
          aria-label="Agrupar por"
        >
          {GRUPOS.map((g) => (
            <ToggleGroupItem key={g.valor} value={g.valor} className="px-3 data-[state=on]:bg-primary data-[state=on]:text-primary-foreground pointer-coarse:h-11">
              {g.nombre}
            </ToggleGroupItem>
          ))}
        </ToggleGroup>
      </CardHeader>
      <CardContent>
        {resumen.error ? (
          <AvisoError error={resumen.error} alReintentar={resumen.reintentar} />
        ) : !datos ? (
          <div role="status" aria-busy="true" aria-label="Cargando resumen" className="space-y-2">
            <Skeleton className="h-8" />
            <Skeleton className="h-8" />
            <Skeleton className="h-8" />
          </div>
        ) : !datos.filas.length ? (
          <p className="text-muted-foreground">No hay pronóstico para esta selección.</p>
        ) : (
          <>
          <Table className="text-xs sm:text-sm [&_td]:px-1 [&_th]:px-1 sm:[&_td]:px-2 sm:[&_th]:px-2">
            <TableHeader>
              <TableRow>
                <TableHead>{GRUPOS.find((g) => g.valor === datos.agrupar)?.columna}</TableHead>
                <TableHead className="text-right whitespace-normal">
                  <span className="max-sm:hidden">Unidades esperadas y rango</span>
                  <span className="sm:hidden">Esperadas y rango</span>
                </TableHead>
                <TableHead className="text-right whitespace-normal">Año pasado</TableHead>
                <TableHead className="text-right">Variación</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {datos.filas.map((f) => (
                <Fila
                  key={f.id ?? f.nombre}
                  fila={f}
                  conCategoria={datos.agrupar === 'producto'}
                  elegida={
                    datos.agrupar === 'categoria'
                      ? f.nombre === categoria
                      : f.id === (datos.agrupar === 'producto' ? productoId : tiendaId)
                  }
                  alElegir={(conTeclado) => alElegir(f, datos.agrupar, conTeclado)}
                />
              ))}
            </TableBody>
          </Table>
          <p className="mt-3 max-w-[60ch] text-xs text-muted-foreground">
            El rango de esta tabla es aproximado: al sumar semanas y tiendas suele quedar algo estrecho. Úsalo como guía.
          </p>
          </>
        )}
      </CardContent>
    </Card>
  )
}
