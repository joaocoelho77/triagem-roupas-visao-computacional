#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Figura 4 do PDF — "Duas leituras de rede".

Esquerda: a conferência da embalagem como emparelhamento num grafo bipartido.
Direita:  o histórico por peça como grafo temporal.

A figura é montada a partir dos mesmos módulos que produzem os números
(`grafo_bipartido.py` e `grafo_temporal.py`), para que desenho e resultado não
divirjam. Dados SIMULADOS — está escrito na própria figura.

Uso:
    ExecucaoTotal/.venv/bin/python ExecucaoTotal/rede/gerar_figura4.py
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

from grafo_bipartido import (FIGURAS, ROTULO_SIMULADO, SEMENTE, TOLERANCIA_MM,
                             avaliar_caso, desenhar_bipartido, montar_casos)
from grafo_temporal import desenhar_temporal

FUNDO = "#fbfbf7"


def construir_figura4():
    """Monta a Figura 4 e devolve (Figure, resultado do caso (a))."""
    caso_a = next(c for c in montar_casos() if c["chave"] == "a")
    r = avaliar_caso(caso_a)

    fig, eixos = plt.subplots(1, 2, figsize=(15.0, 9.0))
    fig.patch.set_facecolor(FUNDO)

    desenhar_bipartido(
        eixos[0], r["entrada"], r["saida"], r["matching"],
        f"Conferência = emparelhamento\n{r['emparelhamento_maximo']} pares, o rol fecha",
        "aresta = “é a mesma peça” · vértice sem par = divergência (RF11)",
        tamanho_fonte=6.8,
    )
    desenhar_temporal(
        eixos[1],
        "Histórico por peça = grafo temporal\n(o tempo está nas arestas)",
        tamanho_fonte=7.5,
    )

    fig.suptitle("Figura 4 — Duas leituras de rede: a conferência (bipartido) e o histórico (temporal)",
                 fontsize=14, color="#20303f")
    fig.text(0.5, 0.012,
             f"{ROTULO_SIMULADO} · semente {SEMENTE} · "
             f"tolerância de medida {str(TOLERANCIA_MM).replace('.', ',')} mm · "
             "esquema com valores ilustrativos",
             ha="center", fontsize=9.5, color="#6b6b6b", style="italic")
    fig.tight_layout(rect=(0, 0.04, 1, 0.92))
    return fig, r


def main() -> int:
    fig, r = construir_figura4()

    destino = FIGURAS / "fig4_duas_leituras_de_rede.png"
    fig.savefig(destino, dpi=170, facecolor=FUNDO)
    plt.close(fig)
    print(f"Figura 4 gravada: {destino.relative_to(RAIZ.parent.parent)}")
    print(f"  painel esquerdo: emparelhamento máximo = {r['emparelhamento_maximo']} "
          f"de {r['n_entrada']} (fecha o rol: {'sim' if r['fecha_o_rol'] else 'não'})")
    print("  painel direito:  esquema do grafo temporal (4 das 9 peças)")
    print(f"  {ROTULO_SIMULADO}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
