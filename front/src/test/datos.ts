// Respuestas simuladas con la forma exacta de docs/contrato-api.md.
import type { Entrenamiento, Producto, Resumen, Serie, Tienda } from '@/types'

export const completado: Entrenamiento = {
  id: 3, estado: 'COMPLETADO', modelo: 'lightgbm', ultima_semana: '2026-12-14', horizonte: 12,
  creado_en: '2026-12-26T19:30:00Z', terminado_en: '2026-12-26T19:32:10Z', segundos: 130.2, error: null,
  metricas: {
    origenes: ['2026-03-09'],
    modelos: [
      { modelo: 'lightgbm', descripcion: 'Gradient boosting', wape: 0.204, mae: 7.16, sesgo: -0.029, cobertura_80: 0.803 },
      { modelo: 'estacional_ajustado', descripcion: 'Estacional', wape: 0.254, mae: 8.91, sesgo: -0.02, cobertura_80: null },
      { modelo: 'naive_estacional', descripcion: 'Año pasado', wape: 0.3, mae: 10.5, sesgo: 0.04, cobertura_80: null },
    ],
  },
  importancia: [{ variable: 'est52_ventana', peso: 0.21 }, { variable: 'm4', peso: 0.1 }],
}

export const enProceso: Entrenamiento = {
  ...completado, id: 4, estado: 'EN_PROCESO', terminado_en: null, segundos: null, metricas: null, importancia: null,
}

export const tiendas: Tienda[] = [
  { id: 1, nombre: 'Lima Centro', ciudad: 'Lima', tipo: 'FISICA' },
  { id: 2, nombre: 'Miraflores', ciudad: 'Lima', tipo: 'FISICA' },
]

export const categorias = ['Laptops', 'Accesorios']

export const productos: Producto[] = [
  { id: 9, sku: 'SKU-0009', nombre: 'Nimbus 13 (descontinuada)', categoria: 'Laptops', precio_lista: 2800, vigente: false },
  { id: 1, sku: 'SKU-0001', nombre: 'Nimbus 14', categoria: 'Laptops', precio_lista: 3150, vigente: true },
]

export const serie: Serie = {
  entrenamiento_id: 3,
  producto: { id: 1, nombre: 'Nimbus 14', categoria: 'Laptops' },
  tienda: null,
  historia: [
    { semana: '2026-12-07', unidades: 14, demanda: 14, dias_sin_stock: 0, descuento: 0 },
    { semana: '2026-12-14', unidades: 3, demanda: null, dias_sin_stock: 5, descuento: 0 },
  ],
  pronostico: [
    { semana: '2026-12-21', p10: 8.1, p50: 12.4, p90: 17.9, descuento_plan: 0.15 },
    { semana: '2026-12-28', p10: 7, p50: 10, p90: 15, descuento_plan: 0 },
  ],
  rango_aproximado: true,
}

export const resumen: Resumen = {
  entrenamiento_id: 3, desde: '2026-12-21', hasta: '2027-01-17', agrupar: 'producto',
  filas: [
    { id: 12, nombre: 'Mouse inalámbrico M2', categoria: 'Accesorios', p50: 1812, p10: 1700, p90: 1930, mismo_periodo_anio_pasado: 640, variacion: 0.27 },
    { id: 13, nombre: 'Teclado K1', categoria: 'Accesorios', p50: 40, p10: 30, p90: 55, mismo_periodo_anio_pasado: null, variacion: null },
  ],
}
