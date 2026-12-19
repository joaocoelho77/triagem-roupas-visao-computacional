#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Critério 7 — leitura de rede (parte 1/2):
a conferência da embalagem como EMPARELHAMENTO num GRAFO BIPARTIDO.

Ideia da seção 9 do PDF: **contar não prova identidade**. De um lado do grafo
ficam as peças triadas na entrada; do outro, as peças conferidas na embalagem;
uma aresta liga duas que são *a mesma peça*. Fechar o rol = encontrar um
emparelhamento perfeito. Vértice sem par = divergência (RF11).

Quatro casos são gerados, todos com 12 peças na entrada:
  (a) sem divergência      -> emparelhamento perfeito
  (b) 1 peça faltando      -> 11 pares, 1 vértice de entrada sem par
  (c) 1 peça a mais        -> 12 pares, 1 vértice de saída sem par
  (d) 1 peça trocada       -> 11 pares, 1 sem par de cada lado (etiqueta confere,
                              o item é outro) — é o caso que a contagem não pega

TODO O CONTEÚDO DESTE ARQUIVO É SIMULADO. O rol 1001, as peças, as etiquetas e
as medidas em mm são inventados para demonstração. Nenhum nome, nenhum dado de
cliente, nenhum rosto, nenhum telefone, nenhum endereço.

Uso:
    ExecucaoTotal/.venv/bin/python ExecucaoTotal/rede/grafo_bipartido.py
"""
from __future__ import annotations

import json
import os
import random
from pathlib import Path

# Não recriar __pycache__ na pasta de ninguém.
os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")

RAIZ = Path(__file__).resolve().parent
FIGURAS = RAIZ / "figuras"
RESULTADOS = RAIZ / "resultados"
# O cache do matplotlib fica DENTRO do escopo, para não escrever fora dele.
os.environ.setdefault("MPLCONFIGDIR", str(RAIZ / ".mplcache"))
FIGURAS.mkdir(parents=True, exist_ok=True)
RESULTADOS.mkdir(parents=True, exist_ok=True)

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx

# --------------------------------------------------------------------------
# Parâmetros do experimento simulado
# --------------------------------------------------------------------------
SEMENTE = 42
TOLERANCIA_MM = 1.5  # |medida na triagem − medida na embalagem| aceitável
ROTULO_SIMULADO = "dados simulados — rol 1001 (fictício), sem dado de cliente"

VERDE = "#1b7f3b"
VERMELHO = "#b3261e"
CINZA = "#4a4a4a"
FUNDO = "#fbfbf7"

# --------------------------------------------------------------------------
# Dados simulados
# --------------------------------------------------------------------------
# Peças TRIADAS na entrada (o que o módulo de visão conta e mede).
# etiqueta=None significa "etiqueta ilegível na triagem" — a identidade tem de
# ser provada pela impressão digital da peça (tipo + material + cor + medida).
ENTRADA_BASE = [
    dict(id="E-01", tipo="camisa",  material="algodao",   cor="clara",  etiqueta="1001-01", avaria_mm=8.5),
    dict(id="E-02", tipo="camisa",  material="algodao",   cor="escura", etiqueta="1001-02", avaria_mm=0.0),
    dict(id="E-03", tipo="calca",   material="poliester", cor="escura", etiqueta="1001-03", avaria_mm=12.0),
    dict(id="E-04", tipo="camisa",  material="linho",     cor="clara",  etiqueta=None,      avaria_mm=5.5),
    dict(id="E-05", tipo="camisa",  material="algodao",   cor="clara",  etiqueta="1001-05", avaria_mm=3.0),
    dict(id="E-06", tipo="toalha",  material="algodao",   cor="clara",  etiqueta="1001-06", avaria_mm=0.0),
    dict(id="E-07", tipo="calca",   material="algodao",   cor="clara",  etiqueta="1001-07", avaria_mm=6.0),
    dict(id="E-08", tipo="camisa",  material="poliester", cor="escura", etiqueta="1001-08", avaria_mm=2.2),
    dict(id="E-09", tipo="lenco",   material="seda",      cor="clara",  etiqueta="1001-09", avaria_mm=1.0),
    dict(id="E-10", tipo="camisa",  material="algodao",   cor="escura", etiqueta="1001-10", avaria_mm=9.5),
    dict(id="E-11", tipo="calca",   material="poliester", cor="clara",  etiqueta="1001-11", avaria_mm=4.0),
    dict(id="E-12", tipo="toalha",  material="algodao",   cor="escura", etiqueta="1001-12", avaria_mm=0.0),
]

# Peça extra que aparece só na saída no caso (c): não existe na entrada.
EXTRA = dict(id="S-13", tipo="toalha", material="linho", cor="escura",
             etiqueta="1001-13", avaria_mm=0.0)

# Peça que "veste" a etiqueta 1001-05 no caso (d): a etiqueta está certa, a
# peça é outra. É exatamente o que a contagem sozinha não detecta.
TROCADA = dict(id="S-05", tipo="toalha", material="linho", cor="clara",
               etiqueta="1001-05", avaria_mm=0.0)


def _ruido(rng: random.Random, valor: float) -> float:
    """Erro pequeno de medição entre a triagem e a conferência (simulado)."""
    if valor == 0.0:
        return 0.0
    return round(max(0.0, valor + rng.uniform(-0.4, 0.4)), 1)


def _saida_base(rng: random.Random) -> list[dict]:
    """As peças CONFERIDAS na embalagem, espelhando a entrada."""
    saida = []
    for i, e in enumerate(ENTRADA_BASE, start=1):
        saida.append(dict(
            id=f"S-{i:02d}",
            tipo=e["tipo"], material=e["material"], cor=e["cor"],
            etiqueta=e["etiqueta"],
            avaria_mm=_ruido(rng, e["avaria_mm"]),
        ))
    return saida


def montar_casos() -> list[dict]:
    rng = random.Random(SEMENTE)
    base = _saida_base(rng)
    casos = []

    casos.append(dict(
        chave="a", titulo="(a) sem divergência",
        descricao="o rol fecha: toda peça triada foi conferida e é a mesma peça",
        entrada=list(ENTRADA_BASE), saida=list(base),
    ))

    sem07 = [s for s in base if s["id"] != "S-07"]
    casos.append(dict(
        chave="b", titulo="(b) 1 peça faltando",
        descricao="a peça E-07 foi triada mas não chegou à embalagem",
        entrada=list(ENTRADA_BASE), saida=sem07,
    ))

    com_extra = list(base) + [dict(EXTRA)]
    casos.append(dict(
        chave="c", titulo="(c) 1 peça a mais",
        descricao="apareceu na embalagem uma peça que não foi triada",
        entrada=list(ENTRADA_BASE), saida=com_extra,
    ))

    trocada = [dict(TROCADA) if s["id"] == "S-05" else s for s in base]
    casos.append(dict(
        chave="d", titulo="(d) 1 peça trocada",
        descricao="a etiqueta 1001-05 confere, mas o item é outra peça "
                  "(tipo/material/medida não batem)",
        entrada=list(ENTRADA_BASE), saida=trocada,
    ))
    return casos


# --------------------------------------------------------------------------
# O grafo bipartido e o emparelhamento
# --------------------------------------------------------------------------
def compativel(e: dict, s: dict) -> bool:
    """A aresta 'mesma peça' só existe se a impressão digital bater.

    Isso é o coração do critério 7: a etiqueta é uma pista, não uma prova.
    """
    if (e["tipo"], e["material"], e["cor"]) != (s["tipo"], s["material"], s["cor"]):
        return False
    if e["avaria_mm"] is not None and s["avaria_mm"] is not None:
        if abs(e["avaria_mm"] - s["avaria_mm"]) > TOLERANCIA_MM:
            return False
    if e["etiqueta"] and s["etiqueta"] and e["etiqueta"] != s["etiqueta"]:
        return False
    return True


def construir_grafo(entrada: list[dict], saida: list[dict]) -> nx.Graph:
    G = nx.Graph()
    G.add_nodes_from([p["id"] for p in entrada], lado="entrada")
    G.add_nodes_from([p["id"] for p in saida], lado="saida")
    for e in entrada:
        for s in saida:
            if compativel(e, s):
                G.add_edge(e["id"], s["id"], rotulo="mesma peca")
    return G


def emparelhar(G: nx.Graph, entrada: list[dict]):
    """Emparelhamento máximo por dois algoritmos independentes (conferência)."""
    topo = [p["id"] for p in entrada]
    m_max = nx.algorithms.bipartite.maximum_matching(G, top_nodes=topo)
    m_hk = nx.algorithms.bipartite.hopcroft_karp_matching(G, top_nodes=topo)
    return m_max, m_hk


def analisar_divergencias(matching: dict, entrada: list[dict], saida: list[dict]) -> list[dict]:
    """Classifica cada vértice sem par: faltando, a mais ou trocada."""
    por_id = {p["id"]: p for p in list(entrada) + list(saida)}
    sem_par_e = [p["id"] for p in entrada if p["id"] not in matching]
    sem_par_s = [p["id"] for p in saida if p["id"] not in matching]

    divergencias: list[dict] = []
    sobra_s = list(sem_par_s)
    for i in sem_par_e:
        etiq = por_id[i]["etiqueta"]
        par = next((j for j in sobra_s if etiq and por_id[j]["etiqueta"] == etiq), None)
        if par is not None:
            sobra_s.remove(par)
            divergencias.append(dict(
                tipo="trocada", entrada=i, saida=par,
                motivo="a etiqueta confere, mas o item não é a mesma peça "
                       f"({por_id[i]['tipo']}/{por_id[i]['material']} ≠ "
                       f"{por_id[par]['tipo']}/{por_id[par]['material']})",
            ))
        else:
            divergencias.append(dict(
                tipo="faltando", entrada=i, saida=None,
                motivo="peça triada na entrada e ausente na conferência da embalagem",
            ))
    for j in sobra_s:
        divergencias.append(dict(
            tipo="a_mais", entrada=None, saida=j,
            motivo="peça conferida na embalagem que não foi triada na entrada",
        ))
    return divergencias


def avaliar_caso(caso: dict) -> dict:
    entrada, saida = caso["entrada"], caso["saida"]
    G = construir_grafo(entrada, saida)
    m_max, m_hk = emparelhar(G, entrada)
    divergencias = analisar_divergencias(m_max, entrada, saida)

    tamanho = len(m_max) // 2
    perfeito = all(p["id"] in m_max for p in entrada) and all(p["id"] in m_max for p in saida)

    return dict(
        chave=caso["chave"], titulo=caso["titulo"], descricao=caso["descricao"],
        n_entrada=len(entrada), n_saida=len(saida),
        n_arestas=G.number_of_edges(),
        emparelhamento_maximo=tamanho,
        emparelhamento_hopcroft_karp=len(m_hk) // 2,
        algoritmos_concordam=(len(m_hk) // 2) == tamanho,
        fecha_o_rol=perfeito,
        divergencias=divergencias,
        grafo=G, entrada=entrada, saida=saida, matching=m_max,
    )


# --------------------------------------------------------------------------
# Impressão em texto
# --------------------------------------------------------------------------
def imprimir_relatorio(resultados: list[dict]) -> None:
    print("=" * 78)
    print("CRITÉRIO 7 — CONFERÊNCIA COMO GRAFO BIPARTIDO (emparelhamento)")
    print(ROTULO_SIMULADO)
    print(f"semente={SEMENTE}  tolerância de medida={TOLERANCIA_MM} mm  "
          f"peças na entrada={len(ENTRADA_BASE)}")
    print("=" * 78)
    for r in resultados:
        print()
        print(f"CASO {r['titulo']}  —  {r['descricao']}")
        print(f"  vértices: {r['n_entrada']} entrada × {r['n_saida']} saída   "
              f"arestas 'mesma peça': {r['n_arestas']}")
        print(f"  emparelhamento máximo (maximum_matching): {r['emparelhamento_maximo']}")
        print(f"  emparelhamento máximo (hopcroft_karp_matching): "
              f"{r['emparelhamento_hopcroft_karp']}  "
              f"[concordam: {'sim' if r['algoritmos_concordam'] else 'NÃO'}]")
        print(f"  fecha o rol (emparelhamento perfeito)? "
              f"{'SIM' if r['fecha_o_rol'] else 'NÃO'}")
        if not r["divergencias"]:
            print("  divergências (RF11): nenhuma")
        else:
            print(f"  divergências (RF11): {len(r['divergencias'])}")
            for d in r["divergencias"]:
                e = d["entrada"] or "—"
                s = d["saida"] or "—"
                print(f"    - {d['tipo']:8s}  entrada={e:5s} saída={s:5s}  {d['motivo']}")
    print()
    print("-" * 78)
    print("Leitura: o caso (d) é o argumento da disciplina. A contagem fecharia")
    print("12 = 12 e o rol 'estaria certo'; o emparelhamento mostra 11 pares e")
    print("aponta a peça trocada. Contar não prova identidade.")
    print("Nenhuma meta é declarada atingida: são dados SIMULADOS.")


# --------------------------------------------------------------------------
# Desenho (usado aqui e na Figura 4)
# --------------------------------------------------------------------------
def desenhar_bipartido(ax, entrada, saida, matching, titulo, legenda_extra=None,
                       tamanho_fonte=7.0):
    """Desenha o grafo bipartido entrada × saída com o emparelhamento."""
    n = max(len(entrada), len(saida))
    passo = 1.0 / (n + 1)
    pos = {}
    for k, p in enumerate(entrada):
        pos[p["id"]] = (0.0, 1.0 - passo * (k + 1))
    for k, p in enumerate(saida):
        pos[p["id"]] = (1.0, 1.0 - passo * (k + 1))

    casados = set(matching)
    for u, v in matching.items():
        if u > v:  # desenha cada aresta uma vez
            continue
        x = [pos[u][0], pos[v][0]]
        y = [pos[u][1], pos[v][1]]
        ax.plot(x, y, color=VERDE, lw=1.5, zorder=1, alpha=0.85)

    def _estilo(no, x):
        casado = no in casados
        cor_borda = VERDE if casado else VERMELHO
        cor_fundo = "#dff0e2" if casado else "#fbe3e1"
        ax.scatter([x], [pos[no][1]], s=420, facecolor=cor_fundo,
                   edgecolor=cor_borda, linewidth=2.0 if not casado else 1.2, zorder=2)

    for p in entrada:
        _estilo(p["id"], 0.0)
    for p in saida:
        _estilo(p["id"], 1.0)

    por_id = {p["id"]: p for p in list(entrada) + list(saida)}
    for no, (x, y) in pos.items():
        p = por_id[no]
        mm = "—" if p["avaria_mm"] is None else f"{p['avaria_mm']:.1f} mm".replace(".", ",")
        ax.text(x, y, f"{no}\n{p['tipo']} · {mm}", ha="center", va="center",
                fontsize=tamanho_fonte, color=CINZA, zorder=3, linespacing=1.15)

    ax.text(0.0, 1.045, "ENTRADA\n(peças triadas)", ha="center", va="bottom",
            fontsize=tamanho_fonte + 1.5, color="#20303f", fontweight="bold")
    ax.text(1.0, 1.045, "SAÍDA\n(peças conferidas)", ha="center", va="bottom",
            fontsize=tamanho_fonte + 1.5, color="#20303f", fontweight="bold")
    ax.set_title(titulo, fontsize=tamanho_fonte + 2.0, color="#20303f", pad=26)
    ax.set_xlim(-0.22, 1.22)
    ax.set_ylim(-0.16, 1.14)
    ax.axis("off")

    if legenda_extra:
        ax.text(0.5, -0.10, legenda_extra, ha="center", va="center",
                fontsize=tamanho_fonte, color=VERMELHO)


def construir_figura_divergencia(resultados: list[dict]):
    """Monta a figura própria: sem divergência × com troca. Devolve a Figure."""
    por_chave = {r["chave"]: r for r in resultados}
    a, d = por_chave["a"], por_chave["d"]

    fig, eixos = plt.subplots(1, 2, figsize=(13.5, 9.0))
    fig.patch.set_facecolor(FUNDO)

    desenhar_bipartido(
        eixos[0], a["entrada"], a["saida"], a["matching"],
        f"(a) sem divergência — {a['emparelhamento_maximo']} pares, o rol fecha",
        "todos os vértices emparelhados: nenhuma divergência (RF11)",
    )
    desenhar_bipartido(
        eixos[1], d["entrada"], d["saida"], d["matching"],
        f"(d) 1 peça trocada — {d['emparelhamento_maximo']} pares, o rol NÃO fecha",
        "E-05 e S-05 ficam sem par: a etiqueta confere, a peça é outra",
    )

    fig.suptitle("Conferência da embalagem como emparelhamento num grafo bipartido\n"
                 "aresta = “é a mesma peça” · vértice sem par = divergência (RF11)",
                 fontsize=14, color="#20303f")
    fig.text(0.5, 0.015, f"{ROTULO_SIMULADO} · semente {SEMENTE} · "
                         f"tol. de medida {str(TOLERANCIA_MM).replace('.', ',')} mm",
             ha="center", fontsize=9.5, color="#6b6b6b", style="italic")
    fig.tight_layout(rect=(0, 0.045, 1, 0.93))
    return fig


def figura_divergencia(resultados: list[dict]) -> Path:
    """Grava a figura própria do emparelhamento com a divergência destacada."""
    fig = construir_figura_divergencia(resultados)
    destino = FIGURAS / "fig_emparelhamento_divergencia.png"
    fig.savefig(destino, dpi=170, facecolor=FUNDO)
    plt.close(fig)
    return destino


# --------------------------------------------------------------------------
def main() -> int:
    casos = montar_casos()
    resultados = [avaliar_caso(c) for c in casos]
    imprimir_relatorio(resultados)

    # Autoverificação: os números que o relatório cita têm de bater.
    esperado = {"a": (12, True), "b": (11, False), "c": (12, False), "d": (11, False)}
    for r in resultados:
        n, fecha = esperado[r["chave"]]
        assert r["emparelhamento_maximo"] == n, (r["chave"], r["emparelhamento_maximo"], n)
        assert r["fecha_o_rol"] is fecha, (r["chave"], r["fecha_o_rol"], fecha)
        assert r["algoritmos_concordam"], r["chave"]
    print()
    print("autoverificação: OK (tamanhos e fechamento batem com o esperado)")

    caminho_fig = figura_divergencia(resultados)
    print(f"figura gravada: {caminho_fig.relative_to(RAIZ.parent.parent)}")

    saida_json = {
        "rotulo": ROTULO_SIMULADO,
        "semente": SEMENTE,
        "tolerancia_mm": TOLERANCIA_MM,
        "casos": [
            {k: v for k, v in r.items() if k not in ("grafo", "entrada", "saida", "matching")}
            for r in resultados
        ],
    }
    destino_json = RESULTADOS / "grafo_bipartido.json"
    destino_json.write_text(json.dumps(saida_json, ensure_ascii=False, indent=2),
                            encoding="utf-8")
    print(f"resultado gravado: {destino_json.relative_to(RAIZ.parent.parent)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
