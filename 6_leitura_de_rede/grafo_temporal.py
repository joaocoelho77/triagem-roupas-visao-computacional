#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Critério 7 — leitura de rede (parte 2/2):
o histórico por peça como GRAFO TEMPORAL.

Ideia da seção 9 do PDF: **cliente (pseudônimo) — rol — peça — avaria**, com o
tempo nas arestas. Quando existe a reidentificação da peça entre duas visitas,
a aresta "mesma peça?" permite comparar *a mesma avaria em duas datas* e separar
**desgaste natural de uso** de **dano no processo**.

Duas visitas do mesmo rol são simuladas (14 dias de intervalo). A regra de
triagem usada aqui é SIMULADA e precisa ser calibrada no conjunto próprio antes
de qualquer uso real — ela não é resultado de campo.

TODO O CONTEÚDO DESTE ARQUIVO É SIMULADO. O cliente é um PSEUDÔNIMO (CLI-A), o
rol é um código numérico, as peças e as medidas em mm são inventadas. Nenhum
nome, nenhum telefone, nenhum endereço, nenhum rosto.

Uso:
    ExecucaoTotal/.venv/bin/python ExecucaoTotal/rede/grafo_temporal.py
"""
from __future__ import annotations

import json
import os
from datetime import date
from pathlib import Path

os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")

RAIZ = Path(__file__).resolve().parent
FIGURAS = RAIZ / "figuras"
RESULTADOS = RAIZ / "resultados"
os.environ.setdefault("MPLCONFIGDIR", str(RAIZ / ".mplcache"))
FIGURAS.mkdir(parents=True, exist_ok=True)
RESULTADOS.mkdir(parents=True, exist_ok=True)

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx

# --------------------------------------------------------------------------
# Parâmetros (SIMULADOS)
# --------------------------------------------------------------------------
ROTULO_SIMULADO = "dados simulados — cliente pseudônimo CLI-A, rol 1001 (fictício)"

CLIENTE = "CLI-A"          # pseudônimo: nunca o nome de uma pessoa
ROL = "1001"               # só código numérico
VISITA_1 = date(2026, 10, 2)
VISITA_2 = date(2026, 10, 16)
DIAS = (VISITA_2 - VISITA_1).days

# Regra de triagem SIMULADA (limiares a calibrar com o conjunto próprio):
LIMIAR_SALTO_MM = 2.0          # salto >= 2,0 mm entre visitas = dano no processo
LIMIAR_ESTAVEL_MM = 0.5        # variação < 0,5 mm = sem alteração relevante
TAXA_REFERENCIA_MM_DIA = 0.25  # taxa esperada de desgaste de uso (mm/dia)

CORES = {
    "dano_no_processo": "#b3261e",
    "desgaste_de_uso": "#c77700",
    "sem_alteracao": "#1b7f3b",
    "nao_comparavel": "#6b6b6b",
}
NOMES = {
    "dano_no_processo": "dano no processo",
    "desgaste_de_uso": "desgaste de uso",
    "sem_alteracao": "sem alteração",
    "nao_comparavel": "não comparável",
}
FUNDO = "#fbfbf7"
CINZA = "#4a4a4a"

# --------------------------------------------------------------------------
# Dados simulados: as peças do rol 1001 nas duas visitas
# --------------------------------------------------------------------------
PECAS = [
    dict(id="P01", tipo="camisa", local="manga esquerda", v1=8.0,  v2=9.2,  reidentificada=True,  confianca=0.91),
    dict(id="P02", tipo="camisa", local="barra",          v1=5.5,  v2=5.6,  reidentificada=True,  confianca=0.88),
    dict(id="P03", tipo="calca",  local="joelho direito", v1=3.0,  v2=6.4,  reidentificada=True,  confianca=0.84),
    dict(id="P04", tipo="toalha", local="canto",          v1=0.0,  v2=4.5,  reidentificada=True,  confianca=0.79),
    dict(id="P05", tipo="calca",  local="gancho",         v1=12.0, v2=13.1, reidentificada=True,  confianca=0.93),
    dict(id="P06", tipo="camisa", local="gola",           v1=2.2,  v2=2.4,  reidentificada=True,  confianca=0.86),
    dict(id="P07", tipo="lenco",  local="borda",          v1=7.5,  v2=11.8, reidentificada=True,  confianca=0.81),
    dict(id="P08", tipo="toalha", local="canto",          v1=1.0,  v2=1.2,  reidentificada=True,  confianca=0.90),
    dict(id="P09", tipo="camisa", local="costas",         v1=4.0,  v2=None, reidentificada=False, confianca=0.41),
]


def classificar(p: dict) -> dict:
    """Separa desgaste natural de dano no processo (regra SIMULADA)."""
    if not p["reidentificada"] or p["v2"] is None:
        return dict(p, delta_mm=None, taxa_mm_dia=None,
                    classificacao="nao_comparavel",
                    motivo="a peça não foi reidentificada entre as visitas: "
                           "sem par, não há como comparar")
    delta = round(p["v2"] - p["v1"], 1)
    taxa = round(delta / DIAS, 3)
    if p["v1"] == 0.0 and p["v2"] > 0.0:
        classe, motivo = "dano_no_processo", "avaria que não existia na 1ª visita"
    elif delta >= LIMIAR_SALTO_MM:
        classe, motivo = "dano_no_processo", f"salto de {delta:+.1f} mm em {DIAS} dias"
    elif abs(delta) < LIMIAR_ESTAVEL_MM:
        classe, motivo = "sem_alteracao", "medida estável entre as visitas"
    else:
        classe, motivo = "desgaste_de_uso", f"crescimento lento ({taxa:.3f} mm/dia)"
    return dict(p, delta_mm=delta, taxa_mm_dia=taxa, classificacao=classe, motivo=motivo)


# --------------------------------------------------------------------------
# O grafo temporal
# --------------------------------------------------------------------------
def construir_grafo() -> nx.DiGraph:
    """cliente — rol — peça — avaria, com o tempo nas arestas."""
    G = nx.DiGraph()
    G.add_node(f"cli:{CLIENTE}", tipo_no="cliente", rotulo=f"cliente {CLIENTE}")
    for v, d in ((1, VISITA_1), (2, VISITA_2)):
        G.add_node(f"rol:{ROL}@v{v}", tipo_no="rol", rotulo=f"rol {ROL}", visita=v, data=d)

    for p in PECAS:
        for v, medida in ((1, p["v1"]), (2, p["v2"])):
            no_peca = f"peca:{ROL}-{p['id']}@v{v}"
            G.add_node(no_peca, tipo_no="peca", rotulo=p["id"], visita=v, tipo_peca=p["tipo"])
            G.add_edge(f"rol:{ROL}@v{v}", no_peca, tipo="contem", t=(VISITA_1 if v == 1 else VISITA_2))
            if medida and medida > 0:
                no_av = f"av:{ROL}-{p['id']}@v{v}"
                G.add_node(no_av, tipo_no="avaria", rotulo=f"{medida:.1f} mm",
                           visita=v, medida_mm=medida, local=p["local"])
                G.add_edge(no_peca, no_av, tipo="avaria",
                           t=(VISITA_1 if v == 1 else VISITA_2), medida_mm=medida)

    for v in (1, 2):
        G.add_edge(f"cli:{CLIENTE}", f"rol:{ROL}@v{v}", tipo="visita",
                   t=(VISITA_1 if v == 1 else VISITA_2))

    # A aresta que só existe na fase 2 da chamada: "esta peça é a mesma de antes?"
    for p in PECAS:
        if p["reidentificada"]:
            G.add_edge(f"peca:{ROL}-{p['id']}@v1", f"peca:{ROL}-{p['id']}@v2",
                       tipo="mesma_peca", confianca=p["confianca"],
                       t=VISITA_2, dias=DIAS)
    return G


# --------------------------------------------------------------------------
# Relatório em texto
# --------------------------------------------------------------------------
def imprimir_relatorio(G: nx.DiGraph, avaliadas: list[dict]) -> None:
    print("=" * 78)
    print("CRITÉRIO 7 — HISTÓRICO POR PEÇA COMO GRAFO TEMPORAL")
    print(ROTULO_SIMULADO)
    print(f"cliente={CLIENTE} (pseudônimo)  rol={ROL}  "
          f"visitas: {VISITA_1.isoformat()} e {VISITA_2.isoformat()} ({DIAS} dias)")
    print(f"limiar de salto={LIMIAR_SALTO_MM} mm  limiar de estabilidade="
          f"{LIMIAR_ESTAVEL_MM} mm  taxa de referência={TAXA_REFERENCIA_MM_DIA} mm/dia")
    print("=" * 78)
    print()
    print(f"grafo: {G.number_of_nodes()} vértices e {G.number_of_edges()} arestas")
    por_tipo = {}
    for _, d in G.nodes(data=True):
        por_tipo[d["tipo_no"]] = por_tipo.get(d["tipo_no"], 0) + 1
    print("  vértices por tipo: " + ", ".join(f"{k}={v}" for k, v in sorted(por_tipo.items())))
    arestas_tipo = {}
    for _, _, d in G.edges(data=True):
        arestas_tipo[d["tipo"]] = arestas_tipo.get(d["tipo"], 0) + 1
    print("  arestas por tipo:  " + ", ".join(f"{k}={v}" for k, v in sorted(arestas_tipo.items())))
    print()
    print("A MESMA AVARIA EM DUAS DATAS")
    print(f"{'peça':5s} {'local':16s} {'1ª visita':>10s} {'2ª visita':>10s} "
          f"{'Δ':>7s} {'mm/dia':>8s}  classificação")
    print("-" * 78)
    for a in avaliadas:
        v2 = "—" if a["v2"] is None else f"{a['v2']:.1f} mm"
        delta = "—" if a["delta_mm"] is None else f"{a['delta_mm']:+.1f}"
        taxa = "—" if a["taxa_mm_dia"] is None else f"{a['taxa_mm_dia']:.3f}"
        print(f"{a['id']:5s} {a['local']:16s} {a['v1']:>7.1f} mm {v2:>10s} "
              f"{delta:>7s} {taxa:>8s}  {NOMES[a['classificacao']]}")
    print("-" * 78)
    contagem = {}
    for a in avaliadas:
        contagem[a["classificacao"]] = contagem.get(a["classificacao"], 0) + 1
    for k in ("dano_no_processo", "desgaste_de_uso", "sem_alteracao", "nao_comparavel"):
        if contagem.get(k):
            print(f"  {NOMES[k]:20s} {contagem[k]}")
    print()
    for a in avaliadas:
        print(f"  {a['id']}: {NOMES[a['classificacao']]} — {a['motivo']}")
    print()
    print("-" * 78)
    print("Leitura: o grafo temporal separa o que a foto de um dia só não separa.")
    print("A avaria que salta (ou nasce) entre as visitas aponta para o processo;")
    print("a que cresce devagar aponta para o uso. A peça não reidentificada (P09)")
    print("fica fora da comparação — é uma limitação declarada, não um acerto.")
    print("Limiar SIMULADO: precisa ser calibrado no conjunto próprio. Nenhuma meta")
    print("é declarada atingida.")


# --------------------------------------------------------------------------
# Desenho
# --------------------------------------------------------------------------
PECAS_FIGURA = ["P01", "P03", "P04", "P07"]


def desenhar_temporal(ax, titulo="Histórico por peça como grafo temporal",
                      tamanho_fonte=7.5, mostrar_rotulo_tempo=True):
    """Esquema do grafo temporal (usado aqui e na Figura 4)."""
    G = construir_grafo()
    pos, nos = {}, {}
    pos[f"cli:{CLIENTE}"] = (0.02, 0.50)
    pos[f"rol:{ROL}@v1"] = (0.26, 0.80)
    pos[f"rol:{ROL}@v2"] = (0.26, 0.20)

    n = len(PECAS_FIGURA)
    ys1 = [0.95 - i * (0.42 / max(n - 1, 1)) for i in range(n)]
    ys2 = [0.45 - i * (0.42 / max(n - 1, 1)) for i in range(n)]
    for i, pid in enumerate(PECAS_FIGURA):
        pos[f"peca:{ROL}-{pid}@v1"] = (0.60, ys1[i])
        pos[f"peca:{ROL}-{pid}@v2"] = (0.60, ys2[i])
        pos[f"av:{ROL}-{pid}@v1"] = (0.94, ys1[i])
        pos[f"av:{ROL}-{pid}@v2"] = (0.94, ys2[i])

    # Só posiciona nós que existem de fato (a peça sem avaria não tem nó de avaria).
    pos = {k: v for k, v in pos.items() if k in G}

    def _cor(no):
        t = G.nodes[no]["tipo_no"]
        return {"cliente": "#20303f", "rol": "#3d6ea8", "peca": "#1b7f3b",
                "avaria": "#b3261e"}[t]

    # arestas de conteúdo / avaria
    for u, v, d in G.edges(data=True):
        if u not in pos or v not in pos:
            continue
        if d["tipo"] == "mesma_peca":
            continue
        ax.annotate("", xy=pos[v], xytext=pos[u],
                    arrowprops=dict(arrowstyle="-|>", color="#9aa4ad", lw=1.1,
                                    shrinkA=6, shrinkB=6))

    # arestas "mesma peça?" (reidentificação entre visitas)
    for u, v, d in G.edges(data=True):
        if d["tipo"] != "mesma_peca" or u not in pos:
            continue
        ax.annotate("", xy=pos[v], xytext=pos[u],
                    arrowprops=dict(arrowstyle="-|>", color="#7b3fb5", lw=1.2,
                                    linestyle=(0, (4, 3)), shrinkA=6, shrinkB=6))

    for no, (x, y) in pos.items():
        meta = G.nodes[no]
        ax.scatter([x], [y], s=190, facecolor="white", edgecolor=_cor(no),
                   linewidth=1.6, zorder=3)
        rotulo = meta["rotulo"]
        if meta["tipo_no"] == "avaria":
            rotulo = rotulo.replace(".", ",")
        ax.text(x, y, rotulo, ha="center", va="center", fontsize=tamanho_fonte - 0.5,
                color=CINZA, zorder=4)
        if meta["tipo_no"] == "peca":
            ax.text(x - 0.075, y, meta["tipo_peca"], ha="right", va="center",
                    fontsize=tamanho_fonte - 1.5, color="#7a7a7a", zorder=4)

    if mostrar_rotulo_tempo:
        ax.text(0.13, 0.86, VISITA_1.strftime("%d/%m"), fontsize=tamanho_fonte,
                color="#3d6ea8", fontweight="bold")
        ax.text(0.13, 0.14, VISITA_2.strftime("%d/%m"), fontsize=tamanho_fonte,
                color="#3d6ea8", fontweight="bold")

    ax.text(0.44, 0.50, "aresta “mesma peça?” (reidentificação, fase 2)",
            ha="center", va="center", fontsize=tamanho_fonte - 1.5,
            color="#7b3fb5", style="italic")

    ax.set_title(titulo, fontsize=tamanho_fonte + 2.0, color="#20303f", pad=16)
    ax.set_xlim(-0.05, 1.05)
    ax.set_ylim(-0.14, 1.10)
    ax.axis("off")


def construir_figura_temporal(avaliadas: list[dict]):
    """Monta a figura do grafo temporal + comparação das avarias. Devolve a Figure."""
    fig, eixos = plt.subplots(1, 2, figsize=(14.0, 7.6))
    fig.patch.set_facecolor(FUNDO)

    desenhar_temporal(eixos[0],
                      "Esquema do grafo temporal (4 das 9 peças, para leitura)")
    eixos[0].text(0.5, -0.09, "cliente pseudônimo → rol → peça → avaria, com o tempo nas arestas",
                  ha="center", va="center", fontsize=8, color="#6b6b6b", style="italic")

    # Painel 2: a mesma avaria em duas datas
    ax = eixos[1]
    ax.set_facecolor(FUNDO)
    comparaveis = [a for a in avaliadas if a["classificacao"] != "nao_comparavel"]
    x = list(range(len(comparaveis)))
    largura = 0.38
    ax.bar([i - largura / 2 for i in x], [a["v1"] for a in comparaveis], largura,
           label=f"1ª visita ({VISITA_1.strftime('%d/%m')})", color="#9dc3e6",
           edgecolor="#3d6ea8", linewidth=0.8)
    ax.bar([i + largura / 2 for i in x], [a["v2"] for a in comparaveis], largura,
           label=f"2ª visita ({VISITA_2.strftime('%d/%m')})",
           color=[CORES[a["classificacao"]] for a in comparaveis],
           edgecolor="#333333", linewidth=0.8)
    for i, a in zip(x, comparaveis):
        ax.text(i, max(a["v1"], a["v2"]) + 0.45,
                NOMES[a["classificacao"]].replace(" ", "\n"),
                ha="center", va="bottom", fontsize=7.5,
                color=CORES[a["classificacao"]])
    ax.set_xticks(x)
    ax.set_xticklabels([f"{a['id']}\n{a['local']}" for a in comparaveis], fontsize=8)
    ax.set_ylabel("maior medida da avaria (mm)", fontsize=9.5, color=CINZA)
    ax.set_ylim(0, max(a["v2"] for a in comparaveis) * 1.30)
    ax.set_title("A mesma avaria em duas datas — o que muda e por quê",
                 fontsize=11.5, color="#20303f", pad=12)
    ax.legend(fontsize=8.5, frameon=False, loc="upper left")
    ax.grid(axis="y", color="#dddddd", linewidth=0.7)
    ax.set_axisbelow(True)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)

    nao_comp = [a for a in avaliadas if a["classificacao"] == "nao_comparavel"]
    if nao_comp:
        ax.text(0.99, 0.62,
                "fora do gráfico: " + ", ".join(f"{a['id']} (não reidentificada)" for a in nao_comp),
                transform=ax.transAxes, ha="right", va="center", fontsize=8,
                color=CORES["nao_comparavel"], style="italic")

    fig.suptitle("Histórico por peça como grafo temporal — separar desgaste de uso de dano no processo",
                 fontsize=13.5, color="#20303f")
    fig.text(0.5, 0.015,
             f"{ROTULO_SIMULADO} · regra de triagem simulada (salto ≥ "
             f"{str(LIMIAR_SALTO_MM).replace('.', ',')} mm = dano no processo); "
             f"limiares a calibrar no conjunto próprio",
             ha="center", fontsize=9, color="#6b6b6b", style="italic")
    fig.tight_layout(rect=(0, 0.05, 1, 0.92))
    return fig


def figura_temporal(avaliadas: list[dict]) -> Path:
    """Grava a figura do grafo temporal."""
    fig = construir_figura_temporal(avaliadas)
    destino = FIGURAS / "fig_temporal_avarias.png"
    fig.savefig(destino, dpi=170, facecolor=FUNDO)
    plt.close(fig)
    return destino


# --------------------------------------------------------------------------
def main() -> int:
    G = construir_grafo()
    avaliadas = [classificar(p) for p in PECAS]
    imprimir_relatorio(G, avaliadas)

    assert G.number_of_nodes() > 0 and G.number_of_edges() > 0
    assert sum(1 for a in avaliadas if a["classificacao"] == "dano_no_processo") == 3
    assert sum(1 for a in avaliadas if a["classificacao"] == "desgaste_de_uso") == 2
    assert sum(1 for a in avaliadas if a["classificacao"] == "sem_alteracao") == 3
    assert sum(1 for a in avaliadas if a["classificacao"] == "nao_comparavel") == 1
    print()
    print("autoverificação: OK (contagens por classe batem com o esperado)")

    caminho = figura_temporal(avaliadas)
    print(f"figura gravada: {caminho.relative_to(RAIZ.parent.parent)}")

    destino_json = RESULTADOS / "grafo_temporal.json"
    destino_json.write_text(json.dumps({
        "rotulo": ROTULO_SIMULADO,
        "cliente_pseudonimo": CLIENTE,
        "rol": ROL,
        "visita_1": VISITA_1.isoformat(),
        "visita_2": VISITA_2.isoformat(),
        "dias": DIAS,
        "limiares_simulados": {
            "salto_mm": LIMIAR_SALTO_MM,
            "estavel_mm": LIMIAR_ESTAVEL_MM,
            "taxa_referencia_mm_dia": TAXA_REFERENCIA_MM_DIA,
        },
        "grafo": {
            "vertices": G.number_of_nodes(),
            "arestas": G.number_of_edges(),
        },
        "pecas": avaliadas,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"resultado gravado: {destino_json.relative_to(RAIZ.parent.parent)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
