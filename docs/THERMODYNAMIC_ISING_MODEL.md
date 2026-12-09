# PIC físico: modelo Ising estocástico mínimo y protocolo reproducible

## Propósito y alcance

Este módulo implementa una primera pregunta física operacional: **en un modelo finito de Ising acoplado a un baño térmico, cómo se relacionan el trabajo del protocolo, el calor, la producción de entropía y la probabilidad de terminar en un estado fundamental?**

Es un modelo estocástico matemáticamente explícito, no una simulación de un chip, una predicción universal para TSP ni una prueba sobre P vs NP. Los resultados actuales usan una instancia de tres spins y energías en unidades arbitrarias; no deben interpretarse como joules, tiempos de hardware ni mediciones experimentales.

## Modelo

Una configuración `s` tiene spins `s_i ∈ {-1,+1}` y energía

\[
E(s;\lambda) = \lambda\left(-\sum_i h_i s_i - \sum_{(i,j)} J_{ij}s_i s_j\right),
\qquad 0\leq\lambda\leq1.
\]

`lambda` escala el Hamiltoniano objetivo. En `lambda=0` todas las configuraciones tienen energía cero y la distribución inicial uniforme es el equilibrio canónico. Se mantiene fija la temperatura inversa `beta > 0` durante todo el protocolo.

Cada actualización elige un spin uniformemente, propone voltearlo y acepta el cambio de energía `ΔE` con la regla de Metropolis `min(1, exp(-beta*ΔE))`. La propuesta simétrica y esta regla garantizan balance detallado respecto a la distribución de Gibbs para el Hamiltoniano vigente.

Un protocolo es una secuencia monótona `lambda_0=0 ≤ ... ≤ lambda_m ≤ 1`. En cada intervalo se cambia `lambda` instantáneamente a configuración fija y luego se aplican las actualizaciones asignadas a ese intervalo. La API permite tanto fijar el mismo número por intervalo (`run_exact_anneal`) como mantener fijo el presupuesto total (`run_exact_anneal_with_budget`), distribuyéndolo uniformemente y devolviendo el reparto exacto. El estado es una cadena entera de `n` bits, por lo que la distribución completa se puede propagar exactamente para tamaños pequeños: no hay ruido de Monte Carlo en los promedios reportados.

## Definiciones de observables y convenciones de signo

Todas las entropías se expresan en unidades de `k_B`; el código usa logaritmos naturales. `beta` tiene unidades recíprocas a las unidades escogidas para la energía.

- Trabajo externo medio, durante los cambios de control:
  \[
  \langle W\rangle=\sum_k\sum_s p_k(s)[E(s;\lambda_{k+1})-E(s;\lambda_k)].
  \]
- Calor medio **hacia el sistema** durante transiciones térmicas:
  \[
  \langle Q_{sys}\rangle=\sum_{k,\text{updates},s,s'}p(s)P(s'|s;\lambda_k)[E(s';\lambda_k)-E(s;\lambda_k)].
  \]
  El calor hacia el baño es `Q_bath = -Q_sys`.
- Primera ley para el ensemble: `Δ<U> = <W> + <Q_sys>`.
- Entropía de Shannon del estado: `S[p] = -Σ_s p(s) ln p(s)`.
- Producción total media de entropía del sistema más baño isoterma:
  \[
  \langle\Sigma\rangle= S[p_f]-S[p_i]+\beta\langle Q_{bath}\rangle\geq0.
  \]
- Éxito: probabilidad final de estar en cualquiera de los estados de energía mínima del Hamiltoniano objetivo (se cuentan todos los estados fundamentales degenerados).

Como comprobación adicional, con condición inicial de equilibrio, baño a temperatura fija y dinámica que satisface balance detallado, se verifica

\[
\beta(\langle W\rangle-\Delta F_{eq})
= \langle\Sigma\rangle + D(p_f\|p_{eq,f}),
\]

donde `ΔF_eq` es la diferencia de energía libre de equilibrio entre los Hamiltonianos inicial/final y `D` es la divergencia KL final frente al equilibrio de Gibbs final. Para el mismo ensamble inicial canónico, la igualdad de Jarzynski `⟨exp(-beta W)⟩ = exp(-beta ΔF_eq)` ofrece otra comprobación. Estas son identidades del modelo y las convenciones anteriores; no son cotas de complejidad. Su alcance y prueba algebraica están en [LEY_TERMODINAMICA_Y_LIMITES.md](LEY_TERMODINAMICA_Y_LIMITES.md).

## Ejecutar y reproducir

Desde la raíz del repositorio:

```bash
python src/experiments/thermodynamic_annealing.py --beta 2 --total-updates 128 --stages 2 8 32
python -m unittest discover -s tests -v
```

La comparación predeterminada mantiene fijo el total de actualizaciones y las reparte de forma uniforme entre intervalos; se imprime y devuelve el vector exacto en `result.updates_by_stage`. La tabla incluye probabilidad de éxito, referencia de equilibrio final, trabajo, calor del baño, producción de entropía, KL y residuos de la primera ley, de la identidad de energía libre y de Jarzynski. También se puede usar `--updates N` para fijar N actualizaciones por intervalo, pero en ese modo el presupuesto total crece con el número de etapas. Igualar intentos de transición no iguala el coste físico de cambiar el control: el tiempo y la energía de las rampas no están modelados ni calibrados a hardware.

Implementación: `src/experiments/thermodynamic_annealing.py`. Las pruebas cubren balance detallado, estocasticidad de la matriz de transición, conservación de energía, no negatividad de producción de entropía, identidad de energía libre, relación de Jarzynski, determinismo de la propagación y validación de parámetros.

## Qué se puede concluir ahora

Solo se pueden extraer resultados exactos para este modelo de pocos spins, esta familia de protocolos y estos parámetros. El experimento sirve para depurar definiciones y explorar compromisos dentro de un sistema controlado.

No permite concluir:

- una disipación que escale exponencialmente para problemas NP-duros;
- que la lectura o estabilización de cualquier respuesta tenga un coste universal exponencial;
- una cota de tiempo de Turing, una separación P/NP ni una barrera cuántica;
- el consumo energético de un hardware real: faltan circuito, control, disipación parásita, lectura, refrigeración y calibración.

## Siguiente protocolo de investigación

1. **Verificación analítica:** usar instancias de 1–8 spins donde la distribución de Gibbs y la matriz de transición se puedan comprobar por enumeración independiente.
2. **Comparación controlada:** ya se implementó una comparación con el mismo total de actualizaciones; extenderla barriendo `beta`, la forma de `lambda(t)`, campos y acoplamientos, y después incluir el coste de controlar las rampas.
3. **Diseño estadístico:** generar familias de Ising con semilla publicada; reportar distribuciones de éxito, energía, trabajo y entropía, no solo un ejemplo representativo.
4. **Escalado:** documentar coste de enumerar `2^n` estados y limitar explícitamente cualquier conclusión al régimen exacto simulado. Para sistemas mayores, contrastar algoritmos estocásticos por muestreo y reportar intervalos de confianza.
5. **Puente a hardware:** elegir un dispositivo, mapear sus parámetros físicos, calibrar la tasa de transición y el tiempo por actualización, y medir energía total de pared incluyendo control y lectura. Mantener predicciones del modelo y mediciones como resultados separados.
6. **Afirmación nueva:** solo tras derivar y contrastar una relación cuantitativa para la arquitectura y el rango especificados; no extrapolarla automáticamente a toda computación.
