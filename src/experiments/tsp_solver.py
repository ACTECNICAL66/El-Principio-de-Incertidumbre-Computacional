"""Practical TSP solver: exact Held–Karp for small instances and a heuristic for larger ones.

The exact method takes O(n^2 2^n) time and O(n 2^n) memory. The heuristic
uses multi-start nearest neighbour followed by 2-opt (for symmetric matrices);
it is fast and often useful, but does not certify optimality.
"""

from __future__ import annotations

import argparse
import math
import random
from typing import List, Optional, Sequence, Tuple

Route = List[int]
Matrix = Sequence[Sequence[float]]


def validate_matrix(matrix: Matrix) -> int:
    """Validate a complete, square, non-negative distance matrix."""
    n = len(matrix)
    if n == 0:
        raise ValueError("La matriz debe contener al menos una ciudad.")
    if any(len(row) != n for row in matrix):
        raise ValueError("La matriz de distancias debe ser cuadrada.")
    for i, row in enumerate(matrix):
        for j, value in enumerate(row):
            if not math.isfinite(value) or value < 0:
                raise ValueError("Las distancias deben ser finitas y no negativas.")
            if i == j and value != 0:
                raise ValueError("La diagonal de distancias debe ser cero.")
    return n


def is_symmetric(matrix: Matrix, tolerance: float = 1e-9) -> bool:
    return all(
        abs(matrix[i][j] - matrix[j][i]) <= tolerance
        for i in range(len(matrix))
        for j in range(i + 1, len(matrix))
    )


def tour_cost(matrix: Matrix, route: Sequence[int]) -> float:
    """Cost of a closed route; route must start and end at the same city."""
    n = validate_matrix(matrix)
    if len(route) != n + 1 or route[0] != route[-1]:
        raise ValueError("La ruta debe ser un ciclo cerrado que visite cada ciudad una vez.")
    if set(route[:-1]) != set(range(n)) or len(set(route[:-1])) != n:
        raise ValueError("La ruta debe visitar cada ciudad exactamente una vez.")
    return sum(matrix[route[i]][route[i + 1]] for i in range(n))


def held_karp(matrix: Matrix, start: int = 0) -> Tuple[Route, float]:
    """Return a globally optimal tour using the Held–Karp dynamic program."""
    n = validate_matrix(matrix)
    if not 0 <= start < n:
        raise ValueError("La ciudad inicial está fuera de rango.")
    if n == 1:
        return [start, start], 0.0

    # Map each non-start city to one bit in the subset mask.
    nodes = [city for city in range(n) if city != start]
    m = len(nodes)
    # dp[(mask, j)] is the cheapest path start -> ... -> nodes[j] visiting mask.
    dp = {}
    parent = {}
    for j, city in enumerate(nodes):
        mask = 1 << j
        dp[(mask, j)] = matrix[start][city]
        parent[(mask, j)] = None

    for mask in range(1, 1 << m):
        for j, city_j in enumerate(nodes):
            if not mask & (1 << j) or mask == (1 << j):
                continue
            previous_mask = mask ^ (1 << j)
            best_cost = math.inf
            best_previous: Optional[int] = None
            for k, city_k in enumerate(nodes):
                if previous_mask & (1 << k):
                    candidate = dp[(previous_mask, k)] + matrix[city_k][city_j]
                    if candidate < best_cost:
                        best_cost, best_previous = candidate, k
            dp[(mask, j)] = best_cost
            parent[(mask, j)] = best_previous

    full_mask = (1 << m) - 1
    last = min(
        range(m),
        key=lambda j: dp[(full_mask, j)] + matrix[nodes[j]][start],
    )
    optimum = dp[(full_mask, last)] + matrix[nodes[last]][start]

    reverse_path = []
    mask, j = full_mask, last
    while j is not None:
        reverse_path.append(nodes[j])
        previous = parent[(mask, j)]
        mask ^= 1 << j
        j = previous
    route = [start] + list(reversed(reverse_path)) + [start]
    return route, optimum


def nearest_neighbour(matrix: Matrix, start: int) -> Tuple[Route, float]:
    n = validate_matrix(matrix)
    if not 0 <= start < n:
        raise ValueError("La ciudad inicial está fuera de rango.")
    route = [start]
    unvisited = set(range(n)) - {start}
    current = start
    while unvisited:
        next_city = min(unvisited, key=lambda city: (matrix[current][city], city))
        route.append(next_city)
        unvisited.remove(next_city)
        current = next_city
    route.append(start)
    return route, tour_cost(matrix, route)


def two_opt(matrix: Matrix, route: Sequence[int]) -> Tuple[Route, float]:
    """Improve a symmetric TSP tour by reversing segments until locally optimal."""
    n = validate_matrix(matrix)
    if not is_symmetric(matrix):
        raise ValueError("2-opt implementado aquí requiere una matriz simétrica.")
    tour_cost(matrix, route)  # validates the route
    best = list(route)
    improved = True
    while improved:
        improved = False
        for i in range(1, n - 1):
            for k in range(i + 1, n):
                a, b = best[i - 1], best[i]
                c, d = best[k], best[(k + 1) % n]
                delta = matrix[a][c] + matrix[b][d] - matrix[a][b] - matrix[c][d]
                if delta < -1e-12:
                    best[i : k + 1] = reversed(best[i : k + 1])
                    improved = True
                    break
            if improved:
                break
    return best, tour_cost(matrix, best)


def heuristic(matrix: Matrix) -> Tuple[Route, float]:
    """Return a good tour from all nearest-neighbour starts, refined with 2-opt."""
    n = validate_matrix(matrix)
    symmetric = is_symmetric(matrix)
    best_route: Optional[Route] = None
    best_cost = math.inf
    for start in range(n):
        route, cost = nearest_neighbour(matrix, start)
        if symmetric:
            route, cost = two_opt(matrix, route)
        if cost < best_cost:
            best_route, best_cost = route, cost
    assert best_route is not None
    return best_route, best_cost


def random_euclidean_instance(n: int, seed: int = 42, scale: float = 100.0) -> List[List[float]]:
    if n < 1:
        raise ValueError("n debe ser al menos 1.")
    rng = random.Random(seed)
    points = [(rng.random() * scale, rng.random() * scale) for _ in range(n)]
    return [
        [math.hypot(x1 - x2, y1 - y2) for x2, y2 in points]
        for x1, y1 in points
    ]


def solve(matrix: Matrix, exact_limit: int = 16) -> Tuple[Route, float, str]:
    """Choose exact optimization when feasible; otherwise return a heuristic tour."""
    n = validate_matrix(matrix)
    if n <= exact_limit:
        route, cost = held_karp(matrix)
        return route, cost, "exacto (Held–Karp)"
    route, cost = heuristic(matrix)
    return route, cost, "heurístico (multi-start + 2-opt)"


def main() -> None:
    parser = argparse.ArgumentParser(description="Resuelve una instancia euclidiana de TSP.")
    parser.add_argument("-n", "--n", type=int, default=12, help="número de ciudades (predeterminado: 12)")
    parser.add_argument("--seed", type=int, default=42, help="semilla reproducible")
    parser.add_argument(
        "--exact-limit", type=int, default=16,
        help="máximo n para usar Held–Karp; por encima se usa la heurística (predeterminado: 16)",
    )
    args = parser.parse_args()
    if args.exact_limit < 1:
        parser.error("--exact-limit debe ser al menos 1")

    matrix = random_euclidean_instance(args.n, args.seed)
    route, cost, method = solve(matrix, args.exact_limit)
    print(f"Ciudades: {args.n}")
    print(f"Método: {method}")
    print("Ruta: " + " -> ".join(map(str, route)))
    print(f"Distancia total: {cost:.6f}")
    if method.startswith("heurístico"):
        print("Nota: es una buena solución encontrada, no una prueba de optimalidad.")


if __name__ == "__main__":
    main()
