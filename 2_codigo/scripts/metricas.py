#!/usr/bin/env python3
"""
Métricas honestas da Frente A — definição, número, amostra e intervalo.

O critério 3 (20 pontos) exige "definição, número, intervalo, erros lidos e
explicados", e o PDF avisa: *"com 30 a 45 peças e 15 gestos, um único erro move a
métrica em vários pontos percentuais; reportem o número absoluto e o intervalo e
não declarem a meta atingida quando o intervalo não a sustenta."*

Implementa exatamente as definições da seção 8 do PDF:

  * erro de contagem   = Σ|contadas − verdade| ÷ Σ verdade   (reporta o absoluto)
  * gestos capturados  = recall com início dentro de ±0,5 s e na peça certa
  * falsos positivos   = detecções sem gesto anotado ÷ total de detecções
                         (+ falsos positivos por minuto nos trechos sem gesto)
  * erro da medida     = |medida − régua| ÷ régua (comprimento e largura)
                         média, P95 e fração dentro de 10%

Uso:

    python scripts/metricas.py --saida saidas/rol_1001.json \
        --anotacao conjunto_proprio/rol_1001/anotacao.json

    # todos os pares saidas/rol_<cod>.json + conjunto_proprio/rol_<cod>/anotacao.json
    python scripts/metricas.py --pasta .

    # gravar o relatório em Markdown (o que vai para o relatório PDF)
    python scripts/metricas.py --pasta . --markdown saidas/metricas.md
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

TOLERANCIA_GESTO_S = 0.5
ALVO_ERRO_MEDIDA = 0.10


# --------------------------------------------------------------------- estatística
def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float, float]:
    """Proporção e intervalo de confiança de 95% (Wilson) — o PDF pede o intervalo."""
    if n <= 0:
        return 0.0, 0.0, 0.0
    p = k / n
    d = 1.0 + z * z / n
    centro = (p + z * z / (2 * n)) / d
    margem = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0.0, centro - margem), min(1.0, centro + margem)


def p95(valores: list[float]) -> float | None:
    if not valores:
        return None
    ordenados = sorted(valores)
    i = min(len(ordenados) - 1, math.ceil(0.95 * len(ordenados)) - 1)
    return ordenados[i]


def _media(valores: list[float]) -> float | None:
    return sum(valores) / len(valores) if valores else None


# --------------------------------------------------------------------- extratores
def _avarias(pecas: list[dict], origem: str) -> list[dict]:
    saida = []
    for p in pecas:
        for a in p.get("avarias", []):
            g = a.get("gesto") or {}
            saida.append({
                "id_peca": p.get("id_peca"),
                "id_avaria": a.get("id_avaria"),
                "t_inicio_s": g.get("t_inicio_s"),
                "t_fim_s": g.get("t_fim_s"),
                "medida": a.get("medida") if origem == "saida" else None,
                "medida_regua_mm": a.get("medida_regua_mm") if origem == "anotacao" else None,
            })
    return saida


def _comprimento_largura(medida: dict | None) -> tuple[float | None, float | None]:
    if not medida:
        return None, None
    c = medida.get("comprimento_mm", medida.get("comprimento_mm_regua"))
    l = medida.get("largura_mm", medida.get("largura_mm_regua"))
    return (None if c is None else float(c)), (None if l is None else float(l))


# ----------------------------------------------------------------------- métricas
def erro_contagem(saida: dict, anotacao: dict) -> dict | None:
    """Σ|contadas − verdade| ÷ Σ verdade, com o número absoluto de erros."""
    verdade = (anotacao.get("rol") or {}).get("contagem_declarada")
    if verdade is None:
        return None
    contadas = int(saida["contagem"]["pecas_confirmadas"])
    absoluto = abs(contadas - verdade)
    return {
        "verdade": int(verdade),
        "contadas": contadas,
        "erro_absoluto": absoluto,
        "erro_relativo": (absoluto / verdade) if verdade else 0.0,
        "rol_exato": absoluto == 0,
    }


def recall_gestos(saida: dict, anotacao: dict, tol: float = TOLERANCIA_GESTO_S) -> dict:
    """Gestos anotados capturados (início ±tol e na peça certa) ÷ gestos anotados."""
    anotadas = _avarias(anotacao.get("pecas", []), "anotacao")
    anotadas = [a for a in anotadas if a["t_inicio_s"] is not None]
    detectadas = _avarias(saida.get("pecas", []), "saida")
    detectadas = [d for d in detectadas if d["t_inicio_s"] is not None]

    detalhes, casadas = [], 0
    for a in anotadas:
        ok = any(
            d["id_peca"] == a["id_peca"]
            and abs(float(d["t_inicio_s"]) - float(a["t_inicio_s"])) <= tol
            for d in detectadas
        )
        casadas += int(ok)
        detalhes.append({"id_avaria": a["id_avaria"], "capturada": bool(ok)})
    p, lo, hi = wilson(casadas, len(anotadas))
    return {"anotadas": len(anotadas), "capturadas": casadas,
            "recall": p, "ic95": [lo, hi], "detalhes": detalhes}


def falsos_positivos(saida: dict, anotacao: dict, tol: float = TOLERANCIA_GESTO_S) -> dict:
    """Detecções sem gesto anotado ÷ total de detecções; e falsos positivos por minuto."""
    anotadas = [a for a in _avarias(anotacao.get("pecas", []), "anotacao")
                if a["t_inicio_s"] is not None]
    detectadas = [d for d in _avarias(saida.get("pecas", []), "saida")
                  if d["t_inicio_s"] is not None]

    fp = []
    for d in detectadas:
        casada = any(
            d["id_peca"] == a["id_peca"]
            and abs(float(d["t_inicio_s"]) - float(a["t_inicio_s"])) <= tol
            for a in anotadas
        )
        if not casada:
            fp.append(d)

    p, lo, hi = wilson(len(fp), len(detectadas))  # 1 − precisão

    por_minuto = None
    trecho = anotacao.get("anotacao_sem_gesto") or {}
    t_ini, t_fim, dur_min = trecho.get("t_inicio_s"), trecho.get("t_fim_s"), trecho.get("duracao_min")
    if t_ini is not None and t_fim is not None:
        dentro = [d for d in detectadas if float(t_ini) <= float(d["t_inicio_s"]) <= float(t_fim)]
        if dur_min is None:
            dur_min = max((float(t_fim) - float(t_ini)) / 60.0, 1e-9)
        por_minuto = len(dentro) / float(dur_min) if dur_min else None
        por_minuto = {"detectadas_no_trecho": len(dentro), "duracao_min": float(dur_min),
                      "fp_por_minuto": por_minuto}

    return {"detectadas": len(detectadas), "falsos_positivos": len(fp),
            "taxa_fp": p, "ic95": [lo, hi], "sem_gesto": por_minuto}


def _pares_de_medida(saida: dict, anotacao: dict) -> list[dict]:
    """Pareia a medida do módulo com a medida de régua da anotação, por id_avaria."""
    regua: dict[str, dict] = {}
    for p in anotacao.get("pecas", []):
        for a in p.get("avarias", []):
            if a.get("medida_regua_mm"):
                regua[a["id_avaria"]] = a["medida_regua_mm"]
    for m in anotacao.get("avarias_medidas_com_gabarito", []) or []:
        regua.setdefault(m.get("id_avaria"), {
            "comprimento_mm": m.get("comprimento_mm_regua"),
            "largura_mm": m.get("largura_mm_regua"),
        })
    pares = []
    for p in saida.get("pecas", []):
        for a in p.get("avarias", []):
            r = regua.get(a.get("id_avaria"))
            if not r or not a.get("medida"):
                continue
            pares.append({"id_avaria": a["id_avaria"], "medida": a["medida"], "regua": r})
    return pares


def erro_medida(saida: dict, anotacao: dict) -> dict:
    """|medida − régua| ÷ régua, para comprimento e largura: média, P95 e fração ≤ 10%."""
    pares = _pares_de_medida(saida, anotacao)
    erros_c, erros_l = [], []
    detalhes = []
    for par in pares:
        c_mod, l_mod = _comprimento_largura(par["medida"])
        c_reg, l_reg = _comprimento_largura(par["regua"])
        d: dict = {"id_avaria": par["id_avaria"]}
        if c_mod is not None and c_reg:
            d["erro_comprimento"] = abs(c_mod - c_reg) / c_reg
            erros_c.append(d["erro_comprimento"])
        if l_mod is not None and l_reg:
            d["erro_largura"] = abs(l_mod - l_reg) / l_reg
            erros_l.append(d["erro_largura"])
        d["confiavel"] = par["medida"].get("confiavel")
        d["erro_reprojecao_mm"] = par["medida"].get("erro_reprojecao_mm")
        detalhes.append(d)

    def _resumo(erros: list[float]) -> dict:
        return {
            "n": len(erros),
            "media": _media(erros),
            "p95": p95(erros),
            "fracao_dentro_de_10pct": (
                sum(1 for e in erros if e <= ALVO_ERRO_MEDIDA) / len(erros) if erros else None
            ),
        }

    return {"pares": len(pares), "comprimento": _resumo(erros_c),
            "largura": _resumo(erros_l), "detalhes": detalhes}


def avaliar(saida: dict, anotacao: dict) -> dict:
    return {
        "rol": saida.get("rol", {}).get("codigo"),
        "origem": (saida.get("fonte") or {}).get("origem"),
        "contagem": erro_contagem(saida, anotacao),
        "gestos": recall_gestos(saida, anotacao),
        "falsos_positivos": falsos_positivos(saida, anotacao),
        "medida": erro_medida(saida, anotacao),
    }


# --------------------------------------------------------------------- relatório
def _pct(x: float | None) -> str:
    return "—" if x is None else f"{100 * x:.1f}%"


def _num(x: float | None, casas: int = 3) -> str:
    return "—" if x is None else f"{x:.{casas}f}"


def relatorio_markdown(resultados: list[dict]) -> str:
    linhas = ["# Métricas da Frente A — medição honesta", ""]
    linhas.append("> Toda métrica vem com **definição, número, tamanho de amostra e intervalo de 95%**")
    linhas.append("> (Wilson). Sem isso, o critério 3 não pontua (seção 12 do PDF).")
    linhas.append("")

    linhas.append("## Erro de contagem de peças (alvo ≤ 2%)")
    linhas.append("")
    linhas.append("| rol | verdade | contadas | erro absoluto | erro relativo |")
    linhas.append("|---|---|---|---|---|")
    tot_v = tot_e = 0
    exatos = 0
    for r in resultados:
        c = r["contagem"]
        if not c:
            continue
        tot_v += c["verdade"]
        tot_e += c["erro_absoluto"]
        exatos += int(c["rol_exato"])
        linhas.append(f"| {r['rol']} | {c['verdade']} | {c['contadas']} | "
                      f"{c['erro_absoluto']} | {_pct(c['erro_relativo'])} |")
    if tot_v:
        linhas.append(f"| **total** | **{tot_v}** | — | **{tot_e}** | "
                      f"**{_pct(tot_e / tot_v)}** |")
        p, lo, hi = wilson(exatos, len(resultados))
        linhas.append("")
        linhas.append(f"Róis contados exatamente: **{exatos}/{len(resultados)}** "
                      f"= {_pct(p)} (IC95 {_pct(lo)}–{_pct(hi)}).")
        linhas.append("")
        linhas.append(f"Com {tot_v} peças, 2% é menos de uma peça: o alvo prático é "
                      f"**erro absoluto zero**. O número absoluto acima é o que vale.")
    linhas.append("")

    linhas.append("## Gestos de avaria (alvo: captura ≥ 90%, falsos positivos ≤ 5%)")
    linhas.append("")
    linhas.append("| rol | anotados | capturados | recall | IC95 | detecções | FP | taxa FP | IC95 |")
    linhas.append("|---|---|---|---|---|---|---|---|---|")
    for r in resultados:
        g, f = r["gestos"], r["falsos_positivos"]
        linhas.append(
            f"| {r['rol']} | {g['anotadas']} | {g['capturadas']} | {_pct(g['recall'])} | "
            f"{_pct(g['ic95'][0])}–{_pct(g['ic95'][1])} | {f['detectadas']} | "
            f"{f['falsos_positivos']} | {_pct(f['taxa_fp'])} | "
            f"{_pct(f['ic95'][0])}–{_pct(f['ic95'][1])} |")
    linhas.append("")
    for r in resultados:
        sg = r["falsos_positivos"].get("sem_gesto")
        if sg:
            linhas.append(f"- rol {r['rol']}: **{sg['fp_por_minuto']:.2f} FP/min** em "
                          f"{sg['duracao_min']:.1f} min sem gesto "
                          f"({sg['detectadas_no_trecho']} detecção(ões)).")
    linhas.append("")

    linhas.append("## Erro da medida em mm (alvo ≤ 10%)")
    linhas.append("")
    linhas.append("| rol | pares | comprimento (média) | comprimento P95 | comprimento ≤10% | "
                  "largura (média) | largura P95 | largura ≤10% |")
    linhas.append("|---|---|---|---|---|---|---|---|")
    for r in resultados:
        m = r["medida"]
        c, l = m["comprimento"], m["largura"]
        linhas.append(
            f"| {r['rol']} | {m['pares']} | {_pct(c['media'])} | {_pct(c['p95'])} | "
            f"{_pct(c['fracao_dentro_de_10pct'])} | {_pct(l['media'])} | {_pct(l['p95'])} | "
            f"{_pct(l['fracao_dentro_de_10pct'])} |")
    linhas.append("")
    linhas.append("> **Leitura honesta:** com poucas peças e poucos gestos, um único erro move a")
    linhas.append("> métrica vários pontos. Não declare a meta atingida quando o IC95 não a sustenta.")
    linhas.append("")
    return "\n".join(linhas)


def _pares_na_pasta(pasta: Path) -> list[tuple[Path, Path]]:
    pares = []
    for saida in sorted((pasta / "saidas").glob("rol_*.json")):
        codigo = saida.stem.removeprefix("rol_")
        anot = pasta / "conjunto_proprio" / f"rol_{codigo}" / "anotacao.json"
        if anot.is_file():
            pares.append((saida, anot))
    return pares


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Métricas honestas da Frente A.")
    ap.add_argument("--saida", help="JSON de saída do módulo")
    ap.add_argument("--anotacao", help="anotacao.json (verdade de campo) do mesmo rol")
    ap.add_argument("--pasta", help="raiz do projeto: pareia saidas/rol_<cod>.json com conjunto_proprio/")
    ap.add_argument("--markdown", help="grava o relatório em Markdown neste arquivo")
    a = ap.parse_args(argv)

    pares: list[tuple[Path, Path]] = []
    if a.pasta:
        pares = _pares_na_pasta(Path(a.pasta))
        if not pares:
            print(f"nenhum par saida+anotacao encontrado em {a.pasta}")
            return 1
    elif a.saida and a.anotacao:
        pares = [(Path(a.saida), Path(a.anotacao))]
    else:
        ap.error("informe --saida e --anotacao, ou --pasta")

    resultados = []
    for s, an in pares:
        resultados.append(avaliar(
            json.loads(s.read_text(encoding="utf-8")),
            json.loads(an.read_text(encoding="utf-8")),
        ))

    md = relatorio_markdown(resultados)
    print(md)
    if a.markdown:
        Path(a.markdown).write_text(md + "\n", encoding="utf-8")
        print(f"relatório gravado: {a.markdown}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
