import type { Agrupacion, Entrenamiento, Producto, Resumen, Serie, Tienda } from '@/types'

export const API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8007').replace(/\/+$/, '')

/** Error de la API con el formato RFC 9457 (title + detail + code). */
export class ApiError extends Error {
  readonly titulo: string
  readonly detalle: string
  readonly status: number | null
  readonly code: string | null

  constructor(titulo: string, detalle: string, status: number | null = null, code: string | null = null) {
    super(`${titulo}: ${detalle}`)
    this.name = 'ApiError'
    this.titulo = titulo
    this.detalle = detalle
    this.status = status
    this.code = code
  }
}

export function comoApiError(error: unknown): ApiError {
  if (error instanceof ApiError) return error
  return new ApiError('Algo salió mal', error instanceof Error ? error.message : String(error))
}

async function errorDeRespuesta(respuesta: Response): Promise<ApiError> {
  const cuerpo = (await respuesta.json().catch(() => null)) as Record<string, unknown> | null
  const texto = (valor: unknown) => (typeof valor === 'string' && valor ? valor : null)
  return new ApiError(
    texto(cuerpo?.title) ?? `Error ${respuesta.status}`,
    texto(cuerpo?.detail) ?? 'El servidor no pudo completar la solicitud.',
    respuesta.status,
    texto(cuerpo?.code),
  )
}

async function pedir<T>(ruta: string, init?: RequestInit): Promise<T> {
  let respuesta: Response
  try {
    respuesta = await fetch(`${API_URL}${ruta}`, init)
  } catch (error) {
    if (init?.signal?.aborted) throw error
    throw new ApiError(
      'Sin conexión con el servidor',
      `No se pudo conectar con ${API_URL}. Comprueba que la API esté encendida.`,
    )
  }
  if (!respuesta.ok) throw await errorDeRespuesta(respuesta)
  const cuerpo = (await respuesta.json().catch(() => null)) as T | null
  if (cuerpo === null) {
    throw new ApiError('Respuesta no válida', 'El servidor respondió con un formato inesperado.')
  }
  return cuerpo
}

function consulta(parametros: Record<string, string | number | null | undefined>): string {
  const q = new URLSearchParams()
  for (const [clave, valor] of Object.entries(parametros)) {
    if (valor !== null && valor !== undefined && valor !== '') q.set(clave, String(valor))
  }
  return `?${q}`
}

export const api = {
  tiendas: (signal?: AbortSignal) => pedir<Tienda[]>('/api/tiendas', { signal }),
  categorias: (signal?: AbortSignal) => pedir<string[]>('/api/categorias', { signal }),
  productos: (categoria: string, signal?: AbortSignal) =>
    pedir<Producto[]>(`/api/productos${consulta({ categoria })}`, { signal }),
  entrenamientos: (signal?: AbortSignal) =>
    pedir<Entrenamiento[]>('/api/entrenamientos?limite=10', { signal }),
  entrenar: () =>
    pedir<Entrenamiento>('/api/entrenamientos', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ con_backtest: true }),
    }),
  serie: (
    p: { productoId: number; tiendaId: number | null; entrenamientoId: number },
    signal?: AbortSignal,
  ) =>
    pedir<Serie>(
      `/api/pronosticos/serie${consulta({
        producto_id: p.productoId,
        tienda_id: p.tiendaId,
        semanas_historia: 52,
        entrenamiento_id: p.entrenamientoId,
      })}`,
      { signal },
    ),
  resumen: (
    p: {
      agrupar: Agrupacion
      tiendaId: number | null
      entrenamientoId: number
      categoria?: string
      limite?: number
    },
    signal?: AbortSignal,
  ) =>
    pedir<Resumen>(
      `/api/pronosticos/resumen${consulta({
        agrupar: p.agrupar,
        tienda_id: p.tiendaId,
        categoria: p.categoria,
        limite: p.limite ?? 20,
        entrenamiento_id: p.entrenamientoId,
      })}`,
      { signal },
    ),
}
