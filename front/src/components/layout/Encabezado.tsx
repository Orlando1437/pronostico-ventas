import { Reentrenar } from '@/components/layout/Reentrenar'
import { ThemeToggle } from '@/components/layout/ThemeToggle'
import { formatoFecha, formatoMomento, formatoPorcentaje, formatoPorcentajeFino } from '@/lib/format'
import { compararModelos, textoMejora } from '@/lib/modelos'
import type { Entrenamiento } from '@/types'

interface Props {
  completado: Entrenamiento | null
  entrenando: boolean
  lanzando: boolean
  alEntrenar: () => void
}

function Dato({ nombre, valor }: { nombre: string; valor: string }) {
  return (
    <div>
      <dt className="text-xs text-muted-foreground">{nombre}</dt>
      <dd className="font-medium tabular-nums">{valor}</dd>
    </div>
  )
}

export function Encabezado({ completado, entrenando, lanzando, alEntrenar }: Props) {
  const lgbm = completado?.metricas?.modelos.find((m) => m.modelo === 'lightgbm')
  const { frenteAnioPasado, mejorSimple } = compararModelos(completado?.metricas?.modelos ?? [])

  return (
    <header className="space-y-4 border-b pb-4">
      <div className="flex flex-wrap items-start gap-x-4 gap-y-2">
        <h1 className="mr-auto text-xl font-semibold tracking-tight text-balance sm:text-2xl">Pronóstico de ventas</h1>
        <div className="flex items-start gap-2">
          <Reentrenar ocupado={entrenando || lanzando} alEntrenar={alEntrenar} />
          <ThemeToggle />
        </div>
      </div>
      {completado && (
        <dl aria-label="Último entrenamiento" className="grid grid-cols-2 gap-x-8 gap-y-2 text-sm sm:grid-cols-3">
          <Dato
            nombre="Último entrenamiento"
            valor={formatoMomento(completado.terminado_en ?? completado.creado_en)}
          />
          <Dato
            nombre="Última semana con datos"
            valor={completado.ultima_semana ? `Semana del ${formatoFecha(completado.ultima_semana)}` : '—'}
          />
          <Dato nombre="Error general (WAPE) de LightGBM" valor={lgbm ? formatoPorcentajeFino(lgbm.wape) : 'Sin medición'} />
          <Dato
            nombre="Cobertura general del rango"
            valor={lgbm?.cobertura_80 != null ? formatoPorcentaje(lgbm.cobertura_80) : 'Sin medición'}
          />
          {frenteAnioPasado !== null && (
            <Dato nombre="Frente a repetir el año pasado" valor={textoMejora(frenteAnioPasado)} />
          )}
          {mejorSimple && mejorSimple.modelo !== 'naive_estacional' && (
            <Dato nombre="Frente al mejor método simple" valor={textoMejora(mejorSimple.mejora)} />
          )}
        </dl>
      )}
    </header>
  )
}
