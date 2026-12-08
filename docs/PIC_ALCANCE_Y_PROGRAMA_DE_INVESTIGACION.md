# PIC: alcance científico y programa de investigación

## Estado actual y afirmaciones permitidas

El Principio de Incertidumbre Computacional (PIC) es, por ahora, una **propuesta heurística**, no una teoría formal aceptada ni una prueba de una separación de complejidad. Este repositorio contiene ilustraciones de conteo, experimentos algorítmicos y un solucionador TSP; sus salidas no establecen cotas inferiores generales.

Conviene distinguir estas cantidades:

1. **Entropía de Shannon.** Depende de una distribución explícita. Si, dado el mapa completo y una regla fija de desempate, la ruta óptima queda determinada, entonces la entropía condicional clásica de esa ruta dado el mapa es cero. Esto no implica que calcular la ruta sea eficiente. El número de rutas posibles tampoco mide por sí solo la dificultad.
2. **Pseudoentropía / indistinguibilidad computacional.** Es una noción relativa a una distribución, una clase de distinguidoras y un límite de recursos. No es simplemente “la información inaccesible” de cualquier algoritmo, y no debe confundirse con entropía de Shannon.
3. **Complejidad de Kolmogórov acotada en tiempo, `K^t`.** Mide el largo de una descripción que genera una cadena dentro de un límite temporal, relativo a una máquina universal y una convención de codificación. Para usarla hay que especificar la cadena, la función de tiempo y el modelo de máquina. No es un estimador general del coste de encontrar el óptimo. Comprimir JSON con zlib solo mide el tamaño bajo ese compresor y formato particulares.
4. **Consultas.** Una cota de consultas depende del modelo de acceso y no implica automáticamente una cota de tiempo de Turing. Leer una matriz densa explícita tiene un coste de entrada distinto de resolver el problema abstracto.
5. **Energía.** El límite de Landauer fija un mínimo ideal asociado al borrado lógicamente irreversible de bits a cierta temperatura. No establece que toda computación difícil disipe energía exponencial. Para afirmar una cota física se necesita un modelo del dispositivo, sus operaciones, memoria, temperatura, control, errores, medición y lectura de salida.

## Las barreras que cualquier argumento de complejidad debe afrontar

Una aspiración a demostrar cotas inferiores de circuitos debe precisar qué técnica usa y por qué no queda dentro de las barreras conocidas:

- **Relativización:** hay oráculos relativos a los cuales P = NP y otros para los cuales P ≠ NP; por tanto, una prueba que relativiza no puede resolver la pregunta en general.
- **Pruebas naturales:** bajo hipótesis criptográficas estándar, una clase amplia de argumentos “naturales” no puede demostrar ciertas cotas fuertes de circuitos para funciones explícitas. El resultado no descarta toda prueba estadística o todo análisis de circuitos.
- **Algebrización:** extiende la crítica a muchas técnicas que sobreviven a una forma de relativización algebraica. Tampoco es una lista exhaustiva de todas las estrategias posibles.

Decir “el argumento inspecciona estructura interna” no basta para superar estas barreras. Debe presentarse una demostración formal y verificarse, paso por paso, qué propiedades usa y si relativiza, es natural o algebriza.

## Sobre una posible “ecuación de incertidumbre”

Una expresión como `ΔH_c · f(T) ≥ Ω(g(n))` no tiene contenido matemático hasta definir:

- la distribución de instancias o el peor caso;
- la variable aleatoria cuya incertidumbre se mide y la regla para elegir entre varios óptimos;
- el estado de información observado (entrada completa, consultas, transcripción, salida, etc.);
- el modelo de algoritmo, su tiempo, memoria, aleatoriedad y criterio de éxito;
- las funciones `f` y `g`, unidades, constantes y cuantificadores asintóticos.

Hay además una dificultad fundamental: para una función determinista de la entrada, condicionar sobre la entrada completa deja incertidumbre cero aunque calcular esa función pueda ser difícil. Por eso una desigualdad de entropía no puede convertirse en una cota de tiempo sin un teorema adicional que conecte ambas nociones. Este repositorio no afirma tal desigualdad.

## Ruta de trabajo verificable

### A. Teoría de complejidad (pregunta abierta, riesgo muy alto)

1. Formular un enunciado finito y falsable en un modelo preciso (por ejemplo, una cota de circuitos para una familia explícita de funciones).
2. Separar lema, hipótesis y conclusión; evitar inferir dificultad a partir del número de soluciones o de experimentos pequeños.
3. Probar primero resultados modestos conocidos para modelos restringidos y revisar cada argumento frente a relativización, naturalidad y algebrización.
4. Solicitar revisión independiente en complejidad computacional antes de presentarlo como resultado sobre P vs NP.

No hay base para asignar una “probabilidad alta” a que esta línea resuelva P vs NP. Es una pregunta abierta de enorme dificultad.

### B. Física de la computación (programa experimental, no atajo a P vs NP)

1. Elegir un dispositivo concreto (por ejemplo, circuito CMOS, máquina de Ising o sistema de recocido) y especificar Hamiltoniano/dinámica, protocolo y observables.
2. Medir energía, tiempo, tasa de error, probabilidad de éxito, tamaño de instancia y calidad de solución en múltiples semillas e instancias públicas.
3. Comparar baselines y controlar temperatura, escalado, calibración, overhead de lectura y coste de preparación.
4. Formular cotas únicamente para ese modelo físico y declarar el régimen de validez. No extrapolar automáticamente a todas las máquinas ni a clases de complejidad.
5. Tratar el borrado, la computación reversible y la lectura de salida por separado; una cota de Landauer por bit borrado no implica disipación exponencial para resolver TSP.

Esta dirección es empíricamente abordable y puede producir resultados útiles de ingeniería/física si se define y mide con rigor. No se puede garantizar de antemano que se vuelva una referencia estándar.

## Convenciones adoptadas en el código

- `entropy_calculations.py`: cuenta rutas y calcula cantidades de Shannon explícitas; el coste de Landauer se reporta solo para bits borrados irreversiblemente.
- `lower_bounds.py`: ilustra el tamaño de una representación matricial densa; no contiene un teorema de lower bounds para TSP.
- `kolmogorov_complexity.py`: informa bytes comprimidos por zlib; no lo llama `K(x)` ni `K^t(x)`.
- `tsp_solver.py`: sí produce rutas: Held–Karp para óptimos pequeños y una heurística para tamaños mayores, sin garantía de optimalidad para esta última.

## Referencias clásicas para orientar una revisión formal

- Baker, Gill y Solovay (1975), *Relativizations of the P =? NP Question*.
- Razborov y Rudich (1997), *Natural Proofs*.
- Aaronson y Wigderson (2009), *Algebrization: A New Barrier in Complexity Theory*.
- Landauer (1961), *Irreversibility and Heat Generation in the Computing Process*.
- Bennett (1973), *Logical Reversibility of Computation*.
