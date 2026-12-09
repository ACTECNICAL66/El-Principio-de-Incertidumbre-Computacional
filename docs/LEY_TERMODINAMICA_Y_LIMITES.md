# Qué ley universal sí se puede afirmar (y qué no se sigue para el PIC)

## Resultado general bajo hipótesis explícitas

Hay una identidad universal de termodinámica estocástica para un sistema finito, acoplado a un único baño a temperatura fija, con un Hamiltoniano controlado en el tiempo, distribución inicial canónica y dinámica que satisface balance detallado/local detailed balance. No es una ley nueva del PIC: es la descomposición estándar del trabajo disipado.

Sea `beta = 1/(k_B T)`, `E(x;lambda)` la energía, `p_f` la distribución final y `pi_f(x) = exp(-beta E_f(x))/Z_f` el equilibrio final. Con `S[p] = -sum_x p(x) ln p(x)` (entropía en unidades de `k_B`) y calor `Q_bath` positivo hacia el baño:

\[
\langle\Sigma\rangle = S[p_f]-S[p_i]+\beta\langle Q_{bath}\rangle,
\]

\[
\beta(\langle W\rangle-\Delta F_{eq})
= \langle\Sigma\rangle + D_{KL}(p_f\|\pi_f) \geq 0.
\]

El signo de `Q_bath` es importante: `Q_bath = -Q_sys`, y la primera ley es `Delta U = W + Q_sys`. La desigualdad se sigue de la no negatividad de la producción total de entropía y de la divergencia KL. En el mismo marco, el teorema de Jarzynski da `average(exp(-beta W)) = exp(-beta Delta F_eq)` para el ensamble de protocolos que parte del equilibrio. Estas relaciones limitan trabajo disipado relativo a energía libre; **no dan una cota de tiempo de cómputo ni una disipación exponencial**.

La prueba corta de la identidad: `W = Delta U - Q_sys`; por equilibrio inicial `S[p_i] = beta <E_i> + ln Z_i`; y `D_KL(p_f||pi_f) = -S[p_f] + beta <E_f> + ln Z_f`. Al sumar `Sigma + D_KL`, se obtiene `beta W + ln(Z_f/Z_i) = beta(W-Delta F_eq)`.

## Hipótesis que no se pueden omitir

- Sistema finito y estados/energías definidos.
- Temperatura del baño fija; `beta` no cambia durante el protocolo.
- Estado inicial canónico para el Hamiltoniano inicial.
- Transiciones térmicas compatibles con balance detallado a cada control fijo.
- Trabajo contabilizado en cambios del Hamiltoniano a microestado fijo; calor en transiciones a Hamiltoniano fijo.
- Lectura y preparación no se cuentan automáticamente: deben añadirse al modelo si se afirma que el resultado representa el coste total de un dispositivo.

En protocolos con varios baños, memoria, feedback, conducción no térmica o condiciones iniciales fuera del equilibrio, hay formulaciones relacionadas, pero la fórmula anterior debe modificarse o reinterpretarse; no se debe reutilizar sin comprobar hipótesis.

## Por qué esto no produce la “ley universal PIC” de complejidad

1. La relación de trabajo disipado vale para todo protocolo que satisfaga sus hipótesis, fácil o difícil. No distingue problemas en P de problemas NP-duros.
2. El término `D_KL` mide cuánto se apartó la distribución física final del equilibrio de referencia; no es complejidad algorítmica ni incertidumbre computacional de una solución.
3. Para un mapa de entrada completo y una regla determinista de desempate, la respuesta óptima queda determinada por el mapa: `H(respuesta | mapa)=0`. El tiempo necesario para calcularla no aparece en esa entropía.
4. Computación reversible evita identificar toda operación con borrado irreversible. Landauer acota el borrado lógicamente irreversible bajo condiciones físicas; no demuestra una disipación exponencial universal.
5. La expresión `Delta H_c * f(T) >= Omega(g(n))` sigue sin ser un teorema hasta que se definan formalmente distribución, variable, acceso a la entrada, algoritmo, coste físico, éxito, funciones y cuantificadores. El segundo principio por sí solo no suministra esas definiciones ni tal dependencia en `n`.

Por tanto, **el resultado correcto no es que el PIC haya encontrado una ley física de dureza universal**. El resultado defendible hoy es una identidad termodinámica general ya conocida, junto con un simulador finito que la verifica y permite estudiar instancias concretas. Una nueva ley PIC necesitaría una predicción adicional, no equivalente a la identidad anterior, demostrable bajo un modelo explícito y comprobada experimentalmente.

## Qué comprueba el código

`src/experiments/thermodynamic_annealing.py` enumera estados y propaga exactamente la distribución (sin error Monte Carlo) en una cadena de Ising pequeña. Para Metropolis a beta fija calcula trabajo, calor, entropía, `D_KL`, y el promedio exponencial de trabajo; comprueba numéricamente:

- normalización y balance detallado de la matriz de transición;
- primera ley de la energía;
- no negatividad de `Sigma` y `D_KL` dentro de tolerancia flotante;
- identidad `beta(W-Delta F)=Sigma+D_KL`;
- identidad de Jarzynski.

Las pruebas verifican varios beta, protocolos, una propagación explícita independiente de una etapa, la suma de partición de un cambio de una sola etapa y una familia pequeña de instancias aleatorias con semilla fija. Son pruebas de consistencia del programa y del modelo especificado, no una prueba matemática para todos los sistemas ni evidencia experimental de hardware.

## Siguiente criterio riguroso para avanzar

- La comparación con **igual presupuesto total de actualizaciones** ya está implementada. El siguiente paso es contabilizar el coste/tiempo de las rampas de control: igualar actualizaciones no equivale a igualar tiempo físico.
- Repetir sobre familias de instancias publicadas con semillas y parámetros fijados antes del análisis.
- Separar coste algorítmico, trabajo del Hamiltoniano, calor, preparación, control, lectura y refrigeración.
- Declarar cualquier resultado como válido solo para el modelo/dispositivo y rango medido. Para una afirmación sobre complejidad, derivar por separado un teorema de complejidad y afrontar relativización, pruebas naturales y algebrización.

## Referencias fundacionales

- C. Jarzynski, “Nonequilibrium Equality for Free Energy Differences”, *Physical Review Letters* 78, 2690 (1997).
- G. E. Crooks, “Entropy production fluctuation theorem and the nonequilibrium work relation for free energy differences”, *Physical Review E* 60, 2721 (1999).
- U. Seifert, “Stochastic thermodynamics, fluctuation theorems and molecular machines”, *Reports on Progress in Physics* 75, 126001 (2012).
