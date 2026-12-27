import { CircleAlertIcon, InfoIcon } from 'lucide-react'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import type { ApiError } from '@/lib/api'

export function AvisoError({ error, alReintentar }: { error: ApiError; alReintentar?: () => void }) {
  return (
    <Alert variant="destructive">
      <CircleAlertIcon aria-hidden="true" />
      <AlertTitle className="min-w-0 wrap-anywhere">{error.titulo}</AlertTitle>
      <AlertDescription className="min-w-0 wrap-anywhere">
        <p>{error.detalle}</p>
        {alReintentar && (
          <Button variant="outline" size="sm" className="mt-2 pointer-coarse:h-11" onClick={alReintentar}>
            Reintentar
          </Button>
        )}
      </AlertDescription>
    </Alert>
  )
}

export function AvisoInfo({ titulo, detalle }: { titulo: string; detalle: string }) {
  return (
    <Alert role="status">
      <InfoIcon aria-hidden="true" />
      <AlertTitle>{titulo}</AlertTitle>
      <AlertDescription>{detalle}</AlertDescription>
    </Alert>
  )
}
