"""Funções auxiliares de dimensões e preenchimento de blocos."""
import math


def preencher_para_8(n):
    """Arredonda n para cima até o próximo múltiplo de 8."""
    return (n + 7) // 8 * 8


def formas_dos_planos(largura, altura, subamostragem):
    """Formas (altura, largura) dos planos Y, Cb e Cr."""
    cl, ca = (math.ceil(largura / 2), math.ceil(altura / 2)) if subamostragem else (largura, altura)
    return [(altura, largura), (ca, cl), (ca, cl)]


def numero_de_blocos(forma):
    """Quantidade de blocos 8x8 de um plano com a forma dada."""
    return (preencher_para_8(forma[0]) // 8) * (preencher_para_8(forma[1]) // 8)
