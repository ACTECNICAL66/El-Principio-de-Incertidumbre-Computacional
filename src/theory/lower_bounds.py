"""Small query-model illustrations; deliberately not a P-vs-NP lower bound.

For a complete undirected graph represented by an explicit distance matrix,
there are n choose 2 distinct edge weights. Reading every entry costs that
many queries in this representation. This is only an input-access count: it
is not a lower bound for every representation, nor a proof of NP-hardness or
of a super-polynomial Turing-time lower bound.
"""

import math


def dense_undirected_edge_count(n: int) -> int:
    """Number of off-diagonal entries in a symmetric complete graph matrix."""
    if n < 1:
        raise ValueError("n debe ser al menos 1")
    return n * (n - 1) // 2


def bits_to_index_one_of(k: int) -> float:
    """Information needed to identify one of k equally likely labels."""
    if k < 1:
        raise ValueError("k debe ser al menos 1")
    return math.log2(k)


if __name__ == "__main__":
    print("Ilustración de acceso a una entrada explícita (no una cota de P vs NP)")
    for n in (10, 20, 50, 100):
        edges = dense_undirected_edge_count(n)
        print(f"n={n:3d} | entradas de arista: {edges} | bits para etiquetar una de ellas: {bits_to_index_one_of(edges):.2f}")
    print("Leer todas las entradas puede costar Θ(n²) consultas incluso si el problema es fácil.")
