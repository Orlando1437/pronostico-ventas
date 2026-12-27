// Tipos del contrato de la API (docs/contrato-api.md, v1).

export interface Salud {
  status: string
}

export interface Tienda {
  id: number
  nombre: string
  ciudad: string
  tipo: string
}

export interface Producto {
  id: number
  sku: string
  nombre: string
  categoria: string
  precio_lista: number
  vigente: boolean
}

export type EstadoEntrenamiento = 'EN_PROCESO' | 'COMPLETADO' | 'ERROR'

export interface MetricaModelo {
  modelo: string
  descripcion: string
  wape: number
  mae: number
  sesgo: number
  cobertura_80: number | null
}

export interface Importancia {
  variable: string
  peso: number
}

export interface Entrenamiento {
  id: number
  estado: EstadoEntrenamiento
  modelo: string
  ultima_semana: string | null
  horizonte: number
  creado_en: string
  terminado_en: string | null
  segundos: number | null
  error: string | null
  metricas: { origenes: string[]; modelos: MetricaModelo[] } | null
  importancia: Importancia[] | null
}

export interface SemanaHistoria {
  semana: string
  unidades: number
  demanda: number | null
  dias_sin_stock: number
  descuento: number
}

export interface SemanaPronostico {
  semana: string
  p10: number
  p50: number
  p90: number
  descuento_plan: number
}

export interface Serie {
  entrenamiento_id: number
  producto: { id: number; nombre: string; categoria: string }
  tienda: { id: number; nombre: string } | null
  historia: SemanaHistoria[]
  pronostico: SemanaPronostico[]
  rango_aproximado: boolean
}

export type Agrupacion = 'producto' | 'categoria' | 'tienda'

export interface FilaResumen {
  id: number | null
  nombre: string
  /** `null` al agrupar por tienda. */
  categoria?: string | null
  p50: number
  p10: number
  p90: number
  mismo_periodo_anio_pasado: number | null
  variacion: number | null
}

export interface Resumen {
  entrenamiento_id: number
  desde: string
  hasta: string
  agrupar: Agrupacion
  filas: FilaResumen[]
}
