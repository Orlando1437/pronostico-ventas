# Evals: cómo se mide el pronóstico

```bash
service/.venv/Scripts/python evals/evaluar.py --etiqueta "mi-cambio"      # ~85 s; --modelos lightgbm para uno solo
```

Hace un backtest de origen móvil (8 orígenes de marzo a setiembre de 2026, cada 4 semanas, 12 semanas de horizonte),
mide solo en semanas limpias y guarda el resultado en `evals/resultados/<fecha>-<etiqueta>.json`. Además calcula el
**piso**: el WAPE de usar como pronóstico la demanda media verdadera del generador (`datos/demanda_esperada.csv.gz`,
que el modelo nunca ve). Ningún modelo puede bajar de ahí.

## Historial

| Versión | Cambio | WAPE LightGBM | Cobertura 80 |
|---|---|---|---|
| v1 | Primera versión: cuantiles 0,10/0,90 | 20,4 % | 76,3 % |
| v2 | Cuantiles 0,08/0,92 (los árboles dan rangos angostos) | 20,4 % | 80,3 % |
| v3 | La semana ISO 53 cuenta como la 1; `tendencia_anual` sin división por cero | 20,4 % | 80,1 % |

Piso en todas: 19,0 %. Modelos base: `naive_estacional` 34,4 %, `media_movil_8` 29,3 %, `estacional_ajustado` 25,4 %.

## Lo que aprendí

1. **Medir contra un piso dice cuándo parar.** Con 20,4 % contra un piso de 19,0 % ya no tiene sentido seguir
   ajustando el modelo: lo que queda es ruido. Con datos reales no hay piso conocido, pero sí se puede comparar contra
   modelos base simples.
2. **La cobertura del rango también se mide.** Los cuantiles nominales 0,10/0,90 dieron 76 %, no 80 %.
3. **El backtest solo cubre las fechas que cubre.** La semana 53 de 2026 salía al doble y ninguna métrica lo mostró:
   lo encontró la revisión del pronóstico real. La temporada de fin de año se midió aparte (COMO-FUNCIONA §6).
4. **Quitar una cosa a la vez muestra qué sirve**: sin promociones planificadas 23,1 %; sin corregir días sin stock el
   error casi no cambia (21,0 %), pero el sesgo pasa de −2,9 % a −5,1 %.
