const MESES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'set', 'oct', 'nov', 'dic']

const entero = new Intl.NumberFormat('es-PE', { maximumFractionDigits: 0 })
const unDecimal = new Intl.NumberFormat('es-PE', { maximumFractionDigits: 1 })
const porcentaje = new Intl.NumberFormat('es-PE', { style: 'percent', maximumFractionDigits: 0 })
const porcentajeFino = new Intl.NumberFormat('es-PE', { style: 'percent', maximumFractionDigits: 1 })
const conSigno = new Intl.NumberFormat('es-PE', {
  style: 'percent',
  maximumFractionDigits: 1,
  signDisplay: 'exceptZero',
})

/** Unidades: con un decimal solo en cantidades chicas, donde importa. */
export const formatoUnidades = (n: number) => (Math.abs(n) < 100 ? unDecimal : entero).format(n)
export const formatoEntero = (n: number) => entero.format(n)
export const formatoPorcentaje = (n: number) => porcentaje.format(n)
export const formatoPorcentajeFino = (n: number) => porcentajeFino.format(n)
export const formatoVariacion = (n: number) => conSigno.format(n)

// Las fechas del contrato son `YYYY-MM-DD`: se parten a mano para no depender de la zona horaria.
function partes(fecha: string) {
  const [anio, mes, dia] = fecha.slice(0, 10).split('-').map(Number)
  return { anio, mes: MESES[mes - 1], dia }
}

export function formatoFecha(fecha: string): string {
  const { anio, mes, dia } = partes(fecha)
  return `${dia} ${mes} ${anio}`
}

export function formatoFechaEje(fecha: string): string {
  const { anio, mes } = partes(fecha)
  return `${mes} ${String(anio).slice(2)}`
}

/** Fecha y hora de un instante ISO, en la hora del navegador. */
export function formatoMomento(iso: string): string {
  const d = new Date(iso)
  const hora = `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
  return `${d.getDate()} ${MESES[d.getMonth()]} ${d.getFullYear()}, ${hora}`
}

const compacto = new Intl.NumberFormat('es-PE', { notation: 'compact', maximumFractionDigits: 1 })
/** Marcas del eje: las cifras grandes se abrevian para que no se corten. */
export const formatoEje = (n: number) => (Math.abs(n) < 10_000 ? formatoUnidades(n) : compacto.format(n))
export const formatoDias = (n: number) => `${n} ${n === 1 ? 'día' : 'días'} sin stock`
