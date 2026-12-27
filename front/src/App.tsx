import { lazy, Suspense, useRef, useState } from 'react'
import { Encabezado } from '@/components/layout/Encabezado'
import { AvisoError, AvisoInfo } from '@/components/paneles/Avisos'
import { Espera } from '@/components/paneles/Espera'
import { Filtros } from '@/components/paneles/Filtros'
import { Precision } from '@/components/paneles/Precision'
import { ResumenNegocio } from '@/components/paneles/ResumenNegocio'
import { TablaResumen } from '@/components/paneles/TablaResumen'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { useEntrenamientos } from '@/hooks/useEntrenamientos'
import { useRecurso } from '@/hooks/useRecurso'
import { api } from '@/lib/api'
import { formatoMomento } from '@/lib/format'
import type { Agrupacion, Entrenamiento, FilaResumen } from '@/types'

// Recharts pesa: se descarga aparte, cuando ya hay algo que dibujar.
const GraficoPronostico = lazy(() => import('@/components/paneles/GraficoPronostico'))

function Tablero({ entrenamiento }: { entrenamiento: Entrenamiento }) {
  const [categoriaElegida, setCategoria] = useState('')
  const [productoElegido, setProducto] = useState<number | null>(null)
  const [tiendaId, setTienda] = useState<number | null>(null)

  const categorias = useRecurso('categorias', (s) => api.categorias(s))
  const tiendas = useRecurso('tiendas', (s) => api.tiendas(s))
  // Al abrir se muestra el primero del resumen: el producto con más unidades esperadas.
  const inicial = useRecurso('inicial', (s) =>
    api.resumen({ agrupar: 'producto', tiendaId: null, limite: 1, entrenamientoId: entrenamiento.id }, s),
  )
  const categoria =
    categoriaElegida || (inicial.cargando ? '' : (inicial.datos?.filas[0]?.categoria ?? categorias.datos?.[0] ?? ''))
  const productos = useRecurso(categoria || null, (s) => api.productos(categoria, s))
  const vigentes = productos.datos?.filter((p) => p.vigente) ?? []
  const porProducto = useRecurso(categoria ? `${entrenamiento.id}|${categoria}|${tiendaId}` : null, (s) =>
    api.resumen({ agrupar: 'producto', categoria, tiendaId, limite: 200, entrenamientoId: entrenamiento.id }, s),
  )
  // Sin elección propia: el primero de la categoría en el resumen.
  const porDefecto = porProducto.cargando
    ? undefined
    : (vigentes.find((p) => p.id === porProducto.datos?.filas[0]?.id) ?? vigentes[0])
  const productoId = (vigentes.find((p) => p.id === productoElegido) ?? porDefecto)?.id ?? null
  const grafico = useRef<HTMLDivElement>(null)

  const elegirCategoria = (c: string) => {
    setCategoria(c)
    setProducto(null)
  }
  // Cambiar de tienda no debe cambiar el producto que se está mirando.
  const elegirTienda = (id: number | null) => {
    setProducto(productoId)
    setTienda(id)
  }
  const verEnGrafico = (fila: FilaResumen, agrupar: Agrupacion, conTeclado: boolean) => {
    if (agrupar === 'categoria') elegirCategoria(fila.nombre)
    else if (agrupar === 'tienda') elegirTienda(fila.id)
    else {
      setCategoria(fila.categoria ?? categoria)
      setProducto(fila.id)
    }
    const sinAnimar = conTeclado || window.matchMedia('(prefers-reduced-motion: reduce)').matches
    grafico.current?.focus({ preventScroll: true })
    grafico.current?.scrollIntoView?.({ behavior: sinAnimar ? 'auto' : 'smooth', block: 'start' })
  }

  const serie = useRecurso(
    productoId === null ? null : `${entrenamiento.id}|${productoId}|${tiendaId}`,
    (s) => api.serie({ productoId: productoId!, tiendaId, entrenamientoId: entrenamiento.id }, s),
  )

  const errorCatalogo = categorias.error ?? tiendas.error ?? productos.error
  const sinProductos = productos.datos !== null && !vigentes.length

  return (
    <>
      <Filtros
        categorias={categorias.datos ?? []}
        productos={vigentes}
        tiendas={tiendas.datos ?? []}
        categoria={categoria}
        productoId={productoId}
        tiendaId={tiendaId}
        cargandoProductos={productos.cargando || categorias.cargando || (productoId === null && porProducto.cargando)}
        alCategoria={elegirCategoria}
        alProducto={setProducto}
        alTienda={elegirTienda}
      />
      {errorCatalogo && (
        <AvisoError
          error={errorCatalogo}
          alReintentar={() => {
            categorias.reintentar()
            tiendas.reintentar()
            productos.reintentar()
          }}
        />
      )}
      {!sinProductos && !errorCatalogo && (
        <ResumenNegocio
          resumen={porProducto}
          productoId={productoId}
          serie={serie.datos}
          sinSerie={serie.error !== null}
          tienda={tiendaId === null ? 'todas las tiendas' : (tiendas.datos?.find((t) => t.id === tiendaId)?.nombre ?? 'una tienda')}
        />
      )}
      <Card
        ref={grafico}
        tabIndex={-1}
        role="region"
        aria-labelledby="titulo-grafico"
        className="scroll-mt-3 outline-none focus-visible:ring-3 focus-visible:ring-ring/50"
      >
        <CardHeader>
          <CardTitle><h2 id="titulo-grafico">Ventas y pronóstico a 12 semanas</h2></CardTitle>
        </CardHeader>
        <CardContent>
          {serie.error ? (
            <AvisoError error={serie.error} alReintentar={serie.reintentar} />
          ) : serie.datos ? (
            <Suspense fallback={<Skeleton role="status" aria-label="Cargando gráfico" className="h-72 sm:h-96" />}>
              <GraficoPronostico serie={serie.datos} />
            </Suspense>
          ) : sinProductos ? (
            <p className="text-muted-foreground">Esta categoría no tiene productos vigentes que pronosticar.</p>
          ) : errorCatalogo ? (
            <p className="text-muted-foreground">El gráfico aparecerá cuando se cargue el catálogo.</p>
          ) : (
            <Skeleton role="status" aria-label="Cargando gráfico" className="h-72 sm:h-96" />
          )}
        </CardContent>
      </Card>
      <TablaResumen
        entrenamientoId={entrenamiento.id}
        tiendaId={tiendaId}
        tiendas={tiendas.datos ?? []}
        categoria={categoria}
        productoId={productoId}
        alElegir={verEnGrafico}
      />
      <Precision entrenamiento={entrenamiento} />
    </>
  )
}

export default function App() {
  const e = useEntrenamientos()
  const conflicto = e.errorLanzar?.code === 'ENTRENAMIENTO_EN_PROCESO'
  const fallido = e.ultimo?.estado === 'ERROR' ? e.ultimo : null

  return (
    <main className="mx-auto w-full max-w-6xl space-y-4 px-[max(0.75rem,env(safe-area-inset-left))] pt-[max(1rem,env(safe-area-inset-top))] pr-[max(0.75rem,env(safe-area-inset-right))] pb-[max(2rem,env(safe-area-inset-bottom))] sm:px-6">
      <Encabezado
        completado={e.completado}
        entrenando={e.enProceso !== null}
        lanzando={e.lanzando}
        alEntrenar={() => void e.entrenar()}
      />
      {e.error && <AvisoError error={e.error} />}
      {e.errorLanzar && !conflicto && <AvisoError error={e.errorLanzar} />}
      {conflicto && e.enProceso && (
        <AvisoInfo titulo={e.errorLanzar!.titulo} detalle={e.errorLanzar!.detalle} />
      )}
      {fallido && (
        <AvisoError
          error={{
            name: 'ApiError',
            message: '',
            titulo: `El entrenamiento del ${formatoMomento(fallido.creado_en)} falló`,
            detalle: fallido.error ?? 'No se informó la causa.',
            status: null,
            code: null,
          }}
        />
      )}
      {e.enProceso && e.completado && (
        <AvisoInfo
          titulo="Entrenamiento en proceso"
          detalle="Mientras tanto se muestra el pronóstico anterior. La pantalla se actualiza sola."
        />
      )}
      {e.completado ? (
        <Tablero entrenamiento={e.completado} />
      ) : e.lista ? (
        <Espera enCurso={e.enProceso !== null} />
      ) : (
        !e.error && <Skeleton role="status" aria-label="Cargando" className="h-72" />
      )}
    </main>
  )
}
