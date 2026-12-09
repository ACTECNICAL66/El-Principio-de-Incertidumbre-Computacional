# Barrido reproducible de paisajes aleatorios k-SAT con Glauber

## Objetivo y alcance

`src/experiments/compare_random_sat.py` compara instancias aleatorias 2-SAT y 3-SAT con idéntica dinámica matemática y presupuesto: misma rampa escalonada de penalización, `beta`, tasa de intento por variable y tiempo total. No es una comparación de solvers competitivos ni una medición de complejidad asintótica.

El valor solicitado `alpha_3sat=4.26` remite al régimen cercano al umbral asintótico de satisfacibilidad de 3-SAT aleatorio. No predice una transición visible para tamaños pequeños ni la dureza de una fórmula concreta. En tamaño finito, el número de cláusulas es `round(alpha*n)`, por lo que la densidad realizada difiere de la solicitada. Para `n=4,6,8` y `alpha=4.26`, las densidades realizadas son `4.25`, `4.333` y `4.25`, respectivamente. Las referencias 2-SAT a `alpha=0.5` y `0.9` son controles de baja densidad, no una afirmación universal de facilidad.

## Modelo, generación y protocolo

La energía de una asignación `x` es `E_lambda(x) = lambda * U(x)`, donde `U` cuenta cláusulas insatisfechas y cada cláusula tiene peso uno. Las cláusulas tienen variables distintas; los signos son independientes y justos; las variables se eligen sin reemplazo dentro de cada cláusula y las cláusulas, con reemplazo. La generación es determinista y se almacena tanto semilla de condición como semilla efectiva por instancia.

Para cada variable se permiten volteos de un bit con tasa

`w(x -> x') = nu / (1 + exp(beta * (E_lambda(x') - E_lambda(x))))`.

El barrido predeterminado usa `n=4,6,8`, 30 semillas por condición, `alpha_2sat=0.5,0.9`, `alpha_3sat=3.8,4.26,4.7`, `beta=2`, `nu=1`, tiempo total `1` y 16 etapas. Las semillas efectivas se derivan con SHA-256 del conjunto `(semilla base, n, k, alpha solicitada)`, de modo que cada condición usa un flujo independiente, determinista y registrado. Se enumeran exactamente `2**n` estados y se propagan las distribuciones por uniformización; no hay muestreo de la dinámica.

Se reporta fracción de fórmulas SAT con intervalo Wilson al 95%, y media de probabilidad de solución entre instancias con intervalo t bilateral al 95%. Esta media incondicional da probabilidad cero a fórmulas UNSAT; el resumen también conserva probabilidad media condicionada a que la instancia sea SAT. Los intervalos describen la variación bajo el generador usado, no prueban escalado ni corrigen comparaciones múltiples.

Se incluye un DPLL pequeño con propagación unitaria y orden fijo de ramificación como comprobación algorítmica. Sus decisiones, propagaciones y conflictos son contadores del solver específico; el tiempo de una sola corrida es solo un diagnóstico local y no se debe interpretar como benchmark de dureza. La satisfacibilidad que reporta se coteja con enumeración exhaustiva.

Las magnitudes termodinámicas brutas se acompañan de valores por cláusula (energía objetiva, trabajo, calor al baño, disipación y producción de entropía). Normalizar permite observar el efecto del denominador distinto, pero no convierte esos cocientes en medidas de eficiencia ni elimina otros efectos de `k`, densidad y estructura.

## Reproducción

```bash
python -m src.experiments.compare_random_sat \
  --sizes 4 6 8 --seeds 0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 \
  --alpha-2sat 0.5 0.9 --alpha-3sat 3.8 4.26 4.7 \
  --beta 2 --time 1 --rate 1 --stages 16 \
  --output results/random_sat_comparison_sweep.csv \
  --summary-output results/random_sat_comparison_summary.csv
python -m unittest discover -s tests -v
```

`results/random_sat_comparison_sweep.csv` guarda las 450 fórmulas, sus cláusulas y resultados por instancia. `results/random_sat_comparison_summary.csv` contiene las 15 condiciones, intervalos, medias y desviaciones estándar. El tiempo DPLL depende del entorno y puede variar entre ejecuciones. También se conserva el piloto previo de cinco semillas en `results/random_sat_comparison_pilot.csv`; el artículo técnico usa el barrido de 30 semillas.

## Sensibilidad a beta y duración

Para probar cuánto dependen las salidas de los controles, el siguiente comando ejecuta `beta=1,2,4` y `tau=0.25,1,4` sobre las mismas fórmulas de `n=6` en cada clase. Para comparar protocolos pareadamente se usa como referencia `(beta,tau)=(2,1)` y se calculan diferencias por fórmula `delta_i = P_i(beta,tau) - P_i(2,1)`, con intervalo t del 95% sobre las 30 diferencias.

```bash
python -m src.experiments.random_sat_sensitivity \
  --n 6 --seeds $(seq 0 29) --alpha-2sat 0.5 --alpha-3sat 4.26 \
  --betas 1 2 4 --times 0.25 1 4 --rate 1 --stages 16 \
  --output results/random_sat_sensitivity.csv \
  --summary-output results/random_sat_sensitivity_summary.csv
```

Se obtienen 540 combinaciones instancia-protocolo y 18 condiciones agregadas. `random_sat_sensitivity.csv` registra los resultados por instancia y protocolo; el resumen registra fracción SAT, IC de probabilidad y diferencias pareadas frente a la referencia. Las fórmulas —y por tanto su etiqueta SAT/UNSAT— no cambian entre protocolos; cambian solo sus dinámicas.

En estas fórmulas, las medias puntuales de probabilidad de solución aumentan con cada incremento de `beta` y `tau` dentro de la cuadrícula probada. Por ejemplo, a `beta=2`, aumentar `tau` de `0.25` a `4` elevó la media de `0.508` a `0.828` en 2-SAT y de `0.073` a `0.359` en 3-SAT. No todos los contrastes pareados son concluyentes: para 2-SAT, la diferencia entre `(beta,tau)=(1,4)` y `(2,1)` es solo `+0.0025`, con IC pareado `[-0.0018,0.0068]`. La disipación por cláusula varió de forma diferente con ambos controles, así que este patrón no establece una relación universal entre disipación y éxito.

## Lectura del barrido

En `n=8`, la fracción SAT fue `30/30` para los dos controles 2-SAT y `26/30`, `24/30`, `23/30` para 3-SAT en las densidades solicitadas `3.8`, `4.26`, `4.7`. La probabilidad dinámica final media fue respectivamente `0.575`, `0.350`, `0.101`, `0.075`, `0.051`. Son resultados de estas 450 instancias, del Hamiltoniano y del protocolo indicados; no son estimaciones del límite asintótico.

Los valores normalizados por cláusula y los contadores DPLL se deben leer descriptivamente. Diferencias en probabilidad de solución no equivalen a diferencias en tiempo de solver; ni trabajo, disipación o entropía demuestran dureza computacional o una ley universal del PIC. Para hablar de escalado se requerirían tamaños mayores, muchos más ensayos donde sean factibles, baselines algorítmicos competitivos y análisis preespecificado. El propagador exacto actual está limitado a 10 variables.

Los cambios del control son instantáneos: se contabiliza su trabajo termodinámico idealizado, pero se excluye el costo/tiempo del actuador, además de preparación, lectura y refrigeración. Ninguna magnitud reportada es consumo de hardware.
