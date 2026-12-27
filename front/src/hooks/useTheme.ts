import { useEffect, useState } from 'react'

export type Tema = 'sistema' | 'claro' | 'oscuro'

function temaGuardado(): Tema {
  try {
    const valor = localStorage.getItem('tema')
    return valor === 'claro' || valor === 'oscuro' ? valor : 'sistema'
  } catch {
    return 'sistema'
  }
}

export function useTheme() {
  const [tema, setTema] = useState<Tema>(temaGuardado)

  useEffect(() => {
    const consulta = window.matchMedia('(prefers-color-scheme: dark)')
    const aplicar = () => {
      const oscuro = tema === 'oscuro' || (tema === 'sistema' && consulta.matches)
      document.documentElement.classList.toggle('dark', oscuro)
      document
        .querySelector('meta[name="theme-color"]')
        ?.setAttribute('content', getComputedStyle(document.body).backgroundColor)
    }
    aplicar()
    try {
      localStorage.setItem('tema', tema)
    } catch {
      // Almacenamiento bloqueado: el tema dura lo que dure la pestaña.
    }
    consulta.addEventListener('change', aplicar)
    return () => consulta.removeEventListener('change', aplicar)
  }, [tema])

  return { tema, setTema }
}
