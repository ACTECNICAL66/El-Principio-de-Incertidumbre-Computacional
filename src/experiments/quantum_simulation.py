"""Toy calculations for ideal quantum query complexity, not a quantum simulator.

Grover's algorithm gives a quadratic query speedup for unstructured search.
This script does not imply a lower bound for TSP/NP-hard problems, simulate
Shor's algorithm, or establish a universal information barrier.
"""

import math


def grover_ideal_query_estimate(n_items: int) -> int:
    """Approximate ideal Grover queries for one marked item among n_items."""
    if n_items < 1:
        raise ValueError("n_items debe ser al menos 1")
    if n_items == 1:
        return 0
    return math.ceil((math.pi / 4) * math.sqrt(n_items))


def undirected_tsp_tour_count(n_cities: int) -> int:
    """Count Hamiltonian cycles up to rotation and reversal in a complete graph."""
    if n_cities < 1:
        raise ValueError("n_cities debe ser al menos 1")
    if n_cities <= 2:
        return 1
    return math.factorial(n_cities - 1) // 2


if __name__ == "__main__":
    print("Ilustración de consultas ideales de Grover para búsqueda no estructurada")
    print("No es simulación física ni una cota inferior para TSP o problemas NP-duros.\n")
    for size in (100, 1_000, 1_000_000, 1_000_000_000):
        print(
            f"N={size:>10} | búsqueda clásica (orden de magnitud)={size:>10} | "
            f"Grover ideal≈{grover_ideal_query_estimate(size):>6} consultas"
        )

    print("\nEl número de tours TSP crece combinatoriamente, pero contarlo no determina")
    print("el coste de optimización ni demuestra una barrera cuántica.")
    for n_cities in (10, 20, 50):
        print(f"n={n_cities:2d} ciudades | tours no orientados={undirected_tsp_tour_count(n_cities):.4e}")
