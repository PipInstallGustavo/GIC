import sys

from compressor_gic import (calcular_psnr, compactar_arquivo, decodificar,
                            descompactar_arquivo, ler_bmp)
from compressor_gic.interface import executar_interface


def main():
    a = sys.argv[1:]
    if not a:
        executar_interface()
    elif a[0] == "comprimir" and len(a) >= 3:
        q = int(a[a.index("-q") + 1]) if "-q" in a else 75
        tam_bmp, tam_gic = compactar_arquivo(a[1], a[2], q)
        with open(a[2], "rb") as f:
            psnr = calcular_psnr(ler_bmp(a[1]), decodificar(f.read()))
        print(f"{tam_bmp/1024:.1f} KB -> {tam_gic/1024:.1f} KB  "
              f"(taxa {tam_bmp/tam_gic:.1f}:1)  PSNR {psnr:.2f} dB")
    elif a[0] == "descomprimir" and len(a) >= 3:
        descompactar_arquivo(a[1], a[2])
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
