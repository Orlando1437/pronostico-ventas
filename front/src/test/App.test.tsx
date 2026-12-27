import { act, fireEvent, render, screen, within } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import App from '@/App'
import '@/components/paneles/GraficoPronostico' // precargado: en la app va en diferido
import { API_URL } from '@/lib/api'
import { formatoDias, formatoEje } from '@/lib/format'
import { compararModelos } from '@/lib/modelos'
import { nombreVariable } from '@/lib/textos'
import * as datos from '@/test/datos'
import type { Entrenamiento } from '@/types'

const json = (cuerpo: unknown, status = 200) =>
  new Response(JSON.stringify(cuerpo), {
    status,
    headers: { 'Content-Type': status < 400 ? 'application/json' : 'application/problem+json' },
  })

const problema = (status: number, code: string, title: string, detail: string) =>
  json({ type: 'about:blank', title, status, detail, code }, status)

let lista: Entrenamiento[]
let responder: Record<string, (url: URL) => Response>
let pedidas: string[]

beforeEach(() => {
  lista = [datos.completado]
  pedidas = []
  responder = {
    'GET /api/entrenamientos': () => json(lista),
    'GET /api/categorias': () => json(datos.categorias),
    'GET /api/tiendas': () => json(datos.tiendas),
    'GET /api/productos': () => json(datos.productos),
    'GET /api/pronosticos/serie': () => json(datos.serie),
    'GET /api/pronosticos/resumen': () => json(datos.resumen),
  }
  vi.stubGlobal('fetch', async (entrada: string, init?: RequestInit) => {
    const url = new URL(entrada)
    const clave = `${init?.method ?? 'GET'} ${url.pathname}`
    pedidas.push(`${clave}${url.search}`)
    const ruta = responder[clave]
    if (!ruta) throw new Error(`Sin simulación para ${clave}`)
    return ruta(url)
  })
})

/** Deja correr las promesas pendientes y avanza el reloj falso. */
const avanzar = (ms = 0) => act(() => vi.advanceTimersByTimeAsync(ms))

async function montar() {
  vi.useFakeTimers()
  const vista = render(<App />)
  // Cadena: entrenamientos → categorías → productos → serie.
  for (let i = 0; i < 4; i++) await avanzar()
  return vista
}

function confirmarEntrenamiento() {
  fireEvent.click(screen.getByRole('button', { name: 'Volver a entrenar' }))
  fireEvent.click(screen.getByRole('button', { name: 'Entrenar ahora' }))
}

const consultasEntrenamientos = () => pedidas.filter((p) => p.startsWith('GET /api/entrenamientos')).length

describe('pantalla', () => {
  it('muestra la espera del primer entrenamiento y se actualiza sola', async () => {
    lista = [{ ...datos.enProceso, id: 1 }]
    await montar()
    expect(screen.getByRole('heading', { name: 'Entrenando el primer modelo' })).toBeTruthy()
    expect(screen.getByText(/tarda unos 2 minutos/)).toBeTruthy()
    expect((screen.getByRole('button', { name: /Entrenando/ }) as HTMLButtonElement).disabled).toBe(true)
    expect(pedidas.some((p) => p.includes('/api/pronosticos'))).toBe(false)

    lista = [datos.completado]
    await avanzar(3000)
    for (let i = 0; i < 4; i++) await avanzar()
    expect(screen.queryByRole('heading', { name: 'Entrenando el primer modelo' })).toBeNull()
    expect(screen.getByRole('list', { name: 'Leyenda' })).toBeTruthy()
  })

  it('dibuja el gráfico con marcas, nota de rango aproximado y tabla de datos', async () => {
    const { container } = await montar()
    expect((screen.getByLabelText('Producto') as HTMLSelectElement).value).toBe('1')
    expect(screen.queryByRole('option', { name: /descontinuada/ })).toBeNull()
    expect(screen.getByRole('figure', { name: /Nimbus 14, todas las tiendas/ })).toBeTruthy()
    expect(container.querySelectorAll('[data-marca="sin-stock"]')).toHaveLength(1)
    expect(container.querySelectorAll('[data-marca="promocion"]')).toHaveLength(1)
    expect(screen.getByText(/Rango aproximado/)).toBeTruthy()
    const tabla = screen.getByRole('region', { name: 'Datos del gráfico', hidden: true })
    expect(tabla.textContent).toContain('21 dic 2026')
    expect(tabla.textContent).toContain('Promoción 15')
    expect(pedidas.find((p) => p.includes('/serie'))).toBe(
      'GET /api/pronosticos/serie?producto_id=1&semanas_historia=52&entrenamiento_id=3',
    )
  })

  it('muestra los datos del entrenamiento y la comparación de modelos', async () => {
    await montar()
    const cabecera = screen.getByLabelText('Último entrenamiento')
    expect(cabecera.textContent).toContain('Semana del 14 dic 2026')
    expect(cabecera.textContent).toContain('20.4')
    expect(cabecera.textContent).toContain('80')
    expect(screen.getByText(/LightGBM se equivoca 32\s?% menos/)).toBeTruthy()
    expect(screen.getByText('Semanas cercanas del año pasado')).toBeTruthy()
  })

  it('muestra la tabla de las próximas 4 semanas y permite reagrupar y filtrar por tienda', async () => {
    await montar()
    const fila = screen.getByRole('row', { name: /Mouse inalámbrico/ })
    expect(within(fila).getByText('1,812')).toBeTruthy()
    expect(within(fila).getByText(/\+27/)).toBeTruthy()
    expect(screen.getByRole('row', { name: /Teclado K1/ }).textContent).toContain('Sin base')

    fireEvent.change(screen.getByLabelText('Tienda'), { target: { value: '2' } })
    await avanzar()
    expect(pedidas.at(-1)).toContain('tienda_id=2')

    responder['GET /api/pronosticos/resumen'] = () => json({ ...datos.resumen, agrupar: 'tienda' })
    fireEvent.click(screen.getByRole('radio', { name: 'Tienda' }))
    await avanzar()
    expect(pedidas.at(-1)).toContain('agrupar=tienda')
    expect(pedidas.at(-1)).not.toContain('tienda_id')
  })

  it('reentrena: EN_PROCESO, consulta cada 3 s y termina en COMPLETADO', async () => {
    responder['POST /api/entrenamientos'] = () => {
      lista = [datos.enProceso, datos.completado]
      return json(datos.enProceso, 202)
    }
    await montar()
    await avanzar(10_000)
    expect(consultasEntrenamientos()).toBe(1)

    confirmarEntrenamiento()
    await avanzar()
    expect(screen.getByText('Entrenamiento en proceso')).toBeTruthy()
    expect(screen.getByRole('button', { name: /Entrenando/ })).toBeTruthy()
    expect(screen.getByRole('list', { name: 'Leyenda' })).toBeTruthy()

    const antes = consultasEntrenamientos()
    await avanzar(3000)
    expect(consultasEntrenamientos()).toBe(antes + 1)

    lista = [{ ...datos.completado, id: 4 }, datos.completado]
    await avanzar(3000)
    for (let i = 0; i < 4; i++) await avanzar()
    expect(screen.queryByText('Entrenamiento en proceso')).toBeNull()
    expect(screen.getByRole('button', { name: 'Volver a entrenar' })).toBeTruthy()
    expect(pedidas.some((p) => p.includes('/serie') && p.includes('entrenamiento_id=4'))).toBe(true)
    const total = consultasEntrenamientos()
    await avanzar(10_000)
    expect(consultasEntrenamientos()).toBe(total)
  })

  it('ante un 409 al reentrenar avisa y sigue el entrenamiento en curso', async () => {
    responder['POST /api/entrenamientos'] = () => {
      lista = [datos.enProceso, datos.completado]
      return problema(409, 'ENTRENAMIENTO_EN_PROCESO', 'Ya hay un entrenamiento', 'Espera a que termine.')
    }
    await montar()
    confirmarEntrenamiento()
    await avanzar()
    expect(screen.getByText('Ya hay un entrenamiento')).toBeTruthy()
    expect(screen.getByText('Espera a que termine.')).toBeTruthy()
    expect(screen.getByRole('button', { name: /Entrenando/ })).toBeTruthy()
  })

  it('muestra title y detail de un error RFC 9457 y permite reintentar', async () => {
    responder['GET /api/pronosticos/serie'] = () =>
      problema(404, 'PRODUCTO_NO_ENCONTRADO', 'Producto no encontrado', 'No existe el producto 1.')
    await montar()
    expect(screen.getByRole('alert').textContent).toContain('Producto no encontrado')
    expect(screen.getByRole('alert').textContent).toContain('No existe el producto 1.')

    responder['GET /api/pronosticos/serie'] = () => json(datos.serie)
    fireEvent.click(screen.getByRole('button', { name: 'Reintentar' }))
    await avanzar()
    expect(screen.queryByRole('alert')).toBeNull()
    expect(screen.getByRole('list', { name: 'Leyenda' })).toBeTruthy()
  })

  it('avisa si no hay conexión y se recupera sola', async () => {
    const bien = responder['GET /api/entrenamientos']
    responder['GET /api/entrenamientos'] = () => {
      throw new TypeError('Failed to fetch')
    }
    await montar()
    expect(screen.getByRole('alert').textContent).toContain(`No se pudo conectar con ${API_URL}`)
    responder['GET /api/entrenamientos'] = bien
    await avanzar(3000)
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('muestra la causa de un entrenamiento fallido', async () => {
    lista = [{ ...datos.enProceso, estado: 'ERROR', error: 'Sin datos de ventas' }, datos.completado]
    await montar()
    expect(screen.getByRole('alert').textContent).toContain('Sin datos de ventas')
  })
})

describe('datos extremos y diferencias de la API real', () => {
  it('traduce las variables de calendario y abrevia el eje', () => {
    expect(nombreVariable('ev_gratificacion_julio')).toBe('Gratificación de julio')
    expect(nombreVariable('ev_black_friday_hace52')).toBe('Black Friday (hace un año)')
    expect(formatoEje(9999)).not.toBe(formatoEje(123_456_789))
    expect(formatoEje(123_456_789).length).toBeLessThan(8)
    expect(formatoDias(1)).toBe('1 día sin stock')
  })

  it('pinta filas por categoría con id nulo y cuenta los productos reales', async () => {
    responder['GET /api/pronosticos/resumen'] = (url) => {
      const agrupar = url.searchParams.get('agrupar')
      const filas = agrupar === 'categoria'
        ? datos.resumen.filas.map((f, i) => ({ ...f, id: null, nombre: `Categoría ${i}` }))
        : datos.resumen.filas
      return json({ ...datos.resumen, agrupar, filas })
    }
    await montar()
    expect(screen.getByText(/2 productos con más unidades/)).toBeTruthy()
    fireEvent.click(screen.getByRole('radio', { name: 'Categoría' }))
    await avanzar()
    expect(screen.getAllByRole('rowheader', { name: /^Categoría \d/ })).toHaveLength(2)
  })

  it('con cero filas no anuncia 20 productos', async () => {
    responder['GET /api/pronosticos/resumen'] = () => json({ ...datos.resumen, filas: [] })
    await montar()
    expect(screen.getByText('No hay pronóstico para esta selección.')).toBeTruthy()
    expect(screen.queryByText(/productos con más unidades/)).toBeNull()
  })
})

/** Catálogo y resumen con dos categorías, para probar la navegación entre ellas. */
function conDosCategorias() {
  const nombres: [number, string, string][] = [
    [1, 'Nimbus 14', 'Laptops'],
    [2, 'Zephyr 15', 'Laptops'],
    [12, 'Base refrigerante', 'Accesorios'],
    [13, 'Teclado K1', 'Accesorios'],
  ]
  const productos = nombres.map(([id, nombre, categoria]) => ({ ...datos.productos[1], id, nombre, categoria }))
  // Ordenados por unidades: el primero del resumen no es el primero alfabético.
  const filas = [13, 2, 12, 1].map((id, i) => {
    const p = productos.find((x) => x.id === id)!
    return { ...datos.resumen.filas[0], id, nombre: p.nombre, categoria: p.categoria, p50: 900 - i * 100 }
  })
  const una = (agrupar: string, id: number | null, nombre: string) =>
    json({ ...datos.resumen, agrupar, filas: [{ ...datos.resumen.filas[0], id, nombre, categoria: null }] })
  responder['GET /api/productos'] = (url) =>
    json(productos.filter((p) => p.categoria === url.searchParams.get('categoria')))
  responder['GET /api/pronosticos/resumen'] = (url) => {
    const agrupar = url.searchParams.get('agrupar')
    if (agrupar === 'tienda') return una(agrupar, 2, 'Miraflores')
    if (agrupar === 'categoria') return una(agrupar, null, 'Laptops')
    const categoria = url.searchParams.get('categoria')
    return json({ ...datos.resumen, filas: filas.filter((f) => !categoria || f.categoria === categoria) })
  }
}

const elegido = (etiqueta: string) => (screen.getByLabelText(etiqueta) as HTMLSelectElement).value

async function asentar() {
  for (let i = 0; i < 4; i++) await avanzar()
}

describe('resumen de negocio', () => {
  const region = () => screen.getByRole('region', { name: /próximas 4 semanas/ })

  it('muestra unidades, rango, variación neutra y la próxima promoción del producto elegido', async () => {
    conDosCategorias()
    await montar()
    const texto = region().textContent
    expect(texto).toContain('Teclado K1: próximas 4 semanas')
    expect(texto).toContain('900')
    expect(texto).toContain('1,700 a 1,930')
    expect(texto).toMatch(/\+27/)
    expect(texto).toContain('Entonces se vendieron 640')
    expect(texto).toMatch(/15\s?% de descuento/)
    expect(texto).toContain('Semana del 21 dic 2026')
    expect(region().querySelector('.text-exito, .text-destructive-texto')).toBeNull()
  })

  it('dice cuando no hay año anterior ni promoción', async () => {
    responder['GET /api/pronosticos/resumen'] = () =>
      json({ ...datos.resumen, filas: [{ ...datos.resumen.filas[1], id: 1, nombre: 'Nimbus 14' }] })
    responder['GET /api/pronosticos/serie'] = () =>
      json({ ...datos.serie, pronostico: datos.serie.pronostico.map((p) => ({ ...p, descuento_plan: 0 })) })
    await montar()
    expect(region().textContent).toContain('Sin base')
    expect(region().textContent).toContain('No hay ventas de entonces')
    expect(region().textContent).toContain('Ninguna')
  })
})

describe('tocar una fila para verla en el gráfico', () => {
  const boton = (nombre: RegExp) => screen.getByRole('button', { name: nombre })

  it('abre con el primer producto del resumen, no el primero alfabético', async () => {
    conDosCategorias()
    await montar()
    expect(elegido('Categoría')).toBe('Accesorios')
    expect(elegido('Producto')).toBe('13')
    expect(boton(/Teclado K1.*Ver en el gráfico/).getAttribute('aria-current')).toBe('true')
    expect(pedidas.filter((p) => p.includes('/serie')).every((p) => p.includes('producto_id=13'))).toBe(true)
  })

  it('por producto cambia categoría y producto, enfoca el gráfico y desplaza', async () => {
    conDosCategorias()
    const desplazar = vi.fn()
    Element.prototype.scrollIntoView = desplazar
    await montar()
    fireEvent.click(boton(/Zephyr 15/), { detail: 1 })
    await asentar()
    expect(elegido('Categoría')).toBe('Laptops')
    expect(elegido('Producto')).toBe('2')
    expect(desplazar).toHaveBeenLastCalledWith({ behavior: 'smooth', block: 'start' })
    expect(document.activeElement).toBe(screen.getByRole('region', { name: /Ventas y pronóstico/ }))

    // Con teclado (detail 0) no se anima.
    fireEvent.click(boton(/Base refrigerante/))
    expect(desplazar).toHaveBeenLastCalledWith({ behavior: 'auto', block: 'start' })
  })

  it('por tienda cambia solo la tienda', async () => {
    conDosCategorias()
    await montar()
    fireEvent.click(screen.getByRole('radio', { name: 'Tienda' }))
    await asentar()
    fireEvent.click(boton(/Miraflores/))
    await asentar()
    expect(elegido('Tienda')).toBe('2')
    expect(elegido('Producto')).toBe('13')
  })

  it('por categoría cambia la categoría y elige su primer producto del resumen', async () => {
    conDosCategorias()
    await montar()
    fireEvent.click(screen.getByRole('radio', { name: 'Categoría' }))
    await asentar()
    fireEvent.click(boton(/Laptops/))
    await asentar()
    expect(elegido('Categoría')).toBe('Laptops')
    expect(elegido('Producto')).toBe('2')
  })
})

describe('volver a entrenar', () => {
  it('es secundario, avisa la duración y no hace POST sin confirmar', async () => {
    await montar()
    const boton = screen.getByRole('button', { name: 'Volver a entrenar' })
    expect(boton.getAttribute('data-variant')).toBe('outline')
    expect(screen.getByText('Tarda unos 2 minutos.')).toBeTruthy()

    fireEvent.click(boton)
    expect(screen.getByRole('alertdialog').textContent).toContain('2 minutos')
    fireEvent.click(screen.getByRole('button', { name: 'Cancelar' }))
    await avanzar()
    expect(screen.queryByRole('alertdialog')).toBeNull()
    expect(pedidas.some((p) => p.startsWith('POST'))).toBe(false)
  })
})

describe('comparación con métodos simples', () => {
  it('muestra la mejora frente al año pasado y frente al mejor método simple', async () => {
    await montar()
    const cabecera = screen.getByLabelText('Último entrenamiento').textContent
    expect(cabecera).toMatch(/32\s?% menos de error/)
    expect(cabecera).toMatch(/20\s?% menos de error/)
    expect(screen.getByText(/mejor método simple \(Estacional ajustado\)/).textContent).toMatch(/20\s?% menos/)
  })

  it('calcula el mejor método simple a partir de las métricas', () => {
    const modelos = datos.completado.metricas!.modelos.map((m) =>
      m.modelo === 'naive_estacional' ? { ...m, wape: 0.22 } : m,
    )
    expect(compararModelos(modelos).mejorSimple?.modelo).toBe('naive_estacional')
    expect(compararModelos([]).mejorSimple).toBeNull()
  })
})
