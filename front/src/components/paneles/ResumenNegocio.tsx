import { AvisoError } from '@/components/paneles/Avisos'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import type { useRecurso } from '@/hooks/useRecurso'
import { formatoFecha, formatoPorcentaje, formatoUnidades, formatoVariacion } from '@/lib/format'
import type { Resumen, Serie } from '@/types'

interface Props {
  /** Resumen por producto de la categoría y tienda elegidas. */
  resumen: ReturnType<typeof useRecurso<Resumen>>
  productoId: number | null
  serie: Serie | null
  sinSerie: boolean
  tienda: string
}

function Cifra({ nombre, valor, detalle }: { nombre: string; valor: string | null; detalle?: string }) {
  return (
    <div className="min-w-0 space-y-0.5">
      <dt className="text-xs text-muted-foreground">{nombre}</dt>
      <dd className="space-y-0.5 tabular-nums">
        {valor === null ? (
          <>
            <Skeleton className="h-7 w-28" />
            <Skeleton className="h-4 w-40" />
          </>
        ) : (
          <>
            <span className="block text-lg font-semibold wrap-anywhere">{valor}</span>
            {detalle && <span className="block text-xs wrap-anywhere text-muted-foreground">{detalle}</span>}
          </>
        )}
      </dd>
    </div>
  )
}

/** La respuesta de negocio de la vista actual, antes del gráfico. */
export function ResumenNegocio({ resumen, productoId, serie, sinSerie, tienda }: Props) {
  if (resumen.error) return <AvisoError error={resumen.error} alReintentar={resumen.reintentar} />

  const datos = resumen.datos
  const fila = datos?.filas.find((f) => f.id === productoId)
  const cargando = !datos || productoId === null
  const promocion = serie?.pronostico.find((p) => p.descuento_plan > 0)
  const antes = fila?.mismo_periodo_anio_pasado ?? null

  return (
    <Card role="region" aria-labelledby="titulo-resumen" aria-busy={cargando}>
      <CardHeader>
        <CardTitle>
          <h2 id="titulo-resumen" className="text-balance wrap-anywhere">
            {fila ? `${fila.nombre}: próximas 4 semanas` : 'Resumen de las próximas 4 semanas'}
          </h2>
        </CardTitle>
        <CardDescription>
          {datos && `Del ${formatoFecha(datos.desde)} al ${formatoFecha(datos.hasta)}, en ${tienda}.`}
        </CardDescription>
      </CardHeader>
      <CardContent>
        {!cargando && !fila ? (
          <p className="text-muted-foreground">No hay pronóstico para este producto en estas semanas.</p>
        ) : (
          <dl className="grid gap-4 sm:grid-cols-3 sm:gap-6">
            <Cifra
              nombre="Unidades esperadas"
              valor={fila ? formatoUnidades(fila.p50) : null}
              detalle={fila && `Rango aproximado: ${formatoUnidades(fila.p10)} a ${formatoUnidades(fila.p90)}`}
            />
            <Cifra
              nombre="Frente al mismo período del año pasado"
              valor={!fila ? null : fila.variacion === null ? 'Sin base' : formatoVariacion(fila.variacion)}
              detalle={antes === null ? 'No hay ventas de entonces para comparar' : `Entonces se vendieron ${formatoUnidades(antes)}`}
            />
            <Cifra
              nombre="Próxima promoción planificada"
              valor={
                sinSerie ? 'No disponible'
                : !serie ? null
                : promocion ? `${formatoPorcentaje(promocion.descuento_plan)} de descuento`
                : 'Ninguna'
              }
              detalle={
                promocion ? `Semana del ${formatoFecha(promocion.semana)} · promedio de la semana (la promoción puede durar solo algunos días)`
                : serie ? 'En las semanas pronosticadas'
                : undefined
              }
            />
          </dl>
        )}
      </CardContent>
    </Card>
  )
}
