"""Codificação de Huffman canônica (implementação própria)."""
import heapq

LIMITE_COMPRIMENTO = 24


def _comprimentos_huffman(frequencias):
    """Monta a árvore de Huffman e devolve {simbolo: profundidade}."""
    if len(frequencias) == 1:
        return {s: 1 for s in frequencias}
    heap = [(f, i, s) for i, (s, f) in enumerate(sorted(frequencias.items()))]
    heapq.heapify(heap)
    contador = len(heap)
    while len(heap) > 1:
        f1, _, a = heapq.heappop(heap)
        f2, _, b = heapq.heappop(heap)
        heapq.heappush(heap, (f1 + f2, contador, (a, b)))
        contador += 1
    comprimentos = {}
    pilha = [(heap[0][2], 0)]
    while pilha:
        no, profundidade = pilha.pop()
        if isinstance(no, tuple):
            pilha.append((no[0], profundidade + 1))
            pilha.append((no[1], profundidade + 1))
        else:
            comprimentos[no] = profundidade
    return comprimentos


def calcular_comprimentos(frequencias):
    """{simbolo: frequencia} -> {simbolo: comprimento do código}, limitando o comprimento máximo."""
    freq = dict(frequencias)
    while True:
        comprimentos = _comprimentos_huffman(freq)
        if max(comprimentos.values()) <= LIMITE_COMPRIMENTO:
            return comprimentos
        freq = {s: (f + 1) // 2 for s, f in freq.items()}  # suaviza as frequências e tenta de novo


def gerar_codigos_canonicos(comprimentos):
    """{simbolo: comprimento} -> {simbolo: (codigo, comprimento)} no formato canônico."""
    ordenados = sorted(comprimentos.items(), key=lambda p: (p[1], p[0]))
    codigos = {}
    codigo = 0
    anterior = ordenados[0][1]
    for simbolo, comprimento in ordenados:
        codigo <<= comprimento - anterior
        anterior = comprimento
        codigos[simbolo] = (codigo, comprimento)
        codigo += 1
    return codigos


def serializar_tabela(comprimentos):
    """Guarda só: comprimento máximo, quantos códigos há de cada comprimento e os símbolos em ordem."""
    if not comprimentos:
        return b"\x00"
    ordenados = sorted(comprimentos.items(), key=lambda p: (p[1], p[0]))
    maximo = ordenados[-1][1]
    contagens = [0] * maximo
    for _, c in ordenados:
        contagens[c - 1] += 1
    return bytes([maximo]) + bytes(contagens) + bytes(s for s, _ in ordenados)


class DecodificadorHuffman:
    def __init__(self, contagens, simbolos):
        self.contagens = contagens
        self.simbolos = simbolos
        self.primeiro_codigo = []
        self.primeiro_indice = []
        codigo = indice = 0
        for c in contagens:
            self.primeiro_codigo.append(codigo)
            self.primeiro_indice.append(indice)
            codigo = (codigo + c) << 1
            indice += c

    def decodificar(self, leitor):
        codigo = 0
        for i, c in enumerate(self.contagens):
            codigo = (codigo << 1) | leitor.ler_bit()
            delta = codigo - self.primeiro_codigo[i]
            if 0 <= delta < c:
                return self.simbolos[self.primeiro_indice[i] + delta]
        raise ValueError("Código de Huffman inválido (arquivo corrompido)")


def desserializar_tabela(dados, pos):
    """Lê uma tabela gravada por serializar_tabela. Devolve (decodificador, nova_posicao)."""
    maximo = dados[pos]
    pos += 1
    contagens = list(dados[pos:pos + maximo])
    pos += maximo
    n = sum(contagens)
    simbolos = list(dados[pos:pos + n])
    pos += n
    return DecodificadorHuffman(contagens, simbolos), pos
