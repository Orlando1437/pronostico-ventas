import { MonitorIcon, MoonIcon, SunIcon } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { useTheme, type Tema } from '@/hooks/useTheme'

const OPCIONES: Record<Tema, { icono: typeof SunIcon; nombre: string; siguiente: Tema }> = {
  sistema: { icono: MonitorIcon, nombre: 'del sistema', siguiente: 'claro' },
  claro: { icono: SunIcon, nombre: 'claro', siguiente: 'oscuro' },
  oscuro: { icono: MoonIcon, nombre: 'oscuro', siguiente: 'sistema' },
}

export function ThemeToggle() {
  const { tema, setTema } = useTheme()
  const { icono: Icono, nombre, siguiente } = OPCIONES[tema]
  const descripcion = `Tema ${nombre}. Cambiar a tema ${OPCIONES[siguiente].nombre}`

  return (
    <Button
      variant="ghost"
      size="icon-lg"
      className="pointer-coarse:size-11"
      onClick={() => setTema(siguiente)}
      aria-label={descripcion}
      title={descripcion}
    >
      <Icono aria-hidden="true" />
    </Button>
  )
}
