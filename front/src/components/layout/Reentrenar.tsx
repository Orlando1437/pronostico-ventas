import { RefreshCwIcon } from 'lucide-react'
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from '@/components/ui/alert-dialog'
import { Button } from '@/components/ui/button'
import { Spinner } from '@/components/ui/spinner'

/** Acción secundaria: tarda y reemplaza el pronóstico, así que pide confirmación. */
export function Reentrenar({ ocupado, alEntrenar }: { ocupado: boolean; alEntrenar: () => void }) {
  return (
    <div className="space-y-1">
      <AlertDialog>
        <AlertDialogTrigger asChild>
          <Button variant="outline" className="pointer-coarse:h-11" disabled={ocupado} aria-describedby="duracion-entrenar">
            {ocupado ? <Spinner aria-hidden="true" /> : <RefreshCwIcon aria-hidden="true" />}
            {ocupado ? 'Entrenando…' : 'Volver a entrenar'}
          </Button>
        </AlertDialogTrigger>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>¿Volver a entrenar el modelo?</AlertDialogTitle>
            <AlertDialogDescription>
              Tarda unos 2 minutos. Mientras tanto se sigue mostrando el pronóstico actual, y al terminar
              se reemplaza por el nuevo.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel className="pointer-coarse:h-11">Cancelar</AlertDialogCancel>
            <AlertDialogAction className="pointer-coarse:h-11" onClick={alEntrenar}>
              Entrenar ahora
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
      <p id="duracion-entrenar" className="text-xs text-muted-foreground">Tarda unos 2 minutos.</p>
    </div>
  )
}
