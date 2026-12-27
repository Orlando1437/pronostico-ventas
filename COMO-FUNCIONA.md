# Cómo funciona `pronostico-ventas`

Guía para entender el proyecto por dentro (y poder explicarlo en una entrevista).

## 1. El problema

Una cadena de tecnología (ficticia) con 5 tiendas y 50 productos quiere saber cuánto venderá de cada producto en
cada tienda en las próximas 12 semanas, para comprar y repartir stock. No basta un número: también importa
**cuánto puede variar**, porque quedarse sin stock en Navidad cuesta más que sobrar unas unidades en febrero.

Por eso el sistema da, por cada producto, tienda y semana, tres cifras: **p50** (lo más probable) y un rango
**p10–p90** donde la venta debería caer 8 de cada 10 veces.

## 2. Los datos (`scripts/crear_datos.py`)

Tres años de ventas diarias inventadas (2024-01-01 a 2026-12-20): unas 250 mil filas, 1 millón de unidades.
Se simulan a propósito las cosas que hacen difícil pronosticar:

| Qué | Cómo se simula |
|---|---|
| Tendencia | Cada producto crece o cae a su ritmo; la tienda online crece 25 % al año |
| Ciclo de vida | Productos lanzados a mitad de período (8 semanas de subida) y productos dados de baja (liquidación el último mes) |
| Semana | Sábado fuerte en tiendas físicas; la online es más pareja |
| Fechas comerciales de Perú | Vuelta a clases, Día de la Madre y del Padre, gratificación de julio, Cyber (solo online), Black Friday, Navidad; feriados |
| Promociones | 10 a 30 % de descuento; la venta sube según una elasticidad de 2,5 y la semana siguiente baja (la gente adelantó la compra) |
| Días sin stock | Unos 3 quiebres al año por producto y tienda, de 2 a 12 días: la venta es 0 aunque haya demanda |
| Ruido | Más variable que una Poisson (binomial negativa) |

Las promociones se guardan hasta marzo de 2027: es el **calendario planificado**, algo que una empresa sí sabe de
antemano y que el modelo puede usar para el futuro.

El generador también guarda la demanda media verdadera antes del ruido (`demanda_esperada.csv.gz`). El modelo
**nunca** la ve: solo sirve en las evals para calcular el error mínimo posible (sección 6).

## 3. De ventas diarias a demanda semanal (`services/serie_semanal.py`)

Se pronostica por semana (lunes a domingo), que es como se compra y se repone.

**Un día sin stock no es un día sin demanda.** Si un producto vendió 10 unidades en una semana con 2 días sin
stock, la demanda estimada es 10 × 7/5 = 14. Si tuvo 5 o más días sin stock, la semana no se puede estimar y queda
vacía (el modelo la ignora). Sin esta corrección el modelo aprende que "no había" significa "nadie quería" y
pronostica de menos justo los productos que más se agotan.

## 4. Los modelos (`services/modelos.py`)

De menor a mayor complejidad. Un modelo nuevo solo vale si le gana al más simple:

1. **`naive_estacional`**: lo mismo que la misma semana del año pasado. Es la base que hay que superar.
2. **`media_movil_8`**: el promedio de las últimas 8 semanas.
3. **`estacional_ajustado`**: el modelo clásico. Calcula cuánto pesa cada semana del año en cada categoría (índice
   estacional con dos años de historia) y lo multiplica por el nivel actual de la serie.
4. **`lightgbm`**: *gradient boosting* con un solo modelo para las 250 series.

### LightGBM por dentro
- **Estrategia directa**: el horizonte `h` (1 a 12 semanas) es una variable más. Un solo modelo aprende a
  pronosticar a 1 semana y a 12.
- **Escala**: todas las cantidades se dividen por la media de 13 semanas de la serie. Así el mismo modelo sirve
  para un mouse que vende 50 por semana y una laptop que vende 2; al final se multiplica de vuelta.
- **Variables**, solo con lo que se sabe en la semana de origen:
  historia reciente (últimas 4 semanas, medias de 4, 8 y 26), la misma semana del año pasado y de hace dos años,
  la tendencia contra el año anterior, el calendario de la semana a pronosticar (feriados, qué parte cae en cada
  fecha comercial) y el de hace 52 semanas (Black Friday y Semana Santa cambian de semana cada año), y el descuento
  planificado de esa semana y de la anterior.
- **Cuantiles**: se entrenan tres modelos (mediana y dos extremos) con pérdida cuantílica. Con los cuantiles
  nominales 0,10/0,90 el rango acertó solo el 76 % de las veces (los árboles tienden a dar rangos angostos); con
  0,08/0,92 acierta el 80 %. Si se cruzan, se ordenan.

## 5. Cómo se mide (`services/evaluacion.py`)

**Backtest de origen móvil**: se "vuelve al pasado". Se elige una semana de origen, se entrena solo con lo anterior,
se pronostican 12 semanas y se compara con lo que de verdad pasó. Se repite con 8 orígenes (de marzo a setiembre de
2026, cada 4 semanas); el último cubre Black Friday y diciembre.

Solo se mide en **semanas limpias** (completas y sin días sin stock): ahí la venta real sí es la demanda.

Métricas:
- **WAPE** (*weighted absolute percentage error*): suma de los errores absolutos / suma de lo vendido. Un WAPE de
  20 % significa que, en total, el pronóstico se equivoca en 20 unidades por cada 100 vendidas. No explota con
  productos que venden 0 o 1, como el MAPE.
- **Sesgo**: si pronostica de más (positivo) o de menos (negativo) en total.
- **Cobertura 80**: qué parte de las veces la venta real cayó dentro del rango p10–p90. Debería ser 80 %.

## 6. Resultados (`evals/`)

| Modelo | WAPE | Sesgo | Cobertura 80 |
|---|---|---|---|
| `naive_estacional` | 34,4 % | −12,4 % | – |
| `media_movil_8` | 29,3 % | −2,3 % | – |
| `estacional_ajustado` | 25,4 % | −2,0 % | – |
| **`lightgbm`** | **20,4 %** | −2,9 % | **80,1 %** |
| *Piso: la demanda media verdadera* | *19,0 %* | | |

El **piso** es el error que tendría alguien que conociera la demanda media exacta: lo que queda es puro azar y
ningún modelo puede bajar de ahí. Entre la base (34,4 %) y el piso (19,0 %), LightGBM recorre el **91 %** del camino.
Con datos reales no se conoce el piso; aquí sí, porque los datos son simulados, y sirve para saber cuándo dejar de
ajustar.

19.512 celdas medidas (serie × semana × origen). El error casi no crece con el horizonte (19,5 % a 1 semana,
20,5 % a 12), porque la parte difícil es el ruido semanal y no lo lejano del futuro.

### La temporada de fin de año
Los 8 orígenes de arriba no llegan a diciembre de 2026 (el último cubre hasta mediados de diciembre). Se midió
aparte con 3 orígenes antes de la Navidad de 2025 (10 nov, 24 nov y 8 dic):

| Modelo | WAPE | Sesgo | Cobertura 80 |
|---|---|---|---|
| `naive_estacional` | 36,8 % | −13,6 % | – |
| `estacional_ajustado` | 31,6 % | −14,9 % | – |
| **`lightgbm`** | **20,4 %** | −0,3 % | 79,5 % |

Los modelos simples se quedan cortos en la temporada alta; LightGBM no. Sumando todas las series, el pronóstico de
cada semana quedó a ±10 % de lo vendido, también en la semana pico antes de Navidad (+2 %).

**Un error que encontró la revisión, no el backtest:** 2026 tiene una semana ISO 53 (28 dic a 3 ene) que no existe
en los años anteriores. El modelo la trataba como la semana de Navidad y pronosticaba 9.240 unidades, contra 4.726
del año pasado. Ahora la semana 53 cuenta como la 1 (`serie_semanal.semana_del_anio`): pronostica 5.710 (+21 %, en
línea con las semanas vecinas). Lección: el backtest solo mide las fechas que cubre; hay que mirar también el
pronóstico real.

## 7. ¿Cuánto aporta cada decisión?

Se repitió la medición de LightGBM quitando una cosa a la vez:

| Variante | WAPE | Sesgo |
|---|---|---|
| Completo | **20,4 %** | −2,9 % |
| Sin el calendario de promociones | 23,1 % | −4,3 % |
| Sin corregir los días sin stock | 21,0 % | −5,1 % |

- **Las promociones planificadas** son la segunda variable más importante del modelo (17 % de la ganancia, solo
  detrás de la semana del año). Sin ellas el error sube casi 3 puntos: el modelo no puede adivinar una promoción
  que no conoce.
- **La corrección por días sin stock** mejora poco el error, pero casi **reduce a la mitad el sesgo**: sin ella el
  modelo pronostica de menos de forma sistemática (aprende los ceros de los quiebres como si fueran falta de
  demanda). Ese sesgo es justamente lo que causa más quiebres: se compra menos de lo que se vendería.

Variables con más peso en el modelo final: semana del año (23 %), descuento planificado (17 %), media de 26
semanas (8 %), producto (6 %) y la venta de la misma semana del año pasado (5 %).
