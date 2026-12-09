# Errata científica y estado del manuscrito PDF

## Alcance editorial

El archivo `Principio de Incertidumbre Computacional por Alejandro Cantón .pdf` es el **manuscrito original** incluido en el repositorio (54 páginas; 6 partes y 25 capítulos según su índice). No es una edición revisada que incorpore las correcciones de este repositorio. Se conserva sin alteración para mantener su procedencia.

No se encontró `papers/main_paper.tex`, una carpeta `papers/` ni una fuente TeX del PDF en el checkout. Por tanto, no se puede corregir ni regenerar fielmente el libro desde LaTeX aquí. Esta hoja de erratas acompaña al PDF y señala afirmaciones que no deben citarse como resultados demostrados. No sustituye una revisión editorial línea por línea del manuscrito completo.

## Correcciones principales

| PDF | Afirmación o formulación del borrador | Estado científico actual |
|---|---|---|
| p. 1–2 | El PIC postula una barrera fundamental informacional/termodinámica y dice validar sus predicciones con evidencia empírica rigurosa. | El PIC es una propuesta heurística. Los experimentos del repositorio son ejemplos finitos; no prueban una barrera universal ni P ≠ NP. |
| p. 9 | La entropía uniforme sobre tours se trata como información que el algoritmo debe adquirir y borrar; se afirma que `n log n` supera a cualquier cota polinómica. | El conteo de tours no determina dificultad. Además, `n log n` no crece más rápido que todo polinomio; por ejemplo, `n²` crece más rápido. Un número de operaciones tampoco equivale automáticamente a bits de información sobre la solución. |
| p. 14–15 | La incertidumbre residual sobre el óptimo se deriva de los bits que un algoritmo lee; se concluye que todo algoritmo polinómico deja incertidumbre positiva. | Con el mapa completo y una regla determinista de desempate, la solución queda determinada: `H(S* | mapa)=0`. Eso no hace fácil calcularla. El modelo de acceso, la distribución y el observable deben definirse antes de usar una cota informacional. |
| p. 16–18 | El Teorema 14.1 y su corolario presentan una cota general de consultas para certificar optimalidad y la interpretan como superpolinómica. | El esquema no demuestra la cota: el tamaño del espacio de soluciones no basta para concluir que las consultas distinguen instancias ni tours. Además, `Ω(n log n)` es una cota polinómica, no superpolinómica. Una cota de consultas tampoco se convierte automáticamente en una lower bound de tiempo de Turing. |
| p. 34 | El Teorema 20.2 afirma que todo certificado polinómicamente verificable de optimalidad TSP debe medir `Ω(n log n)`. | La demostración intuitiva no justifica esa lower bound universal. El tamaño de certificados depende de la codificación y estructura; hay certificados basados en dualidad y otros métodos. La afirmación requiere una prueba formal y no debe presentarse como teorema. |
| p. 45–46 | Se extiende Landauer de borrado irreversible a adquisición de información; se propone un coste mínimo para TSP y un límite de velocidad reversible. | La extensión se etiqueta como conjetura en el PDF y no está demostrada. Landauer no implica una disipación universal por bit “adquirido” ni una cota exponencial de energía algorítmica. Computación reversible requiere un modelo distinto; cualquier límite de velocidad necesita hipótesis y derivación. |
| p. 48–49 | CuERDA y varias afirmaciones sobre Gödel/aleatoriedad se enuncian como leyes, teoremas o principios. | Son especulaciones sin definiciones operacionales o pruebas suficientes en el manuscrito. Deben rotularse como preguntas/conjeturas, no resultados establecidos. |

## Léxico recomendado para la versión actual

- **Demostrado en código:** identidades y propiedades verificadas para los modelos finitos especificados (balance detallado, primera ley, Jarzynski, conversión QUBO–Ising exhaustivamente en instancias pequeñas).
- **Explorado:** comportamiento de heurísticas y dinámicas estocásticas en instancias concretas.
- **Conjeturado / abierto:** una nueva ley física del PIC, una cota universal de energía/tiempo para optimización o cualquier consecuencia para P vs NP.

Para el modelo termodinámico y sus supuestos, véanse `THERMODYNAMIC_ISING_MODEL.md`, `PROTOCOLO_GLAUBER_TIEMPO_FINITO.md` y `LEY_TERMODINAMICA_Y_LIMITES.md`. Ninguno de esos documentos convierte las afirmaciones cuestionadas del PDF en teoremas.
