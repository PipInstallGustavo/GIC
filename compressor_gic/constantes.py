"""Constantes do formato .gic e da transformada DCT."""
import math
import struct

import numpy as np

# --- Formato do arquivo .gic ------------------------------------------------
MAGICO = b"GIC2"
CABECALHO = struct.Struct("<4sIIBB")  # magico, largura, altura, qualidade, subamostragem


# --- Matriz DCT e ordem zig-zag ---------------------------------------------
def _matriz_dct(n=8):
    d = np.zeros((n, n))
    for k in range(n):
        for i in range(n):
            c = math.sqrt(1 / n) if k == 0 else math.sqrt(2 / n)
            d[k, i] = c * math.cos((2 * i + 1) * k * math.pi / (2 * n))
    return d


def _ordem_zigzag(n=8):
    indices = sorted(
        ((i, j) for i in range(n) for j in range(n)),
        key=lambda p: (p[0] + p[1], p[0] if (p[0] + p[1]) % 2 else -p[0]),
    )
    return np.array([i * n + j for i, j in indices])


MATRIZ_DCT = _matriz_dct()
ZIGZAG = _ordem_zigzag()
