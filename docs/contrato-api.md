# Contrato de la API (v1)

Base: `http://localhost:8007`. JSON en UTF-8. Fechas `YYYY-MM-DD`; una "semana" se nombra por su lunes.
Errores en formato RFC 9457 (`application/problem+json`: `type`, `title`, `status`, `detail`, `code`).

## Salud
`GET /health` → `200 {"status": "ok"}`

## Catálogo
`GET /api/tiendas` → `[{"id": 1, "nombre": "Lima Centro", "ciudad": "Lima", "tipo": "FISICA"}]`

`GET /api/productos?categoria=Laptops` → `[{"id": 1, "sku": "SKU-0001", "nombre": "Nimbus 14", "categoria": "Laptops",
"precio_lista": 3150.0, "vigente": true}]`. `vigente=false` si tiene `fecha_baja` (no se pronostica).

`GET /api/categorias` → `["Accesorios", "Audio", ...]`

## Entrenamientos
`POST /api/entrenamientos` cuerpo opcional `{"con_backtest": true}` → `202` con el entrenamiento creado
(`estado: "EN_PROCESO"`). Corre en segundo plano: mide los 4 modelos con períodos pasados (si `con_backtest`), entrena
LightGBM con toda la historia y guarda el pronóstico de 12 semanas. Si ya hay uno `EN_PROCESO` → `409`
(`code: "ENTRENAMIENTO_EN_PROCESO"`).

`GET /api/entrenamientos?limite=10` → lista (más reciente primero) con la forma de abajo.

`GET /api/entrenamientos/{id}` → `404` (`ENTRENAMIENTO_NO_ENCONTRADO`) si no existe.
```json
{
  "id": 3, "estado": "COMPLETADO", "modelo": "lightgbm",
  "ultima_semana": "2026-12-14", "horizonte": 12,
  "creado_en": "2026-12-26T19:30:00Z", "terminado_en": "2026-12-26T19:32:10Z", "segundos": 130.2,
  "error": null,
  "metricas": {
    "origenes": ["2026-03-09", "..."],
    "modelos": [
      {"modelo": "lightgbm", "descripcion": "...", "wape": 0.204, "mae": 7.16, "sesgo": -0.029, "cobertura_80": 0.803},
      {"modelo": "estacional_ajustado", "descripcion": "...", "wape": 0.254, "mae": 8.91, "sesgo": -0.02, "cobertura_80": null}
    ]
  },
  "importancia": [{"variable": "est52_ventana", "peso": 0.21}]
}
```
`metricas` es `null` sin backtest; `modelos` va ordenado por `wape` ascendente. Estados: `EN_PROCESO`, `COMPLETADO`, `ERROR`.

Al arrancar, si no hay ningún entrenamiento `COMPLETADO`, la API lanza uno sola (con backtest).

## Pronósticos
Usan el último entrenamiento `COMPLETADO` (o `entrenamiento_id=`). Sin ninguno → `409` (`SIN_ENTRENAMIENTO`).

`GET /api/pronosticos/serie?producto_id=1&tienda_id=2&semanas_historia=52`
- `producto_id` obligatorio; `tienda_id` opcional (sin él = suma de todas las tiendas).
- Producto inexistente → `404` `PRODUCTO_NO_ENCONTRADO`; tienda inexistente → `404` `TIENDA_NO_ENCONTRADA`.
```json
{
  "entrenamiento_id": 3, "producto": {"id": 1, "nombre": "Nimbus 14", "categoria": "Laptops"},
  "tienda": {"id": 2, "nombre": "Miraflores"},
  "historia": [{"semana": "2025-12-22", "unidades": 14, "demanda": 14.0, "dias_sin_stock": 0, "descuento": 0.0}],
  "pronostico": [{"semana": "2026-12-21", "p10": 8.1, "p50": 12.4, "p90": 17.9, "descuento_plan": 0.15}],
  "rango_aproximado": false
}
```
`tienda` es `null` si se sumaron tiendas; entonces `rango_aproximado: true`: p50 se suma y el rango se combina como
`p50 ± sqrt(Σ (p50 - p10)²)` (y lo mismo con p90), suponiendo tiendas independientes. `demanda` puede ser `null`
(semana con 5+ días sin stock). `descuento` y `descuento_plan` van de 0 a 1.

`GET /api/pronosticos/resumen?agrupar=producto&desde=2026-12-21&hasta=2027-01-17&categoria=&tienda_id=&limite=20`
- `agrupar`: `producto` | `categoria` | `tienda` (por defecto `producto`). `desde`/`hasta` por defecto = las 4 primeras
  semanas del pronóstico; deben caer dentro del pronóstico, si no → `422` `FECHAS_FUERA_DEL_PRONOSTICO`.
```json
{
  "entrenamiento_id": 3, "desde": "2026-12-21", "hasta": "2027-01-17", "agrupar": "producto",
  "filas": [{"id": 12, "nombre": "Mouse inalámbrico M2", "categoria": "Accesorios",
             "p50": 812.0, "p10": 700.0, "p90": 930.0, "mismo_periodo_anio_pasado": 640, "variacion": 0.27}]
}
```
`mismo_periodo_anio_pasado` = unidades vendidas en las mismas semanas 52 semanas antes (`null` si no había);
`variacion` = p50 / eso - 1 (`null` si no hay base). Ordenado por `p50` descendente.

## CORS
`CORS_ORIGINS` (por defecto `http://localhost:5170`).
