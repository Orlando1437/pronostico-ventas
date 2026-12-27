import { Area, CartesianGrid, ComposedChart, Line, ReferenceLine, XAxis, YAxis } from 'recharts'
import { DetalleSemana } from '@/components/paneles/DetalleSemana'
import { ChartContainer, ChartTooltip, type ChartConfig } from '@/components/ui/chart'
import { formatoDias, formatoEje, formatoFecha, formatoFechaEje, formatoPorcentaje, formatoUnidades } from '@/lib/format'
import { puntosDeSerie, type Punto } from '@/lib/grafico'
import type { Serie } from '@/types'

const config = {
  demanda: { label: 'Demanda', color: 'var(--serie-demanda)' },
  unidades: { label: 'Unidades vendidas', color: 'var(--serie-vendidas)' },
  p50: { label: 'Pronóstico', color: 'var(--serie-pronostico)' },
  rango: { label: 'Rango probable', color: 'var(--serie-pronostico)' },
} satisfies ChartConfig

interface PropsPunto {
  cx?: number
  cy?: number
  payload?: Punto
  key?: React.Key | null
}

/** Cuadrado sobre las unidades vendidas en las semanas con días sin stock. */
function marcaSinStock({ cx, cy, payload, key }: PropsPunto) {
  if (!payload?.diasSinStock || cx === undefined || cy === undefined) return <g key={key} />
  return (
    <rect key={key} data-marca="sin-stock" x={cx - 4} y={cy - 4} width={8} height={8}
      fill="var(--destructive)" stroke="var(--card)" strokeWidth={2} />
  )
}

/** Rombo sobre el pronóstico en las semanas con promoción planificada. */
function marcaPromocion({ cx, cy, payload, key }: PropsPunto) {
  if (!payload?.descuentoPlan || cx === undefined || cy === undefined) return <g key={key} />
  return (
    <path key={key} data-marca="promocion" d={`M${cx} ${cy - 6}l6 6-6 6-6-6z`}
      fill="var(--serie-pronostico)" stroke="var(--card)" strokeWidth={2} />
  )
}

function Leyenda() {
  const item = 'flex items-center gap-1.5'
  return (
    <ul aria-label="Leyenda" className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground">
      <li className={item}><span aria-hidden="true" className="h-0.5 w-5 bg-(--serie-demanda)" />Demanda</li>
      <li className={item}><span aria-hidden="true" className="h-px w-5 bg-(--serie-vendidas)" />Unidades vendidas</li>
      <li className={item}><span aria-hidden="true" className="w-5 border-t-2 border-dashed border-(--serie-pronostico)" />Pronóstico</li>
      <li className={item}><span aria-hidden="true" className="h-3 w-5 bg-(--serie-pronostico)/20" />Rango probable</li>
      <li className={item}><span aria-hidden="true" className="size-2 bg-destructive" />Semana con días sin stock</li>
      <li className={item}><span aria-hidden="true" className="size-2 rotate-45 bg-(--serie-pronostico)" />Promoción planificada</li>
    </ul>
  )
}

function TablaDatos({ puntos }: { puntos: Punto[] }) {
  const celda = 'px-2 py-1 text-right tabular-nums'
  return (
    <details className="text-sm">
      <summary className="cursor-pointer py-2 text-muted-foreground">Ver los datos del gráfico en una tabla</summary>
      <div className="max-h-72 overflow-auto overscroll-contain rounded-lg border" tabIndex={0} role="region" aria-label="Datos del gráfico">
        <table className="w-full min-w-lg text-xs">
          <thead className="sticky top-0 bg-card">
            <tr>
              <th scope="col" className="sticky left-0 bg-card px-2 py-1 text-left">Semana del</th>
              <th scope="col" className={celda}>Demanda</th>
              <th scope="col" className={celda}>Vendidas</th>
              <th scope="col" className={celda}>Pronóstico</th>
              <th scope="col" className={celda}>Rango</th>
              <th scope="col" className="px-2 py-1 text-left">Notas</th>
            </tr>
          </thead>
          <tbody>
            {puntos.map((p) => (
              <tr key={p.semana} className="border-t">
                <th scope="row" className="sticky left-0 bg-card px-2 py-1 text-left font-normal whitespace-nowrap">{formatoFecha(p.semana)}</th>
                <td className={celda}>{p.demanda == null ? '—' : formatoUnidades(p.demanda)}</td>
                <td className={celda}>{p.unidades === undefined ? '—' : formatoUnidades(p.unidades)}</td>
                <td className={celda}>{p.p50 === undefined ? '—' : formatoUnidades(p.p50)}</td>
                <td className={celda}>{p.rango ? `${formatoUnidades(p.rango[0])} a ${formatoUnidades(p.rango[1])}` : '—'}</td>
                <td className="px-2 py-1">
                  {[
                    p.diasSinStock > 0 && formatoDias(p.diasSinStock),
                    p.descuentoPlan > 0 && `Promoción ${formatoPorcentaje(p.descuentoPlan)}`,
                  ].filter(Boolean).join(' · ')}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  )
}

export default function GraficoPronostico({ serie }: { serie: Serie }) {
  const puntos = puntosDeSerie(serie)
  const inicio = serie.pronostico[0]?.semana
  const titulo = `${serie.producto.nombre}, ${serie.tienda?.nombre ?? 'todas las tiendas'}`

  if (!puntos.length) return <p className="text-muted-foreground">No hay ventas ni pronóstico para este producto.</p>

  return (
    <figure className="min-w-0 space-y-3" aria-label={`Unidades por semana: ${titulo}`}>
      <figcaption className="break-words text-muted-foreground">{titulo}. Unidades por semana.</figcaption>
      <Leyenda />
      <ChartContainer config={config} className="aspect-auto h-72 w-full touch-pan-y select-none sm:h-96">
        <ComposedChart accessibilityLayer data={puntos} margin={{ left: 0, right: 8, top: 20 }}>
          <CartesianGrid vertical={false} />
          <XAxis dataKey="semana" tickFormatter={formatoFechaEje} tickLine={false} axisLine={false} minTickGap={28} />
          <YAxis width={44} tickFormatter={formatoEje} tickLine={false} axisLine={false} />
          <ChartTooltip
            isAnimationActive={false}
            content={({ active, payload }) =>
              active && payload?.[0] ? <DetalleSemana punto={payload[0].payload as Punto} /> : null
            }
          />
          {inicio && serie.historia.length > 0 && (
            <ReferenceLine x={inicio} stroke="var(--muted-foreground)" strokeDasharray="2 4"
              label={{ value: 'Pronóstico →', position: 'top', fontSize: 11, fill: 'var(--muted-foreground)' }} />
          )}
          <Area dataKey="rango" type="linear" stroke="none" fill="var(--serie-pronostico)" fillOpacity={0.18}
            activeDot={false} isAnimationActive={false} />
          <Line dataKey="unidades" type="linear" stroke="var(--serie-vendidas)" strokeWidth={1.25}
            dot={marcaSinStock} isAnimationActive={false} />
          <Line dataKey="demanda" type="linear" stroke="var(--serie-demanda)" strokeWidth={2}
            dot={false} isAnimationActive={false} />
          <Line dataKey="p50" type="linear" stroke="var(--serie-pronostico)" strokeWidth={2} strokeDasharray="6 4"
            dot={marcaPromocion} isAnimationActive={false} />
        </ComposedChart>
      </ChartContainer>
      <p className="max-w-[60ch] text-xs text-muted-foreground">
        La demanda estima lo que se habría vendido con stock completo; no se muestra en semanas con 5 o más
        días sin stock{serie.tienda ? '' : ' en alguna de las tiendas'}. El rango probable busca contener la venta real 8 de cada 10 veces.
      </p>
      {serie.rango_aproximado && (
        <p className="max-w-[60ch] text-xs text-muted-foreground">
          Rango aproximado: al sumar varias tiendas suele quedar algo estrecho, así que la venta real puede
          salirse de él un poco más seguido que 2 de cada 10 veces.
        </p>
      )}
      <TablaDatos puntos={puntos} />
    </figure>
  )
}
