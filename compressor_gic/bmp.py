"""Leitura e escrita de arquivos BMP (implementação própria, sem bibliotecas de imagem)."""
import struct

import numpy as np


def ler_bmp(caminho):
    """Lê um BMP e devolve um array uint8 de forma (altura, largura, 3) em RGB."""
    with open(caminho, "rb") as f:
        return decodificar_bmp(f.read())


def _extrair_canal(valores, mascara):
    """Extrai um canal de pixels de 16/32 bits (BI_BITFIELDS) e escala para 8 bits."""
    if mascara == 0:
        return np.zeros(valores.shape, dtype=np.uint8)
    deslocamento = (mascara & -mascara).bit_length() - 1
    n_bits = bin(mascara >> deslocamento).count("1")
    canal = (valores & mascara) >> deslocamento
    return (canal.astype(np.uint32) * 255 // ((1 << n_bits) - 1)).astype(np.uint8)


def decodificar_bmp(dados):
    if dados[:2] != b"BM":
        raise ValueError("O arquivo não é um BMP válido")
    deslocamento = struct.unpack_from("<I", dados, 10)[0]
    tam_cabecalho = struct.unpack_from("<I", dados, 14)[0]
    if tam_cabecalho < 40:
        raise ValueError("Cabeçalho BMP antigo (OS/2) não suportado")
    largura, altura, _planos, bpp, compressao = struct.unpack_from("<iiHHI", dados, 18)
    cores_usadas = struct.unpack_from("<I", dados, 46)[0]
    if compressao not in (0, 3):
        raise ValueError("BMP com compressão interna (RLE/JPEG) não suportado")

    de_cima_para_baixo = altura < 0
    altura = abs(altura)
    passo = ((largura * bpp + 31) // 32) * 4
    bruto = np.frombuffer(dados, dtype=np.uint8, count=passo * altura, offset=deslocamento)
    bruto = bruto.reshape(altura, passo)

    if bpp == 24:
        pixels = bruto[:, : largura * 3].reshape(altura, largura, 3)[..., ::-1]  # BGR -> RGB
    elif bpp in (1, 4, 8):
        total = 1 << bpp
        n = cores_usadas or total
        paleta = np.zeros((total, 3), dtype=np.uint8)
        entradas = np.frombuffer(dados, dtype=np.uint8, count=n * 4, offset=14 + tam_cabecalho)
        paleta[:n] = entradas.reshape(n, 4)[:, [2, 1, 0]]
        if bpp == 8:
            indices = bruto[:, :largura]
        elif bpp == 4:
            indices = np.stack([bruto >> 4, bruto & 15], axis=-1).reshape(altura, -1)[:, :largura]
        else:
            indices = np.unpackbits(bruto, axis=1)[:, :largura]
        pixels = paleta[indices]
    elif bpp in (16, 32):
        n_bytes = bpp // 8
        tipo = "<u2" if bpp == 16 else "<u4"
        valores = np.ascontiguousarray(bruto[:, : largura * n_bytes]).view(tipo).reshape(altura, largura)
        valores = valores.astype(np.uint32)
        if compressao == 3:
            mr, mg, mb = struct.unpack_from("<III", dados, 54)
        elif bpp == 32:
            mr, mg, mb = 0x00FF0000, 0x0000FF00, 0x000000FF
        else:
            mr, mg, mb = 0x7C00, 0x03E0, 0x001F
        pixels = np.stack([_extrair_canal(valores, m) for m in (mr, mg, mb)], axis=-1)
    else:
        raise ValueError(f"BMP de {bpp} bits por pixel não suportado")

    if not de_cima_para_baixo:
        pixels = pixels[::-1]
    return np.ascontiguousarray(pixels, dtype=np.uint8)


def salvar_bmp(caminho, rgb):
    """Salva um array RGB uint8 (altura, largura, 3) como BMP de 24 bits."""
    altura, largura = rgb.shape[:2]
    passo = (largura * 3 + 3) // 4 * 4
    linhas = np.zeros((altura, passo), dtype=np.uint8)
    linhas[:, : largura * 3] = rgb[::-1, :, ::-1].reshape(altura, largura * 3)
    tam_pixels = passo * altura
    cab_arquivo = struct.pack("<2sIHHI", b"BM", 54 + tam_pixels, 0, 0, 54)
    cab_info = struct.pack("<IiiHHIIiiII", 40, largura, altura, 1, 24, 0, tam_pixels, 2835, 2835, 0, 0)
    with open(caminho, "wb") as f:
        f.write(cab_arquivo + cab_info + linhas.tobytes())
