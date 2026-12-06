"""
ETAPAS COM PERDAS (descartam informação):
  RGB -> YCbCr -> subsampling de croma 4:2:0 -> DCT 8x8 -> quantização

Observação: a DCT e a quantização, sozinhas, não reduzem o número de bytes. A DCT só reorganiza
a informação e a quantização só zera/diminui coeficientes. Quem de fato reduz o tamanho é o
subsampling (menos amostras) e as técnicas sem perdas (RLE + Huffman) que exploram os zeros.
"""
import numpy as np

from .constantes import MATRIZ_DCT, ZIGZAG
from .geometria import preencher_para_8


def rgb_para_ycc(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    y = 0.299 * r + 0.587 * g + 0.114 * b
    cb = 128 - 0.168736 * r - 0.331264 * g + 0.5 * b
    cr = 128 + 0.5 * r - 0.418688 * g - 0.081312 * b
    return y, cb, cr


def ycc_para_rgb(y, cb, cr):
    cb, cr = cb - 128, cr - 128
    r = y + 1.402 * cr
    g = y - 0.344136 * cb - 0.714136 * cr
    b = y + 1.772 * cb
    return np.clip(np.stack([r, g, b], -1), 0, 255)


def reduzir_metade(plano):
    """Subsampling 2x2: cada 4 pixels viram 1 (média)."""
    a, l = plano.shape
    plano = np.pad(plano, ((0, a % 2), (0, l % 2)), mode="edge")
    return plano.reshape(plano.shape[0] // 2, 2, plano.shape[1] // 2, 2).mean(axis=(1, 3))


def _interpolar_linhas(a):
    """Dobra o número de linhas: cada nova linha = 3/4 da vizinha mais próxima + 1/4 da seguinte."""
    anterior = np.concatenate([a[:1], a[:-1]], axis=0)
    seguinte = np.concatenate([a[1:], a[-1:]], axis=0)
    saida = np.empty((a.shape[0] * 2, a.shape[1]))
    saida[0::2] = 0.75 * a + 0.25 * anterior
    saida[1::2] = 0.75 * a + 0.25 * seguinte
    return saida


def ampliar_dobro(plano, forma):
    """Operação inversa do subsampling: interpolação linear (feita do zero) nos dois eixos."""
    ampliado = _interpolar_linhas(_interpolar_linhas(plano).T).T
    return ampliado[: forma[0], : forma[1]]


def codificar_plano(plano, tabela):
    """Plano -> blocos 8x8 -> DCT -> quantização -> varredura zig-zag. Devolve inteiros (n_blocos, 64)."""
    a, l = plano.shape
    A, L = preencher_para_8(a), preencher_para_8(l)
    p = np.pad(plano, ((0, A - a), (0, L - l)), mode="edge") - 128
    blocos = p.reshape(A // 8, 8, L // 8, 8).transpose(0, 2, 1, 3)
    coefs = MATRIZ_DCT @ blocos @ MATRIZ_DCT.T
    q = np.rint(coefs / tabela).astype(np.int32)  # <-- onde a informação é descartada
    return q.reshape(-1, 64)[:, ZIGZAG]


def decodificar_plano(zz, forma, tabela):
    """Operação inversa de codificar_plano."""
    a, l = forma
    A, L = preencher_para_8(a), preencher_para_8(l)
    blocos = np.empty_like(zz)
    blocos[:, ZIGZAG] = zz
    blocos = blocos.reshape(-1, 8, 8) * tabela
    pix = MATRIZ_DCT.T @ blocos @ MATRIZ_DCT
    pix = pix.reshape(A // 8, L // 8, 8, 8).transpose(0, 2, 1, 3).reshape(A, L) + 128
    return pix[:a, :l]
