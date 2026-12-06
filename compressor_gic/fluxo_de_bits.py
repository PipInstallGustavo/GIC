"""Escrita e leitura de bits (implementação própria)."""


class EscritorDeBits:
    def __init__(self):
        self._bytes = bytearray()
        self._acumulador = 0
        self._n = 0

    def escrever(self, valor, n_bits):
        """Escreve os n_bits menos significativos de 'valor' (do mais para o menos significativo)."""
        self._acumulador = (self._acumulador << n_bits) | valor
        self._n += n_bits
        while self._n >= 8:
            self._n -= 8
            self._bytes.append((self._acumulador >> self._n) & 0xFF)
        self._acumulador &= (1 << self._n) - 1

    def finalizar(self):
        """Completa o último byte com zeros e devolve todos os bytes."""
        if self._n:
            self._bytes.append((self._acumulador << (8 - self._n)) & 0xFF)
            self._acumulador = 0
            self._n = 0
        return bytes(self._bytes)


class LeitorDeBits:
    def __init__(self, dados, inicio=0):
        self._dados = dados
        self._pos = inicio * 8

    def ler_bit(self):
        p = self._pos
        self._pos += 1
        try:
            return (self._dados[p >> 3] >> (7 - (p & 7))) & 1
        except IndexError:
            raise ValueError("Arquivo .gic truncado ou corrompido")

    def ler_bits(self, n_bits):
        if n_bits == 0:
            return 0
        p = self._pos
        self._pos += n_bits
        ini, fim = p >> 3, (p + n_bits + 7) >> 3
        if fim > len(self._dados):
            raise ValueError("Arquivo .gic truncado ou corrompido")
        bloco = int.from_bytes(self._dados[ini:fim], "big")
        sobra = (fim << 3) - (p + n_bits)
        return (bloco >> sobra) & ((1 << n_bits) - 1)
