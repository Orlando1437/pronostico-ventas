import { cleanup } from '@testing-library/react'
import { afterEach, vi } from 'vitest'

// jsdom no trae estas API del navegador.
class ResizeObserverFalso {
  observe() {}
  unobserve() {}
  disconnect() {}
}
vi.stubGlobal('ResizeObserver', ResizeObserverFalso)
window.matchMedia = (media: string) =>
  ({ matches: false, media, addEventListener() {}, removeEventListener() {} }) as unknown as MediaQueryList

// Sin motor de maquetación, Recharts mediría 0 x 0 y no dibujaría nada.
Element.prototype.getBoundingClientRect = () =>
  ({ width: 800, height: 320, top: 0, left: 0, right: 800, bottom: 320, x: 0, y: 0, toJSON() {} }) as DOMRect

afterEach(() => {
  cleanup()
  vi.useRealTimers()
})
