# 📈 pronostico-ventas

[![CI](https://github.com/Orlando1437/pronostico-ventas/actions/workflows/ci.yml/badge.svg)](https://github.com/Orlando1437/pronostico-ventas/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)
![LightGBM](https://img.shields.io/badge/LightGBM-cuantiles-9ACD32)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-shadcn%2Fui-61DAFB?logo=react&logoColor=black)

**¿Cuánto vamos a vender en las próximas 12 semanas?** Pronóstico semanal por producto y tienda con un rango de
confianza, medido contra el pasado con un backtest honesto: LightGBM se equivoca un **20,4 %** (WAPE) frente al
**34,4 %** de repetir lo del año pasado, y el piso teórico es **19,0 %**.

> *Weekly sales forecasting per product and store: LightGBM global model with quantile intervals (p10/p50/p90),
> stock-out correction, Peruvian commercial calendar and planned promotions. Rolling-origin backtest against three
> baselines, measured against the theoretical error floor. FastAPI + PostgreSQL + React/shadcn.*

Datos 100 % ficticios: una cadena de tecnología inventada (5 tiendas, 50 productos, 3 años de ventas diarias),
generada con `scripts/crear_datos.py`.

---

## ✨ Qué hace

- **Pronóstico con rango**: por producto, tienda y semana da lo más probable (p50) y un rango p10–p90 que, medido,
  contiene la venta real el **80 %** de las veces.
- **No confunde "no había" con "nadie quería"**: corrige la demanda de las semanas con días sin stock. Sin eso el
  modelo pronostica de menos de forma sistemática (sesgo −5,1 % contra −2,9 %).
- **Conoce el calendario de Perú**: feriados, vuelta a clases, Día de la Madre y del Padre, gratificación de julio,
  Cyber, Black Friday y Navidad. Y las **promociones planificadas**: sin ellas el error sube de 20,4 % a 23,1 %.
- **Medido, no supuesto**: backtest de origen móvil (8 orígenes × 12 semanas, 19.512 celdas) contra tres modelos base,
  más una medición aparte de la temporada de fin de año.
- **API + pantalla**: reentrenar con un botón (en segundo plano, ~2 min con la medición incluida), ver la serie con
  su banda de confianza y el resumen de las próximas semanas contra el mismo período del año pasado.

## 📊 Resultados

| Modelo | WAPE | Sesgo | Cobertura 80 |
|---|---|---|---|
| Lo mismo que el año pasado (`naive_estacional`) | 34,4 % | −12,4 % | – |
| Promedio de 8 semanas (`media_movil_8`) | 29,3 % | −2,3 % | – |
| Índice estacional × nivel (`estacional_ajustado`) | 25,4 % | −2,0 % | – |
| **LightGBM global con cuantiles** | **20,4 %** | −2,9 % | **80,1 %** |
| *Piso: conocer la demanda media verdadera* | *19,0 %* | | |

El piso existe porque los datos son simulados: es el error que queda aunque se conozca la demanda exacta (puro
azar). LightGBM recorre el **91 %** del camino entre la base y ese piso. Detalle, decisiones y lo que salió mal en
[COMO-FUNCIONA.md](COMO-FUNCIONA.md).

## 🏗️ Arquitectura

```text
 React + shadcn (:5170) ──HTTP──▶ FastAPI (:8007) ──▶ PostgreSQL (:5436)
                                     │                 ventas, promociones, entrenamientos, pronósticos
                                     └── hilo de entrenamiento: pandas → panel semanal → backtest de 4 modelos
                                                                → LightGBM (p10, p50, p90) → 12 semanas
```

## 🚀 Levantarlo

Requisito: Docker.

```bash
cp .env.example .env              # poner una DB_PASSWORD
docker compose up -d --build
```

Al arrancar, la API crea las tablas, carga `datos/` y, si no hay ningún entrenamiento, lanza el primero (unos 2 min).
La pantalla muestra una espera y se actualiza sola.

| Servicio | URL |
|---|---|
| Pantalla | http://localhost:5170 |
| API (docs) | http://localhost:8007/docs |

Para regenerar los datos: `python scripts/crear_datos.py` (semilla fija, siempre los mismos).

## 📡 Endpoints

| Método | Ruta | Qué hace |
|---|---|---|
| GET | `/health` | Estado |
| GET | `/api/tiendas`, `/api/productos`, `/api/categorias` | Catálogo |
| POST | `/api/entrenamientos` | Entrena en segundo plano (`202`; `409` si ya hay uno en proceso) |
| GET | `/api/entrenamientos`, `/api/entrenamientos/{id}` | Estado, métricas de los 4 modelos e importancia de variables |
| GET | `/api/pronosticos/serie` | Historia + 12 semanas de pronóstico de un producto (una tienda o todas) |
| GET | `/api/pronosticos/resumen` | Unidades esperadas por producto, categoría o tienda vs. el año pasado |

Contrato completo en [docs/contrato-api.md](docs/contrato-api.md). Errores en formato RFC 9457.

## 🧪 Pruebas y medición

```bash
cd service/src
../.venv/Scripts/python -m pytest              # 61 pruebas contra PostgreSQL (base pronostico_test)
cd ../.. && service/.venv/Scripts/python evals/evaluar.py --etiqueta "mi-cambio"
cd front && npm test && npm run lint && npm run build
```

Las pruebas incluyen una de **fuga de datos**: cambiar las ventas posteriores al origen no puede cambiar el
pronóstico. CI en GitHub Actions: pruebas en Python 3.12–3.14, migraciones, front, `pip-audit`, `bandit`,
`npm audit` e imágenes Docker.

## 🔒 Seguridad

- Puertos atados a `127.0.0.1`: la API no tiene autenticación y es para uso local.
- Contenedores sin usuario administrador; la carpeta `datos/` se monta de solo lectura.
- `pip-audit` reporta **CVE-2026-92786** en LightGBM (sin versión corregida todavía): afecta a cargar un archivo de
  modelo manipulado. Esta API entrena en memoria y nunca carga modelos desde archivo; el CI lo ignora con esa nota.

## 🧱 Estructura

```text
scripts/crear_datos.py   Generador de datos ficticios (tendencias, temporadas, promociones, quiebres de stock)
service/src/app/         FastAPI: services (serie_semanal, modelos, evaluacion, entrenamiento, pronostico),
                         routers, models, schemas, exceptions, utils/calendario   + migraciones Alembic
evals/                   Backtest completo con el piso teórico; resultados en evals/resultados/
front/                   React + Vite + TypeScript + Tailwind v4 + shadcn/ui (modo claro/oscuro)
```
