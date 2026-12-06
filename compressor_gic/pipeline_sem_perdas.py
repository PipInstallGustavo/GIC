"""
ETAPAS SEM PERDAS (nunca perdem informação, só removem redundância):
  1. Codificação diferencial do DC (diferença para o bloco anterior)
  2. RLE: sequências de zeros dos coeficientes AC viram um par (corrida de zeros, valor)
  3. Huffman: os pares (corrida, categoria) viram códigos de tamanho variável

Conexão entre as técnicas: o RLE produz uma sequência de símbolos; as frequências desses
símbolos alimentam a construção da árvore de Huffman, que é gravada no arquivo e usada para
escrever o fluxo final de bits. Os bits de amplitude (valor exato do coeficiente) vão logo depois
de cada código.
"""
from collections import Counter

import numpy as np

from .fluxo_de_bits import EscritorDeBits, LeitorDeBits
from .huffman import (calcular_comprimentos, desserializar_tabela,
                      gerar_codigos_canonicos, serializar_tabela)

TAB_DC_LUM, TAB_DC_CROMA, TAB_AC_LUM, TAB_AC_CROMA = 0, 1, 2, 3
EOB = 0x00   # fim de bloco: o resto dos coeficientes é zero
ZRL = 0xF0   # 16 zeros seguidos sem valor não nulo depois


def _bits_da_amplitude(valor, categoria):
    return valor if valor >= 0 else valor + (1 << categoria) - 1


def _valor_da_amplitude(bits, categoria):
    return bits if bits >= (1 << (categoria - 1)) else bits - (1 << categoria) + 1


def _gerar_simbolos(blocos, croma, saida):
    """RLE dos blocos de um plano. Cada item: (tabela, simbolo, n_bits_amplitude, bits_amplitude)."""
    tab_dc = TAB_DC_CROMA if croma else TAB_DC_LUM
    tab_ac = TAB_AC_CROMA if croma else TAB_AC_LUM
    ac = blocos[:, 1:]
    dc_anterior = 0
    for i in range(blocos.shape[0]):
        dc = int(blocos[i, 0])
        dif = dc - dc_anterior
        dc_anterior = dc
        cat = abs(dif).bit_length()
        saida.append((tab_dc, cat, cat, _bits_da_amplitude(dif, cat)))

        posicoes = np.flatnonzero(ac[i])
        valores = ac[i, posicoes].tolist()
        ultimo = -1
        for pos, v in zip(posicoes.tolist(), valores):
            corrida = pos - ultimo - 1
            while corrida >= 16:
                saida.append((tab_ac, ZRL, 0, 0))
                corrida -= 16
            cat = abs(v).bit_length()
            saida.append((tab_ac, (corrida << 4) | cat, cat, _bits_da_amplitude(v, cat)))
            ultimo = pos
        if ultimo < 62:
            saida.append((tab_ac, EOB, 0, 0))


def codificar_entropia(planos_zz):
    """Lista de 3 arrays (Y, Cb, Cr) de inteiros (n_blocos, 64) -> bytes (tabelas + fluxo de bits)."""
    simbolos = []
    _gerar_simbolos(planos_zz[0], False, simbolos)
    _gerar_simbolos(planos_zz[1], True, simbolos)
    _gerar_simbolos(planos_zz[2], True, simbolos)

    frequencias = [Counter() for _ in range(4)]
    for tab, sim, _, _ in simbolos:
        frequencias[tab][sim] += 1
    tabelas = [calcular_comprimentos(f) if f else {} for f in frequencias]
    codigos = [gerar_codigos_canonicos(t) if t else {} for t in tabelas]

    escritor = EscritorDeBits()
    for tab, sim, n_bits, bits in simbolos:
        codigo, comprimento = codigos[tab][sim]
        escritor.escrever(codigo, comprimento)
        if n_bits:
            escritor.escrever(bits, n_bits)
    return b"".join(serializar_tabela(t) for t in tabelas) + escritor.finalizar()


def _decodificar_plano(leitor, n_blocos, dec_dc, dec_ac):
    saida = np.zeros((n_blocos, 64), dtype=np.int32)
    dc = 0
    for i in range(n_blocos):
        cat = dec_dc.decodificar(leitor)
        if cat:
            dc += _valor_da_amplitude(leitor.ler_bits(cat), cat)
        saida[i, 0] = dc
        k = 1
        while k < 64:
            sim = dec_ac.decodificar(leitor)
            if sim == EOB:
                break
            if sim == ZRL:
                k += 16
                continue
            k += sim >> 4
            cat = sim & 15
            if k >= 64:
                raise ValueError("Arquivo .gic corrompido")
            saida[i, k] = _valor_da_amplitude(leitor.ler_bits(cat), cat)
            k += 1
    return saida


def decodificar_entropia(dados, contagens_de_blocos):
    """Operação inversa de codificar_entropia. Devolve 3 arrays (n_blocos, 64)."""
    pos = 0
    decodificadores = []
    for _ in range(4):
        dec, pos = desserializar_tabela(dados, pos)
        decodificadores.append(dec)
    leitor = LeitorDeBits(dados, pos)
    dc_lum, dc_cro, ac_lum, ac_cro = decodificadores
    return [
        _decodificar_plano(leitor, contagens_de_blocos[0], dc_lum, ac_lum),
        _decodificar_plano(leitor, contagens_de_blocos[1], dc_cro, ac_cro),
        _decodificar_plano(leitor, contagens_de_blocos[2], dc_cro, ac_cro),
    ]
