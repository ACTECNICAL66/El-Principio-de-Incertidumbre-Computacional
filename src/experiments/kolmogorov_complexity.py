"""Compression-size demo for tours; this does NOT compute Kolmogorov complexity.

A fixed compressor such as zlib measures one representation's compressibility.
It cannot establish K(x), time-bounded K^t(x), optimality of a route, or a
lower bound against all algorithms.
"""

import json
import random
import zlib


def compressed_size_bytes(route):
    """Return compressed JSON byte length, a codec-specific proxy only."""
    data = json.dumps(route, separators=(",", ":")).encode("utf-8")
    return len(zlib.compress(data))


def generar_ruta_aleatoria(n, seed=None):
    if n < 1:
        raise ValueError("n debe ser al menos 1")
    rng = random.Random(seed)
    route = list(range(n))
    rng.shuffle(route)
    return route + [route[0]]


# Legacy name kept for compatibility with old notebooks.
def complejidad_aproximada(ruta):
    """Legacy alias; reports compressed bytes, not Kolmogorov complexity."""
    return compressed_size_bytes(ruta)


if __name__ == "__main__":
    print("Tamaño comprimido de rutas (proxy dependiente de zlib; no es K(x))")
    print("Tamaños bajos/altos aquí no demuestran facilidad/dificultad de optimización.\n")
    for n in (8, 10, 20, 50, 100):
        route = generar_ruta_aleatoria(n, seed=12345 + n)
        raw_size = len(json.dumps(route, separators=(",", ":")).encode("utf-8"))
        compressed_size = compressed_size_bytes(route)
        print(f"n={n:3d} | JSON={raw_size:4d} bytes | zlib={compressed_size:4d} bytes")
