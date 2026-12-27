const MODELOS: Record<string, string> = {
  lightgbm: 'LightGBM',
  naive_estacional: 'Estacional simple',
  estacional_ajustado: 'Estacional ajustado',
  media_movil_8: 'Media móvil de 8 semanas',
}

const VARIABLES: Record<string, string> = {
  h: 'Semanas de anticipación',
  categoria: 'Categoría',
  tienda_id: 'Tienda',
  producto_id: 'Producto',
  online: 'Tienda en línea',
  edad: 'Antigüedad del producto',
  escala_log: 'Tamaño habitual de la venta',
  lag1: 'Venta de la última semana',
  lag2: 'Venta de hace 2 semanas',
  lag3: 'Venta de hace 3 semanas',
  lag4: 'Venta de hace 4 semanas',
  m4: 'Promedio de 4 semanas',
  m8: 'Promedio de 8 semanas',
  m26: 'Promedio de 26 semanas',
  tendencia_anual: 'Crecimiento frente al año pasado',
  est52: 'Misma semana del año pasado',
  est52_ventana: 'Semanas cercanas del año pasado',
  est104: 'Misma semana de hace dos años',
  descuento: 'Descuento planificado',
  descuento_previo: 'Descuento de la semana anterior',
  descuento_origen: 'Descuento actual',
  semana_anio: 'Semana del año',
  mes: 'Mes',
  feriados: 'Feriados de la semana',
  navidad_final: 'Recta final de Navidad',
  post_navidad: 'Días después de Navidad',
  ev_vuelta_a_clases: 'Vuelta a clases',
  ev_dia_de_la_madre: 'Día de la Madre',
  ev_dia_del_padre: 'Día del Padre',
  ev_gratificacion_julio: 'Gratificación de julio',
  ev_cyber_abril: 'Cyber de abril',
  ev_cyber_julio: 'Cyber de julio',
  ev_cyber_noviembre: 'Cyber de noviembre',
  ev_black_friday: 'Black Friday',
  ev_navidad: 'Campaña navideña',
}

export const nombreModelo = (m: string) => MODELOS[m] ?? m.replaceAll('_', ' ')
export function nombreVariable(v: string): string {
  // `_hace52`: la misma fecha comercial, pero en la semana equivalente del año anterior.
  const base = v.replace(/_hace52$/, '')
  const nombre = VARIABLES[base] ?? base.replaceAll('_', ' ')
  return base === v ? nombre : `${nombre} (hace un año)`
}
