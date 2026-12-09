# De una instancia Max-2-SAT a Ising y dinámica de tiempo finito

## Instancia y reducción exacta

El ejemplo tiene las cláusulas

\[
(x_1\lor x_1)\land(\neg x_2\lor\neg x_2)\land(x_3\lor x_3)
\land(x_1\lor x_2)\land(\neg x_2\lor x_3),
\]

con solución única `(x1,x2,x3)=(1,0,1)`. Las cláusulas unitarias se escriben como cláusulas 2-SAT con literal repetido. Para cada cláusula, el QUBO suma peso 1 si y solo si ambos literales son falsos; por ello su energía es exactamente el número ponderado de cláusulas insatisfechas y el mínimo es 0.

La conversión binaria a Ising usa `x_i=(1+s_i)/2`. El código conserva el término constante `C` de la conversión y pasa `lambda*C` al Hamiltoniano del protocolo. Esto es necesario para que trabajo, energía libre y la relación de Jarzynski se refieran al objetivo QUBO completo. El offset no afecta las tasas de flip, pero sí desplaza trabajo y energía libre por igual; el trabajo disipado permanece invariante.

La reducción se verifica exhaustivamente para todas las asignaciones de la instancia (8 estados), comparando penalización directa de cláusulas, QUBO e Ising más offset.

## Experimento reproducible

```bash
python -m src.experiments.sat_ising_experiment \
  --beta 2.5 --time 2 --rate 2 --stages 2 4 8 16 64 \
  --output results/finite_time_2sat_demo.csv
python -m unittest discover -s tests -v
```

El script:

1. genera el QUBO de Max-2-SAT;
2. lo convierte a campos y acoplamientos de Ising, conservando el offset;
3. propaga la dinámica Glauber finita exactamente para cada rampa escalonada;
4. guarda parámetros, fórmula, coeficientes, probabilidad de solución, energía QUBO media y brecha media al óptimo, trabajo disipado, calor, producción de entropía y residuos termodinámicos en CSV.

`results/finite_time_2sat_demo.csv` contiene una corrida de referencia generada por el comando anterior. Es determinista para la misma versión de código y plataforma numérica; se deben comparar los residuos de la primera ley/Jarzynski (consistencia numérica) por separado de la brecha media al óptimo (calidad de solución). Ningún residuo de identidad es una medida del error de optimización.

## Interpretación limitada

Es una instancia de **tres variables** escogida para probar la conexión de extremo a extremo. Demuestra que la codificación y la instrumentación pueden conectarse en un caso exhaustivo pequeño; no muestra escalado, ventaja frente a algoritmos clásicos, límites de energía ni una ley universal. Las energías y tasas del CSV son parámetros ilustrativos, no calibraciones de hardware. La rampa cambia `lambda` en saltos instantáneos; el coste del actuador, la preparación, la lectura y la refrigeración siguen excluidos.

Una evaluación investigativa posterior debe usar familias de fórmulas predefinidas, distintos tamaños (dentro del límite exacto), instancias satisfechas e insatisfechas y baselines bajo el mismo presupuesto físico; luego mapear los parámetros a un dispositivo real.
