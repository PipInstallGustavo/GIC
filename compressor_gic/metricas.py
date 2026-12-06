"""Métricas de qualidade."""
import math

import numpy as np


def calcular_psnr(a, b):
    """PSNR (dB) entre dois arrays RGB uint8 de mesma forma."""
    mse = np.mean((a.astype(np.float64) - b.astype(np.float64)) ** 2)
    return float("inf") if mse == 0 else 10 * math.log10(255 ** 2 / mse)
