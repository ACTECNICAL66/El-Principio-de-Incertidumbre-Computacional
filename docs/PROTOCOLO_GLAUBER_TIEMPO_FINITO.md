# Ising con tiempo finito: dinámica Glauber y rampa escalonada

## Qué añade

`src/experiments/finite_time_annealing.py` agrega una escala temporal al modelo Ising. A diferencia del simulador por actualizaciones discretas, aquí los cambios de estado siguen una cadena de Markov en tiempo continuo; se especifica una duración por intervalo y una tasa de intento por spin.

La rampa de control es **escalonada**: cada valor de `lambda` se mantiene durante un intervalo de duración positiva. El cambio de Hamiltoniano entre intervalos es instantáneo y su trabajo sí se contabiliza. Refinar los escalones a tiempo total fijo aproxima una rampa continua para la dinámica de estado, pero el tiempo y la disipación del actuador al cambiar `lambda` siguen fuera del modelo. Por eso no es todavía una simulación de dispositivo.

## Dinámica y unidades

Para un volteo de spin que cambia la energía en `ΔE`, la tasa Glauber es

\[
w(s\to s') = \frac{\nu}{1+\exp(\beta\Delta E)},
\]

donde `nu` es la tasa de intento por spin y `beta=1/(k_B T)`. La razón entre tasas opuestas es `exp(-beta*ΔE)`, así que el generador satisface balance detallado con la distribución de Gibbs para `lambda` fijo. Si las energías se expresan en joules y `nu` en s⁻¹, las duraciones se expresan en segundos. En el ejemplo las energías son arbitrarias: los números no son mediciones.

En cada intervalo, el código:

1. aplica el salto de `lambda` a microestado fijo y añade su cambio de energía al trabajo medio;
2. mantiene fijo el nuevo Hamiltoniano durante el tiempo indicado;
3. propaga exactamente la distribución finita y calcula el calor esperado de los saltos estocásticos;
4. verifica la primera ley, la producción de entropía, la identidad de trabajo disipado y Jarzynski.

## Propagación sin Monte Carlo

Para el generador finito `Q`, se usa uniformización con `Λ = n*nu` y `R = I + Q/Λ`:

\[
\exp(Q\tau)=e^{-\Lambda\tau}\sum_{k=0}^\infty
\frac{(\Lambda\tau)^k}{k!}R^k.
\]

El calor integrado se calcula con las colas de la misma distribución de Poisson. El código divide intervalos largos para mantener `Λ Δt ≤ 8` y trunca la cola por debajo de `1e-14` por subintervalo. Los resultados son deterministas, sujetos a error de punto flotante y ese truncamiento controlado; no tienen error de muestreo Monte Carlo. La propagación dispersa exacta admite hasta 10 bits (1024 estados); el helper de generador denso para diagnósticos está limitado a 8 bits. El coste sigue creciendo exponencialmente, así que estos límites sirven para instancias pequeñas, no para escalar.

## Reproducir

```bash
python -m src.experiments.finite_time_annealing \
  --beta 1.2 --time 0.7 --rate 1.4 --stages 2 4 8 16 64
python -m unittest discover -s tests -v
```

La prueba compara discretizaciones de 2 a 64 etapas con el mismo tiempo total y la misma tasa, verifica que se acerquen al límite de rampa escalonada refinada y comprueba los balances termodinámicos. Otras pruebas revisan balance detallado y que una evolución suficientemente larga a `lambda` fijo relaje hacia Gibbs.

En el triángulo frustrado de demostración, para `beta=1.2`, `time=0.7` y `nu=1.4`, la probabilidad de estado fundamental cambia al refinar la rampa mientras el tiempo total se mantiene fijo. Es un resultado de esa instancia y del proceso especificado, no una ley general. El trabajo y calor reportados excluyen explícitamente coste de actuador, lectura, preparación y refrigeración.

## Qué faltaría para compararlo con un hardware

- Obtener `nu`, `beta`, acoplamientos y escala temporal de una plataforma real mediante calibración independiente.
- Medir la energía/tiempo de implementar cada cambio de control y contabilizar control, lectura, preparación, errores y refrigeración.
- Fijar instancias, semillas, métricas y análisis estadístico antes de medir; comparar con baselines en el mismo presupuesto físico.
- Separar claramente el resultado del modelo idealizado de cualquier medición experimental.
