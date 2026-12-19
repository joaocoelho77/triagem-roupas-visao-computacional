"""
Linha do tempo das peças.

A Frente A é a dona da linha do tempo: ela diz, para cada peça, quando entrou
na zona de análise e quando foi confirmada. A Frente B consome exatamente este
formato.

Este módulo tem duas fontes:
  * `da_anotacao(...)` — lê a linha do tempo ANOTADA do conjunto próprio.
    O PDF permite isso explicitamente enquanto a detecção não estiver pronta
    ("use a linha do tempo anotada do conjunto próprio — é exatamente o mesmo
    formato").
  * `detectar(...)` em zonas.py — a detecção automática (RF1).

Formato de uma peça na linha do tempo:
    {"id_peca": "1001-P01", "sequencia": 1,
     "t_entrada_analise_s": 12.4, "t_confirmacao_s": 21.9}
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class LinhaDoTempo:
    """Sequência ordenada de peças com entrada e confirmação."""

    def __init__(self, codigo_rol: str, pecas: list[dict] | None = None,
                 alertas: list[dict] | None = None):
        self.codigo = codigo_rol
        self.pecas: list[dict] = sorted(pecas or [], key=lambda p: p["t_entrada_analise_s"])
        self.alertas: list[dict] = alertas or []
        for i, p in enumerate(self.pecas, start=1):
            p.setdefault("sequencia", i)

    def __len__(self) -> int:
        return len(self.pecas)

    def __iter__(self):
        return iter(self.pecas)

    @property
    def avarias(self) -> list[dict]:
        """Todas as avarias anotadas, achatadas, com o id da peça junto."""
        saida = []
        for p in self.pecas:
            for a in p.get("avarias", []):
                saida.append({"id_peca": p["id_peca"], **a})
        return saida

    def alertas_de_sobreposicao(self, tolerancia_s: float = 0.0) -> list[dict]:
        """Nova peça entrou na análise antes da confirmação da anterior (RF1).

        O sistema ALERTA e não bloqueia (é estado normal de operação).
        """
        ordenadas = sorted(self.pecas, key=lambda p: p["t_entrada_analise_s"])
        alertas = []
        for anterior, seguinte in zip(ordenadas, ordenadas[1:]):
            conf = anterior.get("t_confirmacao_s")
            ent = seguinte["t_entrada_analise_s"]
            if conf is None or ent < conf - tolerancia_s:
                alertas.append({
                    "tipo": "nova_peca_antes_da_confirmacao",
                    "t_s": float(ent),
                    "id_peca": seguinte["id_peca"],
                    "detalhe": (
                        f"{seguinte['id_peca']} entrou na analise em {ent:.1f}s; "
                        + (f"{anterior['id_peca']} confirmou so em {conf:.1f}s" if conf is not None
                           else f"{anterior['id_peca']} nunca foi confirmada")
                    ),
                })
        return alertas


def da_anotacao(caminho: str | Path, codigo_rol: str | None = None) -> LinhaDoTempo:
    """Lê `conjunto_proprio/rol_<codigo>/anotacao.json` e devolve a linha do tempo."""
    p = Path(caminho)
    doc: dict[str, Any] = json.loads(p.read_text(encoding="utf-8"))
    codigo = codigo_rol or str(doc.get("rol", {}).get("codigo") or "")
    if not codigo:
        raise ValueError(f"{p}: nao encontrei rol.codigo na anotacao")

    pecas = []
    for i, bruta in enumerate(doc.get("pecas", []), start=1):
        entrada = bruta.get("t_entrada_analise_s")
        if entrada is None:
            continue  # peça ainda não anotada
        avarias = []
        for a in bruta.get("avarias", []):
            g = a.get("gesto", {}) or {}
            avarias.append({
                "id_avaria": a["id_avaria"],
                "tipo": a.get("tipo") or "outro",
                "t_inicio_s": g.get("t_inicio_s"),
                "t_fim_s": g.get("t_fim_s"),
                "quadro_inicio": g.get("quadro_inicio"),
                "quadro_fim": g.get("quadro_fim"),
                "medida_regua_mm": a.get("medida_regua_mm"),
            })
        pecas.append({
            "id_peca": bruta["id_peca"],
            "sequencia": bruta.get("sequencia", i),
            "t_entrada_analise_s": float(entrada),
            "t_confirmacao_s": (None if bruta.get("t_confirmacao_s") is None
                                else float(bruta["t_confirmacao_s"])),
            "avarias": avarias,
            "etiqueta_anotada": bruta.get("etiqueta"),
            "ordem_separacao_esperada": bruta.get("ordem_separacao_esperada"),
        })
    lt = LinhaDoTempo(codigo, pecas)
    lt.alertas = lt.alertas_de_sobreposicao()
    return lt
