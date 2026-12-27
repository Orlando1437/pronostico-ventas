import { formatoFecha, formatoPorcentaje, formatoUnidades } from '@/lib/format'
import type { Punto } from '@/lib/grafico'

function Fila({ nombre, valor }: { nombre: string; valor: string }) {
  return (
    <div className="flex justify-between gap-4">
      <span className="text-muted-foreground">{nombre}</span>
      <span className="font-medium tabular-nums">{valor}</span>
    </div>
  )
}

/** Contenido del recuadro que aparece al pasar por una semana del gráfico. */
export function DetalleSemana({ punto }: { punto: Punto }) {
  return (
    <div className="grid min-w-52 gap-1 rounded-lg border bg-popover px-3 py-2 text-xs text-popover-foreground shadow-md">
      <p className="font-medium">Semana del {formatoFecha(punto.semana)}</p>
      {punto.p50 !== undefined && punto.rango ? (
        <>
          <Fila nombre="Pronóstico" valor={formatoUnidades(punto.p50)} />
          <Fila nombre="Rango probable" valor={`${formatoUnidades(punto.rango[0])} a ${formatoUnidades(punto.rango[1])}`} />
          {punto.descuentoPlan > 0 && (
            <Fila nombre="Promoción planificada" valor={`${formatoPorcentaje(punto.descuentoPlan)} de descuento`} />
          )}
        </>
      ) : (
        <>
          <Fila nombre="Demanda" valor={punto.demanda == null ? 'Sin dato' : formatoUnidades(punto.demanda)} />
          <Fila nombre="Vendidas" valor={formatoUnidades(punto.unidades ?? 0)} />
          {punto.diasSinStock > 0 && <Fila nombre="Días sin stock" valor={String(punto.diasSinStock)} />}
          {punto.descuento > 0 && <Fila nombre="Descuento" valor={formatoPorcentaje(punto.descuento)} />}
        </>
      )}
    </div>
  )
}
