import type { Serie } from '@/types'

export interface Punto {
  semana: string
  demanda?: number | null
  unidades?: number
  p50?: number
  rango?: [number, number]
  diasSinStock: number
  descuento: number
  descuentoPlan: number
}

export function puntosDeSerie(serie: Serie): Punto[] {
  return [
    ...serie.historia.map((h) => ({
      semana: h.semana,
      demanda: h.demanda,
      unidades: h.unidades,
      diasSinStock: h.dias_sin_stock,
      descuento: h.descuento,
      descuentoPlan: 0,
    })),
    ...serie.pronostico.map((p) => ({
      semana: p.semana,
      p50: p.p50,
      rango: [p.p10, p.p90] as [number, number],
      diasSinStock: 0,
      descuento: 0,
      descuentoPlan: p.descuento_plan,
    })),
  ]
}
