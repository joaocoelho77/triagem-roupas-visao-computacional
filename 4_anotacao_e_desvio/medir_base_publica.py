#!/usr/bin/env python3
"""Métricas da Frente A nos róis de base pública (Video Folding Demonstrations, CC BY 4.0).
Verdade de campo: annotations.json do próprio dataset (1 camisa por demonstração; fases por quadro, 10 fps).
Nenhum vídeo tem o gesto de avaria => toda detecção de gesto é falso positivo.
Uso (da raiz do pacote): python3 ExecucaoTotal2/medicao_publica/medir_base_publica.py"""
import json, math, os
from pathlib import Path
R = Path(__file__).resolve().parents[2]; S = R / "Projeto_CFTV_Lavanderia" / "saidas_publico"
A = Path(__file__).resolve().parent / "anotacoes_dataset"
ROIS = {2001: 0, 2002: 1, 2003: 3, 2004: 4, 2005: 17}
FPS = 10.0

def poisson_ic(k, z=1.96):  # aproximação de Wilson-Hilferty / Byar para IC95 de contagem de Poisson
    lo = 0.0 if k == 0 else k * (1 - 1 / (9 * k) - z / (3 * math.sqrt(k))) ** 3
    k1 = k + 1; hi = k1 * (1 - 1 / (9 * k1) + z / (3 * math.sqrt(k1))) ** 3
    return lo, hi

def fase(ann, t):
    q = int(round(t * FPS)); atual = None
    for ini, nome in sorted(((int(k), v) for k, v in ann["subtask_changes"].items())):
        if q >= ini: atual = nome
    return atual

linhas, det_tot, conf_tot, verd_tot, fp_tot, dur_tot, fases, lat = [], 0, 0, 0, 0, 0.0, {}, []
for rol, demo in ROIS.items():
    d = json.load(open(S / f"rol_{rol}.json")); ann = json.load(open(A / f"demo_{demo}.json"))
    det = d["contagem"]["pecas_detectadas"]; conf = d["contagem"]["pecas_confirmadas"]
    gestos = [a["gesto"]["t_inicio_s"] for p in d["pecas"] for a in p["avarias"] if a.get("gesto")]
    dur = ann["nb_frames"] / FPS
    for t in gestos: fases[fase(ann, t)] = fases.get(fase(ann, t), 0) + 1
    lat.append(d["execucao"]["latencia_ms_por_peca"])
    linhas.append((rol, demo, ann["cloth_type"], dur, 1, det, conf, len(gestos)))
    det_tot += det; conf_tot += conf; verd_tot += 1; fp_tot += len(gestos); dur_tot += dur

lo, hi = poisson_ic(fp_tot); minutos = dur_tot / 60
out = ["# Medição na base pública (Video Folding Demonstrations, câmera de cima) — Frente A", "",
       "Origem: `base_publica` · 5 demonstrações, 1 camisa cada · 10 fps · duração total "
       f"{dur_tot:.1f} s ({minutos:.2f} min) · verdade de campo = `annotations.json` do dataset.", "",
       "| rol | demo | peça | duração (s) | verdade | detectadas | confirmadas | gestos detectados (todos FP) |",
       "|---|---|---|---|---|---|---|---|"]
for r in linhas: out.append("| %d | %d | %s | %.1f | %d | %d | %d | %d |" % r)
out += ["| **total** | | | **%.1f** | **%d** | **%d** | **%d** | **%d** |" % (dur_tot, verd_tot, det_tot, conf_tot, fp_tot), "",
        "## Métricas", "",
        f"- **Erro de contagem (peças detectadas):** Σ|det − verdade| / Σ verdade = {sum(abs(r[5]-1) for r in linhas)}/{verd_tot} = "
        f"**{100*sum(abs(r[5]-1) for r in linhas)/verd_tot:.0f} %** (alvo ≤ 2 %) → **NÃO atingido**.",
        f"- **Erro de contagem (peças confirmadas):** {sum(abs(r[6]-1) for r in linhas)}/{verd_tot} = "
        f"**{100*sum(abs(r[6]-1) for r in linhas)/verd_tot:.0f} %** — nenhuma peça cruzou análise → saída (não há esse fluxo na dobra).",
        f"- **Falsos positivos de gesto:** {fp_tot} detecções em {minutos:.2f} min sem nenhum gesto real = "
        f"**{fp_tot/minutos:.1f} FP/min** (IC95 de Poisson {lo/minutos:.1f}–{hi/minutos:.1f}). "
        f"Precisão = 0/{fp_tot} ⇒ taxa de FP = **100 %** (alvo ≤ 5 %) → **NÃO atingido**.",
        "- **Em que fase da dobra os FP acontecem:** " + ", ".join(f"{k}: {v}" for k, v in sorted(fases.items(), key=lambda x: -x[1])) + ".",
        "- **Latência por peça (mediana / P95 por rol, ms):** " + "; ".join(f"{l['mediana']:.0f}/{l['p95']:.0f}" for l in lat)
        + " — Intel Xeon 2,8 GHz, 2 vCPU, ociosa, com MediaPipe ligado.",
        "- **Não medidos (impossível nesta base):** recall do gesto (não há gesto de avaria), erro da medida em mm (não há régua nem gabarito), símbolos de etiqueta.",
        "", "## Leitura honesta", "",
        "- Domínio diferente: é **dobra** de camisa, não triagem. A pessoa mexe na peça o tempo todo e não há o fluxo entrada → análise → saída. "
        "O contador por zonas fragmenta a peça e as mãos em vários blobs, por isso super-conta.",
        "- Os gestos detectados são **todos falsos positivos**: as mãos fazem movimentos curvos ao alisar e dobrar, e a heurística (laço fechado + permanência) dispara. "
        "É exatamente o risco que o enunciado manda medir nos ≥ 5 min de manuseio sem gesto.",
        "- n pequeno (5 peças, ~2 min). Base pública **não substitui** o conjunto próprio (enunciado §6). Desvio registrado no README."]
open(Path(__file__).resolve().parent / "RESULTADOS_BASE_PUBLICA.md", "w", encoding="utf-8").write("\n".join(out) + "\n")
print("\n".join(out))
