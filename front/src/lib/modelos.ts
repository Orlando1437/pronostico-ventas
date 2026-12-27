import { formatoPorcentaje } from '@/lib/format'
import type { MetricaModelo } from '@/types'

/**
 * Cuánto menos error (WAPE) tiene LightGBM frente a repetir el año pasado y frente al mejor
 * de los métodos simples (el de menor WAPE que no sea LightGBM). Positivo = se equivoca menos.
 */
export function compararModelos(modelos: MetricaModelo[]) {
  const lgbm = modelos.find((m) => m.modelo === 'lightgbm')
  const mejora = (otro: MetricaModelo | undefined) =>
    lgbm && otro && otro.wape > 0 ? (otro.wape - lgbm.wape) / otro.wape : null

  const simple = modelos.filter((m) => m.modelo !== 'lightgbm').sort((a, b) => a.wape - b.wape)[0]
  const frenteSimple = mejora(simple)

  return {
    frenteAnioPasado: mejora(modelos.find((m) => m.modelo === 'naive_estacional')),
    mejorSimple: frenteSimple === null ? null : { modelo: simple.modelo, mejora: frenteSimple },
  }
}

export const textoMejora = (mejora: number, de = ' de error') =>
  `${formatoPorcentaje(Math.abs(mejora))} ${mejora >= 0 ? 'menos' : 'más'}${de}`
