#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Verificação das figuras do critério 7 — checagem automática, sem olhar a imagem.

Confere quatro coisas objetivas:
  1. o PNG existe, tem tamanho de arquivo plausível e não é uma tela em branco;
  2. nada encosta na borda do arquivo (sinal de texto cortado);
  3. os rótulos de texto não se sobrepõem dentro do mesmo eixo;
  4. cada figura diz, nela mesma, que os dados são simulados.

Dados SIMULADOS (rol 1001 fictício, cliente pseudônimo CLI-A).

Uso:
    ExecucaoTotal/.venv/bin/python ExecucaoTotal/rede/verificar_figuras.py
"""
from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")

RAIZ = Path(__file__).resolve().parent
os.environ.setdefault("MPLCONFIGDIR", str(RAIZ / ".mplcache"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.text import Text
from PIL import Image

from gerar_figura4 import construir_figura4
from grafo_bipartido import (FUNDO, avaliar_caso, construir_figura_divergencia,
                             montar_casos)
from grafo_temporal import classificar, construir_figura_temporal, PECAS

FIGURAS = RAIZ / "figuras"
MARGEM_MINIMA_PX = 6
TINTA_MINIMA = 0.004  # 0,4 % dos pixels


def _hex_para_rgb(cor: str) -> tuple[int, int, int]:
    cor = cor.lstrip("#")
    return tuple(int(cor[i:i + 2], 16) for i in (0, 2, 4))


def checar_png(caminho: Path) -> list[str]:
    """Devolve a lista de problemas encontrados no arquivo PNG."""
    problemas: list[str] = []
    if not caminho.exists():
        return [f"não existe: {caminho.name}"]
    if caminho.stat().st_size < 20_000:
        problemas.append(f"{caminho.name}: arquivo pequeno demais "
                         f"({caminho.stat().st_size} bytes)")

    with Image.open(caminho) as im:
        im = im.convert("RGB")
        largura, altura = im.size
        arr = np.asarray(im, dtype=np.int16)
    fundo = np.array(_hex_para_rgb(FUNDO), dtype=np.int16)
    # "tinta" = pixel claramente diferente do fundo
    mascara = np.abs(arr - fundo).sum(axis=2) > 30
    tinta = int(mascara.sum())
    if tinta == 0:
        max_x = -1
    else:
        ys, xs = np.nonzero(mascara)
        min_x, max_x = int(xs.min()), int(xs.max())
        min_y, max_y = int(ys.min()), int(ys.max())

    if max_x < 0:
        problemas.append(f"{caminho.name}: imagem em branco (nenhum pixel de tinta)")
        return problemas

    fracao = tinta / (largura * altura)
    if fracao < TINTA_MINIMA:
        problemas.append(f"{caminho.name}: quase vazia ({fracao:.4%} de tinta)")

    margens = {"esquerda": min_x, "topo": min_y,
               "direita": largura - 1 - max_x, "base": altura - 1 - max_y}
    apertadas = {k: v for k, v in margens.items() if v < MARGEM_MINIMA_PX}
    if apertadas:
        problemas.append(f"{caminho.name}: conteúdo encostando na borda "
                         f"{apertadas} — risco de texto cortado")

    print(f"  {caminho.name}: {largura}×{altura} px, "
          f"{caminho.stat().st_size / 1024:.0f} kB, tinta {fracao:.2%}, "
          f"margens {margens}")
    return problemas


def _rotulos_do_eixo(ax) -> list[Text]:
    return [t for t in ax.texts if t.get_text().strip()]


def checar_rotulo_simulado(fig, nome: str) -> list[str]:
    """Regra inviolável: toda figura diz, nela mesma, que os dados são simulados."""
    textos = [t.get_text() for t in fig.texts]
    for ax in fig.axes:
        textos.append(ax.get_title())
        textos.append(ax.get_ylabel())
        textos += [t.get_text() for t in ax.texts]
    if not any("simulad" in t.lower() for t in textos if t):
        return [f"{nome}: a figura não traz o rótulo “dados simulados”"]
    return []


def checar_sobreposicao(fig, nome: str) -> list[str]:
    """Confere se dois rótulos de texto do mesmo eixo se sobrepõem."""
    problemas: list[str] = []
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for i, ax in enumerate(fig.axes):
        caixas = []
        for t in _rotulos_do_eixo(ax):
            try:
                bb = t.get_window_extent(renderer=renderer)
            except Exception:  # pragma: no cover - defensivo
                continue
            caixas.append((t.get_text().replace("\n", " / ")[:28], bb))
        for a in range(len(caixas)):
            for b in range(a + 1, len(caixas)):
                texto_a, bb_a = caixas[a]
                texto_b, bb_b = caixas[b]
                largura_inter = min(bb_a.x1, bb_b.x1) - max(bb_a.x0, bb_b.x0)
                altura_inter = min(bb_a.y1, bb_b.y1) - max(bb_a.y0, bb_b.y0)
                if largura_inter > 2 and altura_inter > 2:
                    problemas.append(
                        f"{nome}: rótulos sobrepostos no eixo {i}: "
                        f"“{texto_a}” × “{texto_b}” "
                        f"({largura_inter:.0f}×{altura_inter:.0f} px)")
    return problemas


def main() -> int:
    print("=" * 78)
    print("VERIFICAÇÃO DAS FIGURAS — critério 7 (dados SIMULADOS)")
    print("=" * 78)

    problemas: list[str] = []

    print("\n1) arquivos PNG")
    for nome in ("fig4_duas_leituras_de_rede.png",
                 "fig_emparelhamento_divergencia.png",
                 "fig_temporal_avarias.png"):
        problemas += checar_png(FIGURAS / nome)

    print("\n2) sobreposição de rótulos + rótulo “dados simulados”")
    caso_a = next(c for c in montar_casos() if c["chave"] == "a")
    caso_d = next(c for c in montar_casos() if c["chave"] == "d")
    resultados = [avaliar_caso(caso_a), avaliar_caso(caso_d)]

    fig = construir_figura_divergencia(resultados)
    problemas += checar_sobreposicao(fig, "fig_emparelhamento_divergencia.png")
    problemas += checar_rotulo_simulado(fig, "fig_emparelhamento_divergencia.png")
    plt.close(fig)

    avaliadas = [classificar(p) for p in PECAS]
    fig = construir_figura_temporal(avaliadas)
    problemas += checar_sobreposicao(fig, "fig_temporal_avarias.png")
    problemas += checar_rotulo_simulado(fig, "fig_temporal_avarias.png")
    plt.close(fig)

    fig4, _ = construir_figura4()
    problemas += checar_sobreposicao(fig4, "fig4_duas_leituras_de_rede.png")
    problemas += checar_rotulo_simulado(fig4, "fig4_duas_leituras_de_rede.png")
    plt.close(fig4)

    print("\n" + "-" * 78)
    if problemas:
        print(f"PROBLEMAS: {len(problemas)}")
        for p in problemas:
            print(f"  - {p}")
        return 1
    print("OK: 3 PNG presentes, sem texto cortado na borda, sem rótulo sobreposto")
    print("    e todos rotulados como DADOS SIMULADOS.")
    print("Lembrete: são figuras de DADOS SIMULADOS; nenhuma meta é declarada atingida.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
