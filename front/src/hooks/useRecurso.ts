import { useEffect, useRef, useState } from 'react'
import { comoApiError, type ApiError } from '@/lib/api'

interface Estado<T> {
  clave: string | null
  datos: T | null
  error: ApiError | null
}

/**
 * Pide datos cada vez que cambia `clave` (con `null` no pide nada). Mientras llega la nueva
 * respuesta no devuelve la anterior, para no mostrar cifras de otro filtro.
 */
export function useRecurso<T>(clave: string | null, pedir: (signal: AbortSignal) => Promise<T>) {
  const [estado, setEstado] = useState<Estado<T>>({ clave: null, datos: null, error: null })
  const [intento, setIntento] = useState(0)
  const ultimaPeticion = useRef(pedir)
  useEffect(() => {
    ultimaPeticion.current = pedir
  })

  useEffect(() => {
    if (clave === null) return
    const control = new AbortController()
    ultimaPeticion.current(control.signal).then(
      (datos) => {
        if (!control.signal.aborted) setEstado({ clave, datos, error: null })
      },
      (error: unknown) => {
        if (!control.signal.aborted) setEstado({ clave, datos: null, error: comoApiError(error) })
      },
    )
    return () => control.abort()
  }, [clave, intento])

  const alDia = clave !== null && estado.clave === clave
  return {
    datos: alDia ? estado.datos : null,
    error: alDia ? estado.error : null,
    cargando: clave !== null && !alDia,
    reintentar: () => {
      setEstado({ clave: null, datos: null, error: null })
      setIntento((n) => n + 1)
    },
  }
}
