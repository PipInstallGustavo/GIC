"""Interface gráfica (Tkinter)"""
import os
import threading

import numpy as np

from .bmp import ler_bmp, salvar_bmp
from .codec import codificar, decodificar
from .constantes import CABECALHO
from .metricas import calcular_psnr


def _reduzir_para_caber(rgb, max_l, max_a):
    """Reduz por média de blocos inteiros até caber na área disponível."""
    a, l = rgb.shape[:2]
    fator = max(1, -(-l // max_l), -(-a // max_a))
    if fator > 1:
        a2, l2 = a // fator, l // fator
        rgb = rgb[: a2 * fator, : l2 * fator].reshape(a2, fator, l2, fator, 3).mean(axis=(1, 3)).astype(np.uint8)
    return rgb


def executar_interface():
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    class Aplicativo:
        def __init__(self, raiz):
            self.raiz = raiz
            raiz.title("Gustavo Image Codec (GIC) - original x compactada")
            raiz.geometry("1200x720")
            self.original = self.decodificada = self.dados = None
            self.bytes_original = 0
            self._fotos = [None, None]
            self._ocupado = False

            barra = ttk.Frame(raiz, padding=6)
            barra.pack(fill="x")
            ttk.Button(barra, text="Abrir BMP…", command=self.abrir_bmp).pack(side="left")
            ttk.Button(barra, text="Abrir .gic…", command=self.abrir_gic).pack(side="left", padx=4)
            ttk.Label(barra, text="  Qualidade:").pack(side="left")
            self.q = tk.IntVar(value=75)
            self.escala = tk.Scale(barra, from_=1, to=100, orient="horizontal", length=220, variable=self.q)
            self.escala.pack(side="left")
            self.escala.bind("<ButtonRelease-1>", lambda e: self.comprimir())
            self.sub = tk.StringVar(value="auto")
            ttk.Label(barra, text="  Croma:").pack(side="left")
            combo = ttk.Combobox(barra, textvariable=self.sub, width=8, state="readonly",
                                 values=["auto", "4:2:0", "4:4:4"])
            combo.pack(side="left")
            combo.bind("<<ComboboxSelected>>", lambda e: self.comprimir())
            ttk.Button(barra, text="Salvar .gic…", command=self.salvar_gic).pack(side="right")
            ttk.Button(barra, text="Exportar BMP…", command=self.exportar_bmp).pack(side="right", padx=4)

            paineis = ttk.Frame(raiz)
            paineis.pack(fill="both", expand=True)
            paineis.columnconfigure((0, 1), weight=1, uniform="p")
            paineis.rowconfigure(1, weight=1)
            ttk.Label(paineis, text="ORIGINAL", font=("TkDefaultFont", 10, "bold")).grid(row=0, column=0)
            ttk.Label(paineis, text="COMPACTADA (.gic descompactado)", font=("TkDefaultFont", 10, "bold")).grid(row=0, column=1)
            self.esquerda = tk.Label(paineis, bg="#222")
            self.direita = tk.Label(paineis, bg="#222")
            self.esquerda.grid(row=1, column=0, sticky="nsew", padx=2)
            self.direita.grid(row=1, column=1, sticky="nsew", padx=2)

            self.info = tk.StringVar(value="Abra um arquivo BMP para começar.")
            ttk.Label(raiz, textvariable=self.info, padding=6).pack(fill="x")
            self._agendado = None
            paineis.bind("<Configure>", self._atualizar_com_atraso)

        def abrir_bmp(self):
            caminho = filedialog.askopenfilename(filetypes=[("Imagem BMP", "*.bmp"), ("Todos", "*.*")])
            if not caminho:
                return
            try:
                self.original = ler_bmp(caminho)
            except Exception as e:
                messagebox.showerror("Erro", str(e))
                return
            self.bytes_original = os.path.getsize(caminho)
            self.comprimir()

        def abrir_gic(self):
            caminho = filedialog.askopenfilename(filetypes=[("Imagem GIC", "*.gic")])
            if not caminho:
                return
            try:
                with open(caminho, "rb") as f:
                    self.dados = f.read()
                self.decodificada = decodificar(self.dados)
            except Exception as e:
                messagebox.showerror("Erro", str(e))
                return
            self.q.set(CABECALHO.unpack_from(self.dados)[3])
            self._atualizar_info()
            self.atualizar()

        def comprimir(self):
            if self.original is None or self._ocupado:
                return
            self._ocupado = True
            self.info.set("Compactando…")
            modo = {"auto": None, "4:2:0": True, "4:4:4": False}[self.sub.get()]
            q = self.q.get()

            def trabalho():
                try:
                    dados = codificar(self.original, q, modo)
                    dec = decodificar(dados)
                    self.raiz.after(0, lambda: self._concluido(dados, dec))
                except Exception as e:
                    self.raiz.after(0, lambda: (setattr(self, "_ocupado", False), messagebox.showerror("Erro", str(e))))

            threading.Thread(target=trabalho, daemon=True).start()

        def _concluido(self, dados, dec):
            self.dados, self.decodificada, self._ocupado = dados, dec, False
            self._atualizar_info()
            self.atualizar()

        def _atualizar_info(self):
            n = len(self.dados)
            texto = f"Tamanho GIC: {n/1024:.1f} KB"
            if self.original is not None:
                texto += (f"  |  BMP original: {self.bytes_original/1024:.1f} KB"
                          f"  |  taxa de compressão: {self.bytes_original/n:.1f}:1"
                          f"  |  PSNR: {calcular_psnr(self.original, self.decodificada):.2f} dB")
            self.info.set(texto)

        def salvar_gic(self):
            if not self.dados:
                return
            caminho = filedialog.asksaveasfilename(defaultextension=".gic", filetypes=[("Imagem GIC", "*.gic")])
            if caminho:
                with open(caminho, "wb") as f:
                    f.write(self.dados)

        def exportar_bmp(self):
            if self.decodificada is None:
                return
            caminho = filedialog.asksaveasfilename(defaultextension=".bmp", filetypes=[("Imagem BMP", "*.bmp")])
            if caminho:
                salvar_bmp(caminho, self.decodificada)

        def _atualizar_com_atraso(self, _e=None):
            if self._agendado:
                self.raiz.after_cancel(self._agendado)
            self._agendado = self.raiz.after(120, self.atualizar)

        def _mostrar(self, rotulo, idx, rgb):
            if rgb is None:
                rotulo.configure(image="")
                return
            l, a = max(rotulo.winfo_width() - 4, 50), max(rotulo.winfo_height() - 4, 50)
            vista = _reduzir_para_caber(rgb, l, a)
            cabecalho = b"P6 %d %d 255\n" % (vista.shape[1], vista.shape[0])
            self._fotos[idx] = tk.PhotoImage(data=cabecalho + vista.tobytes())
            rotulo.configure(image=self._fotos[idx])

        def atualizar(self):
            self._mostrar(self.esquerda, 0, self.original)
            self._mostrar(self.direita, 1, self.decodificada)

    raiz = tk.Tk()
    Aplicativo(raiz)
    raiz.mainloop()
