"""Interface pública do codec: junta as etapas com perdas e as sem perdas."""
import os

import numpy as np

from .bmp import ler_bmp, salvar_bmp
from .constantes import CABECALHO, MAGICO
from .geometria import formas_dos_planos, numero_de_blocos
from .pipeline_com_perdas import (ampliar_dobro, codificar_plano, decodificar_plano,
                                  reduzir_metade, rgb_para_ycc, ycc_para_rgb)
from .pipeline_sem_perdas import codificar_entropia, decodificar_entropia
from .quantizacao import Q_CROMINANCIA, Q_LUMINANCIA, tabela_escalada


def codificar(rgb, qualidade=75, subamostragem=None):
    """Array RGB uint8 (altura, largura, 3) -> bytes .gic. subamostragem=None -> automático (desligada em qualidade >= 90)."""
    rgb = np.asarray(rgb)
    if rgb.ndim != 3 or rgb.shape[2] != 3:
        raise ValueError("Esperado um array RGB (altura, largura, 3)")
    qualidade = int(min(100, max(1, qualidade)))
    if subamostragem is None:
        subamostragem = qualidade < 90
    altura, largura = rgb.shape[:2]
    y, cb, cr = rgb_para_ycc(rgb.astype(np.float64))
    if subamostragem:
        cb, cr = reduzir_metade(cb), reduzir_metade(cr)
    tab_l = tabela_escalada(Q_LUMINANCIA, qualidade)
    tab_c = tabela_escalada(Q_CROMINANCIA, qualidade)
    planos = [codificar_plano(y, tab_l), codificar_plano(cb, tab_c), codificar_plano(cr, tab_c)]
    corpo = codificar_entropia(planos)
    return CABECALHO.pack(MAGICO, largura, altura, qualidade, int(bool(subamostragem))) + corpo


def decodificar(dados):
    """Bytes .gic -> array RGB uint8 (altura, largura, 3)."""
    if len(dados) < CABECALHO.size:
        raise ValueError("Arquivo .gic inválido")
    magico, largura, altura, qualidade, sub = CABECALHO.unpack_from(dados)
    if magico != MAGICO:
        raise ValueError("O arquivo não é um .gic válido")
    formas = formas_dos_planos(largura, altura, sub)
    contagens = [numero_de_blocos(f) for f in formas]
    zz = decodificar_entropia(dados[CABECALHO.size:], contagens)
    tab_l = tabela_escalada(Q_LUMINANCIA, qualidade)
    tab_c = tabela_escalada(Q_CROMINANCIA, qualidade)
    y, cb, cr = [decodificar_plano(z, f, t) for z, f, t in zip(zz, formas, (tab_l, tab_c, tab_c))]
    if sub:
        cb, cr = ampliar_dobro(cb, (altura, largura)), ampliar_dobro(cr, (altura, largura))
    return np.rint(ycc_para_rgb(y, cb, cr)).astype(np.uint8)


def compactar_arquivo(caminho_bmp, caminho_gic, qualidade=75, subamostragem=None):
    """BMP -> .gic. Devolve (tamanho_do_bmp, tamanho_do_gic) em bytes."""
    dados = codificar(ler_bmp(caminho_bmp), qualidade, subamostragem)
    with open(caminho_gic, "wb") as f:
        f.write(dados)
    return os.path.getsize(caminho_bmp), len(dados)


def descompactar_arquivo(caminho_gic, caminho_bmp):
    """.gic -> BMP."""
    with open(caminho_gic, "rb") as f:
        salvar_bmp(caminho_bmp, decodificar(f.read()))
