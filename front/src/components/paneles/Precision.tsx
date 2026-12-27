import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { formatoEntero, formatoPorcentaje, formatoPorcentajeFino, formatoVariacion } from '@/lib/format'
import { compararModelos, textoMejora } from '@/lib/modelos'
import { nombreModelo, nombreVariable } from '@/lib/textos'
import type { Entrenamiento } from '@/types'

export function Precision({ entrenamiento }: { entrenamiento: Entrenamiento }) {
  const modelos = entrenamiento.metricas?.modelos ?? []
  const lgbm = modelos.find((m) => m.modelo === 'lightgbm')
  const { frenteAnioPasado, mejorSimple } = compararModelos(modelos)
  const importancia = (entrenamiento.importancia ?? []).slice(0, 8)
  const maximo = Math.max(...importancia.map((i) => i.peso), 0)

  return (
    <Card>
      <CardHeader>
        <CardTitle><h2>¿Qué tan bien acierta?</h2></CardTitle>
        <CardDescription className="max-w-[70ch]">
          {lgbm
            ? `El % de error (WAPE) suma cuánto se equivocó el pronóstico, por exceso o por defecto, y lo compara con lo vendido: en LightGBM son unas ${formatoEntero(lgbm.wape * 100)} unidades de error por cada 100 vendidas.`
            : 'Este entrenamiento se hizo sin medir los modelos con períodos pasados.'}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-6">
        {(frenteAnioPasado !== null || mejorSimple) && (
          <div className="space-y-1">
            {frenteAnioPasado !== null && (
              <p className="text-lg font-medium text-balance">
                LightGBM se equivoca {textoMejora(frenteAnioPasado, '')} que repetir lo vendido el año pasado.
              </p>
            )}
            {mejorSimple && mejorSimple.modelo !== 'naive_estacional' && (
              <p className="max-w-[65ch] text-pretty">
                Frente al mejor método simple ({nombreModelo(mejorSimple.modelo)}), se equivoca{' '}
                {textoMejora(mejorSimple.mejora, '')}.
              </p>
            )}
          </div>
        )}
        {modelos.length > 0 && (
          <Table className="text-xs sm:text-sm [&_td]:px-1 [&_th]:px-1 sm:[&_td]:px-2 sm:[&_th]:px-2">
            <TableHeader>
              <TableRow>
                <TableHead>Modelo</TableHead>
                <TableHead className="text-right">% de error</TableHead>
                <TableHead className="text-right">Sesgo</TableHead>
                <TableHead className="text-right">Cobertura</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {modelos.map((m) => (
                <TableRow key={m.modelo} className={m.modelo === 'lightgbm' ? 'bg-accent' : undefined}>
                  <th scope="row" className="p-2 px-1 text-left align-middle font-normal whitespace-normal sm:px-2">
                    <span className="font-medium">{nombreModelo(m.modelo)}</span>
                    <span className="block text-xs text-muted-foreground max-sm:hidden">{m.descripcion}</span>
                  </th>
                  <TableCell className="text-right font-medium tabular-nums">{formatoPorcentajeFino(m.wape)}</TableCell>
                  <TableCell className="text-right tabular-nums">{formatoVariacion(m.sesgo)}</TableCell>
                  <TableCell className="text-right tabular-nums">
                    {m.cobertura_80 === null ? '—' : formatoPorcentaje(m.cobertura_80)}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
        {modelos.length > 0 && (
          <p className="max-w-[60ch] text-xs text-muted-foreground">
            Sesgo: negativo si el modelo suele quedarse corto y positivo si suele pasarse. Cobertura: veces que
            la venta cayó dentro del rango probable (la meta es 80%).
          </p>
        )}
        {importancia.length > 0 && (
          <div className="space-y-2">
            <h3 className="font-medium">Lo que más pesa en el pronóstico</h3>
            <ul className="space-y-1.5">
              {importancia.map((i) => (
                <li key={i.variable} className="grid grid-cols-[minmax(0,1fr)_minmax(0,1fr)_3.5rem] items-center gap-3 sm:grid-cols-[16rem_1fr_3.5rem]">
                  <span className="wrap-anywhere">{nombreVariable(i.variable)}</span>
                  <span aria-hidden="true" className="h-2.5">
                    <span className="block h-full rounded-r-sm bg-(--serie-demanda)" style={{ width: `${maximo ? (i.peso / maximo) * 100 : 0}%` }} />
                  </span>
                  <span className="text-right tabular-nums">{formatoPorcentajeFino(i.peso)}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </CardContent>
    </Card>
  )
}
