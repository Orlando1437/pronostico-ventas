import { Card, CardContent } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { Spinner } from '@/components/ui/spinner'

export function Espera({ enCurso }: { enCurso: boolean }) {
  return (
    <Card>
      <CardContent className="space-y-4">
        <div role="status" className="flex items-start gap-3">
          <Spinner aria-hidden="true" className="mt-1 size-5 shrink-0" />
          <div className="space-y-1">
            <h2 className="text-base font-medium">
              {enCurso ? 'Entrenando el primer modelo' : 'Todavía no hay un pronóstico'}
            </h2>
            <p className="max-w-[65ch] text-muted-foreground">
              El primer entrenamiento tarda unos 2 minutos: se miden los modelos con períodos pasados y
              se calculan las próximas 12 semanas. Esta pantalla se actualiza sola cuando termine.
            </p>
          </div>
        </div>
        <Skeleton aria-hidden="true" className="h-56 w-full" />
      </CardContent>
    </Card>
  )
}
