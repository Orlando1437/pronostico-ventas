# pronostico-ventas

Pronóstico semanal de ventas por producto y tienda (12 semanas, p10/p50/p90) con LightGBM, medido con backtest.
Proyecto de portafolio personal: datos ficticios (`scripts/crear_datos.py`, semilla fija), nada de Deltron.

## Servicios (docker compose; puertos elegidos con la skill puertos-docker)
- `pronostico-db` postgres:16 :5436 · `pronostico-api` :8007 · `pronostico-front` :5170 (nginx). Atados a `127.0.0.1`
  (sin autenticación): no quitarlo.
- Al arrancar la API: `alembic upgrade head` → `cargar_datos.py` (solo si la tabla está vacía; `datos/` montado ro)
  → si no hay entrenamiento COMPLETADO lanza uno (~100-120 s con backtest). Uno EN_PROCESO de un arranque anterior
  queda ERROR "interrumpido".
- `OMP_NUM_THREADS=4`: con 16 hilos LightGBM se atasca en Docker/WSL2 (un ajuste pasó de 12 s a minutos).
- `.env` raíz = DB_* (gitignored). `service/src/.env` para correr la API o las pruebas fuera de Docker (localhost:5436).
- Cambiar `scripts/crear_datos.py` → regenerar `datos/` y recrear el volumen de la base (o vaciar las tablas).

## Modelo (`service/src/app/services`)
- `serie_semanal.py`: diario → panel semanal; `demanda` corrige días sin stock (×7/días con stock; ≥5 días sin stock → NaN).
  `semana_del_anio`: la ISO 53 cuenta como 1 (si no, la semana del 28-dic-2026 salía al doble).
- `modelos.py`: `preparar` arma matrices [series × semanas] (`Datos`); modelos con `ajustar(d, origen)` /
  `predecir(d, origen, H)`. LightGBM global directo (h es variable), cantidades / media de 13 semanas, cuantiles 0.08/0.92
  (con 0.10/0.90 la cobertura daba 76 %). Variables solo con lo conocido en el origen; calendario y descuento planificado de la semana objetivo.
- `evaluacion.py`: backtest de origen móvil, se mide solo en semanas limpias (completas y sin días sin stock).
- `entrenamiento_service.py`: hilo en segundo plano con su propia sesión; índice único impide dos EN_PROCESO; pronóstico
  y estado COMPLETADO en una transacción. `pronostico_service.py`: suma de tiendas/semanas con rango en cuadratura
  (supone independencia; cobertura real 69-78 %, se dice "rango aproximado").
- **Cambiar el modelo o las variables → correr las evals y comparar con `evals/resultados/`.** Mirar también el
  pronóstico real de fin de año: el backtest no cubre diciembre (se midió aparte, ver COMO-FUNCIONA §6).

## Pruebas (desde service/src, venv en service/.venv, Python 3.14)
- `..\.venv\Scripts\python -m pytest` (base `pronostico_test`, 6 productos × 2 tiendas, 20 rondas) · pyflakes app migraciones
  tests cargar_datos.py ../../scripts ../../evals · `alembic check` · `bandit -r app -ll` · `pip-audit -r requirements.txt`
  (CVE-2026-92786 de lightgbm sin corrección: no aplica, no se cargan modelos de archivo; el CI lo ignora con nota).
- Prueba de fuga en `test_entrenamientos.py`: cambiar ventas futuras no debe cambiar el pronóstico.
- Evals: `service/.venv/Scripts/python evals/evaluar.py --etiqueta "..."` (~85 s). Mejor medido: v3, WAPE 20,4 %,
  cobertura 80,1 %, piso 19,0 %.

## Front (`front/`): React + Vite + TS + Tailwind v4 + shadcn/ui + Recharts, oxlint, vitest
- `npm test && npm run lint && npm run build`. CSP en `cabeceras-seguridad.conf` (origen de la API desde `VITE_API_URL`).
- Skills de diseño en `front/.claude/` + `front/skills-lock.json` (en `.gitignore`). Usarlas en todo cambio de pantalla.
