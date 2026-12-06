# GIC – Gustavo Image Codec - Compactador de Imagens

Compactador/descompactador de imagens BMP com formato próprio `.gic`.

## Uso
```
pip install numpy
python main.py                                  # interface (original x compactada lado a lado)
python main.py comprimir  imagem.bmp saida.gic -q 75
python main.py descomprimir saida.gic volta.bmp
```

## Estratégia 

![Arquitetura](./arquitetura_gic.svg)

COM PERDAS
1. RGB -> YCbCr (separa brilho de cor)
2. **Subsampling de croma 4:2:0** – técnica com perdas: Cb e Cr ficam com 1/4 das amostras
3. DCT 8x8 por bloco (só reorganiza a informação; não perde nada sozinha)
4. Quantização dos coeficientes (descarta detalhes que o olho nota menos; cria muitos zeros).
   Sozinha ela não reduz bytes: serve para tornar os dados compactáveis pelas técnicas abaixo.

SEM PERDAS

5. Varredura zig-zag + diferença do DC entre blocos vizinhos
6. **RLE** – corridas de zeros viram (corrida, categoria, amplitude); EOB marca "o resto é zero"
7. **Huffman** (canônico, árvore calculada por imagem e gravada no arquivo) sobre os símbolos do RLE

Conexão RLE -> Huffman: as frequências dos símbolos gerados pelo RLE montam a árvore de Huffman;
o fluxo final é: código de Huffman + bits de amplitude, bloco a bloco.

Tudo foi implementado do zero (BMP, DCT, subsampling, interpolação, RLE, Huffman, escrita de bits).
NumPy é usado apenas para operações aritméticas com arrays; nenhuma biblioteca de compressão é usada.

## Formato .gic
`GIC` | largura (4B) | altura (4B) | qualidade (1B) | subsampling (1B) | 4 tabelas de Huffman | fluxo de bits
