# El Principio de Incertidumbre Computacional (PIC)

**Hacia una Teoría de la Dificultad Computacional**

Autor: **Alejandro Cantón**

---

## Resumen

El **Principio de Incertidumbre Computacional (PIC)** se presenta aquí como un marco exploratorio para pensar sobre información, búsqueda y optimización. Sus analogías con entropía y termodinámica pueden motivar hipótesis y experimentos, pero **no constituyen una demostración de P ≠ NP ni de una barrera universal de información**. El tamaño del espacio de soluciones, por sí solo, no determina el tiempo que necesita un algoritmo: la estructura del problema puede permitir descartar muchas soluciones de una vez.

El repositorio combina cálculos ilustrativos, ejemplos de algoritmos y experimentos de optimización. Los resultados empíricos muestran el comportamiento de esos métodos en instancias concretas; no prueban límites asintóticos generales.

### Conceptos explorados

- **Verificación y búsqueda**: comprobar una ruta propuesta es sencillo; hallar y certificar el óptimo son tareas distintas.
- **Entropía**: una medida de incertidumbre bajo una distribución especificada, no una medida universal de dificultad computacional.
- **Consultas y tiempo de cómputo**: una cota de consultas en un modelo de oráculo no implica por sí sola una cota de tiempo de Turing ni dureza NP.
- **Termodinámica**: el límite de Landauer se refiere al borrado irreversible de información en un dispositivo físico; no es una cota directa del tiempo de ejecución abstracto.

---

Para el alcance y programa de investigación, consulta [docs/PIC_ALCANCE_Y_PROGRAMA_DE_INVESTIGACION.md](docs/PIC_ALCANCE_Y_PROGRAMA_DE_INVESTIGACION.md). El resultado termodinámico general y sus límites respecto al PIC están en [docs/LEY_TERMODINAMICA_Y_LIMITES.md](docs/LEY_TERMODINAMICA_Y_LIMITES.md). El estado del PDF original y sus erratas están en [docs/ERRATA_PDF_Y_ESTADO_DEL_MANUSCRITO.md](docs/ERRATA_PDF_Y_ESTADO_DEL_MANUSCRITO.md); la reducción SAT–Ising está descrita en [docs/REDUCCION_MAX2SAT_QUBO_ISING.md](docs/REDUCCION_MAX2SAT_QUBO_ISING.md). La comparación aleatoria 2-SAT/3-SAT y su CSV piloto están documentados en [docs/COMPARACION_RANDOM_KSAT.md](docs/COMPARACION_RANDOM_KSAT.md) y el borrador técnico limpio está en [paper_v2.tex](paper_v2.tex).

## Estructura del repositorio

```
├── README.md                              # Este archivo
├── requirements.txt                       # Dependencias de Python
├── "Principio de Incertidumbre Computacional por Alejandro Cantón .pdf"  # Manuscrito original; ver errata
├── docs/
│   ├── PIC_ALCANCE_Y_PROGRAMA_DE_INVESTIGACION.md
│   ├── LEY_TERMODINAMICA_Y_LIMITES.md
│   ├── ERRATA_PDF_Y_ESTADO_DEL_MANUSCRITO.md
│   ├── REDUCCION_MAX2SAT_QUBO_ISING.md
│   ├── THERMODYNAMIC_ISING_MODEL.md
│   ├── PROTOCOLO_GLAUBER_TIEMPO_FINITO.md
│   └── COMPARACION_RANDOM_KSAT.md
├── paper_v2.tex                            # Barrido SAT termodinámico, alcance limitado
├── src/
│   ├── theory/
│   │   ├── entropy_calculations.py        # Cálculos de entropía y brecha informacional
│   │   ├── lower_bounds.py                # Ilustración de acceso a matriz explícita
│   │   └── complexity_classes.py          # Clases de complejidad desde la óptica del PIC
│   ├── experiments/
│   │   ├── sat_solver_baseline.py          # Baseline DPLL pequeño y auditable
│   │   ├── trap_v2.py                     # Experimento: La Trampa V2.0
│   │   ├── algorithm_comparison.py        # Comparativa de algoritmos de optimización
│   │   ├── tsp_solver.py                  # Solucionador exacto/heurístico para TSP
│   │   ├── thermodynamic_annealing.py     # Modelo Ising discreto exacto, pequeño
│   │   ├── finite_time_annealing.py       # Dinámica Glauber en tiempo finito
│   │   ├── cnf_landscape.py               # Paisajes de energía CNF 2-SAT y 3-SAT
│   │   ├── compare_random_sat.py          # Barrido reproducible aleatorio k-SAT
│   │   ├── random_sat_sensitivity.py      # Sensibilidad a beta y duración temporal
│   │   ├── qubo_ising.py                  # Conversión Max-2-SAT → QUBO → Ising
│   │   ├── sat_ising_experiment.py        # Experimento SAT-Ising y exportación CSV
│   │   ├── kolmogorov_complexity.py       # Estimación de compresibilidad de rutas TSP
│   │   └── quantum_simulation.py          # Ilustración de consultas de Grover
│   └── visualizations/
│       ├── entropy_plots.py               # Gráficos de entropía vs. n
│       ├── algorithm_performance.py       # Rendimiento comparativo de algoritmos
│       └── complexity_landscape.py        # Panorama de clases de complejidad
├── notebooks/
│   ├── Chapter_10_Trap_Experiment.ipynb   # Notebook: Experimento Trampa V2.0
│   ├── Chapter_11_Algorithm_Spectrum.ipynb# Notebook: Espectro de algoritmos
│   ├── Chapter_12_Kolmogorov_Complexity.ipynb  # Notebook: Complejidad Kolmogórov
│   └── Chapter_17_Physics_Connections.ipynb    # Notebook: Conexiones físicas
├── results/
│   ├── finite_time_2sat_demo.csv             # Corrida de demostración, no benchmark
│   ├── random_sat_comparison_pilot.csv       # Piloto inicial de 10 fórmulas
│   ├── random_sat_comparison_sweep.csv       # 450 fórmulas con cláusulas y resultados
│   ├── random_sat_comparison_summary.csv     # IC, medias y desvíos por condición
│   ├── random_sat_sensitivity.csv           # 540 protocolos en fórmulas fijas
│   └── random_sat_sensitivity_summary.csv   # IC y diferencias pareadas beta/tiempo
└── tests/                                # Pruebas unitarias y propiedades exactas
```

---

## Explicación de cada archivo

### 📄 Manuscrito PDF original
- **`Principio de Incertidumbre Computacional por Alejandro Cantón .pdf`**: Manuscrito original de 54 páginas (6 partes y 25 capítulos según el propio índice). No es una edición revisada y contiene afirmaciones de entropía, lower bounds, Landauer y complejidad que no están demostradas. No se encontró `main_paper.tex` ni la fuente LaTeX en este checkout. Consultar [docs/ERRATA_PDF_Y_ESTADO_DEL_MANUSCRITO.md](docs/ERRATA_PDF_Y_ESTADO_DEL_MANUSCRITO.md) antes de tratar sus teoremas o conclusiones como válidos.

### 📁 `src/theory/` — Fundamentos teóricos
1. **`entropy_calculations.py`**: Calcula el número de ciclos TSP, la entropía de una distribución explícita y el coste ideal de Landauer para un número especificado de bits borrados irreversiblemente. No deduce tiempo de ejecución ni una brecha de certificación.

2. **`lower_bounds.py`**: Cuenta las aristas que aparecen en una matriz simétrica densa y da un ejemplo de conteo de etiquetas. No presenta un lower bound para TSP.

3. **`complexity_classes.py`**: Contiene descripciones didácticas de clases de complejidad. Sus valores informacionales ilustrativos no son invariantes formales de esas clases ni resultados de lower bounds.

### 📁 `src/experiments/` — Experimentos del libro
4. **`trap_v2.py`**: Implementa una instancia pequeña de TSP que ilustra cómo una elección voraz puede ser peor que el óptimo en ese ejemplo. No establece una cota general.

5. **`algorithm_comparison.py`**: Compara Fuerza Bruta, Vecino Más Cercano, 2-opt y Recocido Simulado en ejemplos concretos; los resultados dependen de las instancias y parámetros. Mide tiempos de ejecución y calidad de solución.

6. **`tsp_solver.py`**: Encuentra rutas TSP exactas con programación dinámica Held–Karp en instancias pequeñas y usa multi-start nearest neighbour + 2-opt para instancias mayores. El modo heurístico devuelve una ruta válida, pero no certifica que sea óptima.

7. **`thermodynamic_annealing.py`**: Propaga exactamente una cadena de Markov de Ising pequeña y calcula trabajo, calor, entropía y probabilidad de estado fundamental. Es un modelo teórico finito, no una simulación de hardware.

8. **`finite_time_annealing.py`**: Modela una dinámica Glauber en tiempo finito mediante uniformización; los saltos de control incluyen su trabajo, pero no el overhead del actuador.

9. **`qubo_ising.py`**: Construye penalizaciones QUBO para Max-2-SAT y las convierte exactamente a campos/acoplamientos de Ising conservando el offset.

10. **`sat_ising_experiment.py`**: Ejecuta una instancia pequeña SAT→QUBO→Ising, mide métricas de la dinámica y guarda una tabla CSV reproducible; no es un benchmark de escalado.

11. **`kolmogorov_complexity.py`**: Mide compresibilidad práctica con zlib como aproximación limitada; no calcula la complejidad de Kolmogórov, que es incomputable.

12. **`quantum_simulation.py`**: Calcula la estimación ideal de consultas de Grover para búsqueda no estructurada; no simula hardware ni implica una barrera para TSP/NP-duros.

### 📁 `src/visualizations/` — Visualizaciones
13. **`entropy_plots.py`**: Grafica conteos descriptivos y proxies operacionales en unidades distintas; no demuestra una brecha informacional.

14. **`algorithm_performance.py`**: Script ilustrativo de escalas asintóticas; las estimaciones y ratios incluidos son supuestos didácticos, no benchmarks ni garantías empíricas.

15. **`complexity_landscape.py`**: Visualización conceptual; no asigna una entropía canónica a las clases de complejidad ni establece cotas.

### 📁 `notebooks/` — Jupyter Notebooks
- **Chapter_10**: Notebook interactivo del experimento Trampa V2.0
- **Chapter_11**: Notebook del espectro de algoritmos
- **Chapter_12**: Notebook de complejidad de Kolmogórov
- **Chapter_17**: Notebook de conexiones físicas (Landauer, límites energéticos)

---

## Encontrar una solución al TSP

El PIC no genera una solución por sí solo. Para resolver instancias prácticas, el repositorio incluye `tsp_solver.py`:

```bash
python src/experiments/tsp_solver.py --n 12 --seed 42
python src/experiments/tsp_solver.py --n 80 --seed 42
```

Hasta `--exact-limit` ciudades (por defecto 16), usa Held–Karp y devuelve un óptimo global para la matriz de entrada. El coste es exponencial, así que el límite es configurable y la memoria puede ser considerable cerca de ese máximo. Para instancias mayores, usa multi-start nearest neighbour + 2-opt (si la matriz es simétrica): suele mejorar la ruta, pero **no garantiza optimalidad**. El ejemplo de línea de comandos genera puntos euclidianos reproducibles; la función `solve(matrix)` permite pasar una matriz propia desde Python.

Para resolver tus propias coordenadas desde Python:

```python
import math
from src.experiments.tsp_solver import solve

ciudades = [(0, 0), (2, 0), (2, 1), (0, 1)]
matriz = [
    [math.dist(a, b) for b in ciudades]
    for a in ciudades
]
ruta, distancia, metodo = solve(matriz)
print(metodo, ruta, distancia)
```

Pruebas:

```bash
python -m unittest discover -s tests
```

## Modelo termodinámico Ising (experimento exacto pequeño)

```bash
python src/experiments/thermodynamic_annealing.py --beta 2 --total-updates 128 --stages 2 8 32
```

Propaga exactamente la distribución de una instancia frustrada de 3 spins bajo actualizaciones Metropolis a temperatura fija y un Hamiltoniano escalado por `lambda`. El ejemplo compara discretizaciones con el mismo presupuesto de actualizaciones y reporta el reparto por intervalo, éxito, trabajo, calor, producción de entropía, divergencia KL y residuos de identidades termodinámicas. Son magnitudes del modelo con unidades arbitrarias: **no** representan joules, tiempo de hardware ni una cota universal. El protocolo y las convenciones están definidos en [docs/THERMODYNAMIC_ISING_MODEL.md](docs/THERMODYNAMIC_ISING_MODEL.md).

## Dinámica Ising de tiempo finito

```bash
python -m src.experiments.finite_time_annealing --beta 1.2 --time 0.7 --rate 1.4 --stages 2 4 8 16 64
```

Propaga una cadena Glauber continua por segmentos de duración positiva, con el mismo tiempo total al refinar la rampa escalonada. La propagación usa uniformización y no muestreo Monte Carlo. El trabajo de los cambios de `lambda` sí se cuenta; el tiempo/energía del actuador y la lectura no. Las energías y tasas de ejemplo no están calibradas a hardware. Detalles, ecuaciones y limitaciones: [docs/PROTOCOLO_GLAUBER_TIEMPO_FINITO.md](docs/PROTOCOLO_GLAUBER_TIEMPO_FINITO.md).

## Barrido aleatorio 2-SAT / 3-SAT

```bash
python -m src.experiments.compare_random_sat --sizes 4 6 8 --seeds $(seq 0 29) --alpha-2sat 0.5 0.9 --alpha-3sat 3.8 4.26 4.7 --beta 2 --time 1 --rate 1 --stages 16 --output results/random_sat_comparison_sweep.csv --summary-output results/random_sat_comparison_summary.csv
```

El barrido incluye 450 fórmulas en `n=4,6,8`; el propagador Glauber exacto usa igual protocolo y tiempo total. Incluye fracción SAT con IC Wilson, probabilidad de satisfacción con IC t, magnitudes por cláusula y un DPLL elemental con contadores de decisión. Sus tiempos de una sola corrida son solo diagnósticos locales, no evidencia de dureza. `alpha≈4.26` es una referencia asintótica, no garantía de transición visible a tamaño pequeño. Datos, método y limitaciones: [docs/COMPARACION_RANDOM_KSAT.md](docs/COMPARACION_RANDOM_KSAT.md), [CSV detallado](results/random_sat_comparison_sweep.csv), [resumen](results/random_sat_comparison_summary.csv) y [borrador técnico](paper_v2.tex). El CSV piloto anterior permanece como demostración inicial.

### Sensibilidad a temperatura inversa y duración

```bash
python -m src.experiments.random_sat_sensitivity --n 6 --seeds $(seq 0 29) --alpha-2sat 0.5 --alpha-3sat 4.26 --betas 1 2 4 --times 0.25 1 4 --rate 1 --stages 16 --output results/random_sat_sensitivity.csv --summary-output results/random_sat_sensitivity_summary.csv
```

Cruza nueve protocolos sobre las mismas fórmulas por clase, con IC y diferencias pareadas frente a `beta=2, time=1`. La sensibilidad observada es específica del modelo; no representa dureza computacional.

## Conectar SAT con la dinámica de Ising

```bash
python -m src.experiments.sat_ising_experiment \
  --beta 2.5 --time 2 --rate 2 --stages 2 4 8 16 64 \
  --output results/finite_time_2sat_demo.csv
```

La instancia 2-SAT de tres variables se convierte en una penalización QUBO y luego en Ising; se conserva el offset para contabilizar correctamente trabajo y energía libre. La conversión se verifica exhaustivamente en sus 8 estados. El CSV incluye probabilidad de solución, energía QUBO media y brecha al óptimo, trabajo disipado, producción de entropía y residuos de las identidades termodinámicas. `results/finite_time_2sat_demo.csv` es una corrida reproducible de demostración, **no evidencia de escalado ni una prueba del PIC**. La reducción y limitaciones están en [docs/REDUCCION_MAX2SAT_QUBO_ISING.md](docs/REDUCCION_MAX2SAT_QUBO_ISING.md).

## Experimentos principales

### 1. La Trampa V2.0
```bash
python src/experiments/trap_v2.py
```
Ejemplo pequeño en el que el vecino más cercano produce un tour de coste aproximadamente 7.9 veces el óptimo para esa matriz. Es una demostración del comportamiento de una instancia, no del PIC ni de una cota general.

### 2. Comparativa de algoritmos
```bash
python src/experiments/algorithm_comparison.py
```
Evalúa Fuerza Bruta, Vecino Más Cercano, 2-opt y Recocido Simulado en instancias aleatorias y adversariales.

### 3. Complejidad de Kolmogórov
```bash
python src/experiments/kolmogorov_complexity.py
```
Compara bytes comprimidos por zlib en rutas generadas; es una demostración de compresibilidad bajo una codificación concreta, no una estimación general de Kolmogórov ni una prueba sobre rutas óptimas.

### 4. Cálculos de entropía
```bash
python src/theory/entropy_calculations.py
```
Muestra el conteo de ciclos y una cota ideal de Landauer para borrar explícitamente un número dado de bits; estas magnitudes no acotan el tiempo de solución.

### 5. Cotas inferiores
```bash
python src/theory/lower_bounds.py
```
Ilustra el conteo de entradas en una representación de matriz densa; no demuestra una cota de consultas de TSP ni de tiempo de cómputo.

---

## Instalación

```bash
git clone https://github.com/ACTECNICAL66/El-Principio-de-Incertidumbre-Computacional.git
cd El-Principio-de-Incertidumbre-Computacional
pip install -r requirements.txt
python src/experiments/trap_v2.py
jupyter notebook notebooks/
```

## Dependencias

- Python ≥ 3.8
- numpy, scipy, matplotlib, jupyter

---

## Posibles conexiones (no resultados establecidos)

El PIC puede motivar preguntas sobre complejidad, criptografía, aprendizaje y física de la computación. Este repositorio no demuestra implicaciones nuevas para P vs NP, la seguridad de RSA/LWE, el sobreajuste o límites físicos universales. Cualquier afirmación en esos ámbitos requiere un modelo preciso y una prueba o experimento específico.

---

## Licencia

MIT
