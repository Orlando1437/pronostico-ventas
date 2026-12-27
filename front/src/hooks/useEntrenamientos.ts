import { useCallback, useEffect, useState } from 'react'
import { api, comoApiError, type ApiError } from '@/lib/api'
import type { Entrenamiento } from '@/types'

export const ESPERA_MS = 3000

/**
 * Lista de entrenamientos. Vuelve a consultar cada 3 s mientras haya uno en proceso o todavía
 * no exista ninguno completado (el primero lo lanza la API sola al arrancar).
 */
export function useEntrenamientos() {
  const [lista, setLista] = useState<Entrenamiento[] | null>(null)
  const [error, setError] = useState<ApiError | null>(null)
  const [vuelta, setVuelta] = useState(0)
  const [lanzando, setLanzando] = useState(false)
  const [errorLanzar, setErrorLanzar] = useState<ApiError | null>(null)

  const enProceso = lista?.find((e) => e.estado === 'EN_PROCESO') ?? null
  const completado = lista?.find((e) => e.estado === 'COMPLETADO') ?? null
  const consultar = !lista || !completado || enProceso !== null

  useEffect(() => {
    const control = new AbortController()
    let reloj: ReturnType<typeof setTimeout> | undefined
    const leer = async () => {
      try {
        const nueva = await api.entrenamientos(control.signal)
        if (control.signal.aborted) return
        setLista(nueva)
        setError(null)
        if (nueva.some((e) => e.estado === 'EN_PROCESO') || !nueva.some((e) => e.estado === 'COMPLETADO')) {
          reloj = setTimeout(leer, ESPERA_MS)
        }
      } catch (e) {
        if (control.signal.aborted) return
        setError(comoApiError(e))
        reloj = setTimeout(leer, ESPERA_MS)
      }
    }
    void leer()
    return () => {
      control.abort()
      clearTimeout(reloj)
    }
  }, [vuelta])

  const entrenar = useCallback(async () => {
    setLanzando(true)
    setErrorLanzar(null)
    try {
      const nuevo = await api.entrenar()
      setLista((previa) => [nuevo, ...(previa ?? []).filter((e) => e.id !== nuevo.id)])
    } catch (e) {
      setErrorLanzar(comoApiError(e))
    } finally {
      setLanzando(false)
      // También tras un 409: hay un entrenamiento en curso que conviene seguir.
      setVuelta((v) => v + 1)
    }
  }, [])

  return {
    lista,
    error,
    ultimo: lista?.[0] ?? null,
    completado,
    enProceso,
    consultando: consultar,
    lanzando,
    errorLanzar,
    entrenar,
  }
}
