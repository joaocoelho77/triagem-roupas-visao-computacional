#!/usr/bin/env python3
"""Gera a imagem-resumo das bases públicas (docs/figuras/resumo_bases_publicas.png).

    cd Projeto_CFTV_Lavanderia && source ativar.sh
    python scripts/gerar_resumo_bases.py

Como o autor não enxerga a imagem, o script CONFERE sozinho se algum texto
saiu da figura ou do seu painel, e imprime o resultado no fim.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

RAIZ = Path(__file__).resolve().parents[1]
SAIDA = RAIZ / "docs" / "figuras" / "resumo_bases_publicas.png"

NAVY, CINZA, BRANCO = "#16283f", "#eef1f5", "#ffffff"
VERDE, VERM, AMBAR, TEXTO, SUAVE = "#1f9d55", "#cf3d3d", "#d99114", "#16283f", "#5b6b7d"

fig = plt.figure(figsize=(16, 10), dpi=150)
fig.patch.set_facecolor(BRANCO)


def card(x, y, w, h, cor=CINZA):
    fig.patches.append(FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.004,rounding_size=0.012",
        linewidth=0, facecolor=cor, transform=fig.transFigure, zorder=0))


def rotulo_painel(x, y, titulo, sub):
    fig.text(x, y, titulo, fontsize=13, fontweight="bold", color=TEXTO, va="top")
    fig.text(x, y - 0.028, sub, fontsize=9.5, color=SUAVE, va="top")


# ----------------------------------------------------------------- cabeçalho
fig.patches.append(Rectangle((0, 0.90), 1, 0.10, facecolor=NAVY,
                             transform=fig.transFigure, zorder=0))
fig.text(0.03, 0.962, "BASES PÚBLICAS — FRENTE A", fontsize=24, fontweight="bold",
         color=BRANCO, va="center")
fig.text(0.03, 0.925, "O que foi baixado, o que o PDF errou e o que isso muda no plano",
         fontsize=11.5, color="#a9bed6", va="center")
fig.text(0.97, 0.945, "verificado na fonte · 30/10/2026", fontsize=9.5, color="#a9bed6",
         va="center", ha="right")

# ------------------------------------------------- A) baixado e conferido
card(0.03, 0.27, 0.44, 0.60)
rotulo_painel(0.05, 0.845, "BAIXADO E CONFERIDO",
              "tamanho batendo byte a byte com o que o servidor anuncia")
axA = fig.add_axes([0.055, 0.30, 0.395, 0.49])
axA.axis("off")
axA.set_xlim(0, 1)
axA.set_ylim(0, 1)

itens = [
    ("Video Folding  5%", 2.851, "2.851.110.264 bytes", "2,85 GB", VERDE),
    ("HaGRID  no_gesture", 0.518, "517.860.551 bytes", "0,52 GB", VERDE),
    ("HaGRID  anotações", 0.719, "719.041.314 bytes", "0,72 GB", VERDE),
    ("MediaPipe  modelo", 0.0078, "7.819.105 bytes", "7,8 MB", SUAVE),
]
y = 0.82
for nome, gb, bytes_, rotulo, cor in itens:
    axA.text(0.0, y + 0.075, nome, fontsize=11.5, fontweight="bold", color=TEXTO)
    axA.text(1.0, y + 0.075, rotulo, fontsize=11, fontweight="bold", color=cor, ha="right")
    axA.add_patch(Rectangle((0.0, y), max(0.014, gb / 2.851), 0.05,
                            facecolor=cor, alpha=0.85, linewidth=0))
    axA.text(0.0, y - 0.038, bytes_, fontsize=8, color=SUAVE, family="monospace")
    y -= 0.19
axA.text(0.0, 0.02, "TOTAL  3,9 GB  ·  tudo em bases/ (fora do git e do zip)",
         fontsize=10.5, fontweight="bold", color=NAVY)

# ------------------------------------------------- B) a pegadinha do 20%
card(0.505, 0.575, 0.465, 0.295)
rotulo_painel(0.525, 0.845, "A PEGADINHA DO “20%”",
              "o rótulo está errado: esse link baixa MAIS que o completo")
axB = fig.add_axes([0.565, 0.615, 0.365, 0.185])
barras = [("5%", 2.851, VERDE), ("completo", 79.2, AMBAR), ("“20%”", 139.1, VERM)]
axB.bar([b[0] for b in barras], [b[1] for b in barras],
        color=[b[2] for b in barras], width=0.55)
for i, (_, v, _c) in enumerate(barras):
    axB.text(i, v + 5, f"{v:.1f} GB".replace(".", ","), ha="center",
             fontsize=10, fontweight="bold", color=TEXTO)
axB.set_ylim(0, 175)
axB.set_yticks([])
axB.tick_params(axis="x", labelsize=10, colors=TEXTO, length=0)
for lado in ("top", "right", "left"):
    axB.spines[lado].set_visible(False)
axB.spines["bottom"].set_color("#c9d3de")

# ------------------------------------------------- C) HaGRID: a classe útil
card(0.505, 0.27, 0.465, 0.275)
rotulo_painel(0.525, 0.515, "HaGRID: para o RF2, a classe útil é a pequena",
              "o gargalo não é acertar o gesto — é não disparar em manuseio comum")
axC = fig.add_axes([0.525, 0.295, 0.425, 0.175])
axC.axis("off")
axC.set_xlim(0, 1)
axC.set_ylim(0, 1)
for i, (marca, nome, gb, info, cor) in enumerate([
        ("✓", "no_gesture — mede falso positivo", 0.518, "0,52 GB · ~30 s", VERDE),
        ("✗", "point — o que o PDF sugere", 54.069, "54,07 GB · ~50 min", VERM)]):
    yy = 0.62 - i * 0.45
    axC.text(0.0, yy + 0.28, f"{marca}  {nome}", fontsize=10.5, fontweight="bold", color=TEXTO)
    axC.add_patch(Rectangle((0.0, yy), max(0.01, gb / 54.069 * 0.62), 0.14,
                            facecolor=cor, alpha=0.85, linewidth=0))
    axC.text(1.0, yy + 0.02, info, fontsize=9.5, color=cor, fontweight="bold", ha="right")

# ------------------------------------------------- D) três descobertas
card(0.03, 0.035, 0.94, 0.205)
axD = fig.add_axes([0.03, 0.045, 0.94, 0.185])
axD.axis("off")
axD.set_xlim(0, 1)
axD.set_ylim(0, 1)
axD.text(0.008, 0.93, "TRÊS DESCOBERTAS QUE MUDAM O PLANO", fontsize=13,
         fontweight="bold", color=TEXTO, va="top")

cartoes = [
    ("1", "NÃO É VÍDEO", "7.505 quadros PNG 1280×720,\nnenhum .mp4\n→ montar o vídeo antes", AMBAR),
    ("2", "NÃO É CENITAL", "3 câmeras laterais:\nleft · middle · right\n→ geometria ≠ bancada", AMBAR),
    ("3", "MÃO EM 33%", "HandLandmarker achou mão\nem 5 de 15 quadros\n→ serve p/ calibrar, não validar", AMBAR),
]
x = 0.012
for num, tit, corpo, cor in cartoes:
    axD.add_patch(FancyBboxPatch((x, 0.03), 0.30, 0.66,
                                 boxstyle="round,pad=0.008,rounding_size=0.02",
                                 facecolor=BRANCO, edgecolor=cor, linewidth=1.6,
                                 transform=axD.transAxes))
    axD.text(x + 0.022, 0.53, num, fontsize=19, fontweight="bold", color=cor,
             transform=axD.transAxes, va="center")
    axD.text(x + 0.072, 0.53, tit, fontsize=12, fontweight="bold", color=TEXTO,
             transform=axD.transAxes, va="center")
    axD.text(x + 0.022, 0.27, corpo, fontsize=9.5, color=SUAVE, linespacing=1.7,
             transform=axD.transAxes, va="center")
    x += 0.325

# ------------------------------------------------- rodapé
fig.text(0.03, 0.012,
         "Flat’n’Fold (~2 TB): só por pedido formal, não há download direto.        "
         "HaGRID é CC BY-SA 4.0 (ShareAlike): declare no README.",
         fontsize=9.5, color=SUAVE)


# ------------------------------------------------- conferência automática
def conferir() -> list[str]:
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    largura, altura = fig.canvas.get_width_height()
    problemas = []

    def dentro(bb, cx0, cy0, cx1, cy1, quem):
        if bb.x0 < cx0 - 2 or bb.y0 < cy0 - 2 or bb.x1 > cx1 + 2 or bb.y1 > cy1 + 2:
            problemas.append(f"    [{quem}] {texto[:52]!r}")

    for t in fig.texts:                      # textos soltos: só a figura limita
        texto = t.get_text()
        dentro(t.get_window_extent(r), 0, 0, largura, altura, "figura")
    for ax in (axA, axB, axC, axD):          # textos de eixo: o eixo limita
        limite = ax.get_window_extent(r)
        for t in ax.texts:
            texto = t.get_text()
            dentro(t.get_window_extent(r), limite.x0, limite.y0, limite.x1, limite.y1,
                   "eixo")
    return problemas


if __name__ == "__main__":
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    problemas = conferir()
    fig.savefig(SAIDA, facecolor=BRANCO)
    print(f"imagem: {SAIDA}  ({SAIDA.stat().st_size/1024:.0f} KB)")
    print(f"dimensões: {fig.get_size_inches()[0]*fig.dpi:.0f} x "
          f"{fig.get_size_inches()[1]*fig.dpi:.0f} px")
    if problemas:
        print("ATENÇÃO — texto fora da área:")
        print("\n".join(problemas))
    else:
        print("conferência: nenhum texto saiu da figura nem do seu painel.")
