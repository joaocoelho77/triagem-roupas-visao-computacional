#!/usr/bin/env python3
"""
Baixa os modelos PRE-TREINADOS pequenos que o projeto precisa.

Nao baixa base gigante nenhuma. O objetivo e justamente evitar os 79 GB / 2 TB:
a Frente A inteira se faz com o MediaPipe (7,8 MB) + ArUco (algebra, sem modelo).

Uso:
    python scripts/baixar_modelos.py            # baixa o MediaPipe Hand Landmarker
    python scripts/baixar_modelos.py --listar   # so mostra o que existe e o tamanho

Projeto Extensionista - CFTV da lavanderia - PUC-SP 2026.2
"""
from __future__ import annotations

import argparse
import hashlib
import sys
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DESTINO = RAIZ / "bases" / "modelos"

MODELOS = {
    "hand_landmarker.task": {
        "url": ("https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
                "hand_landmarker/float16/1/hand_landmarker.task"),
        "tamanho_aprox": 7_819_105,
        "licenca": "Apache 2.0 (Google MediaPipe)",
        "para_que": "RF2: 21 pontos da mao; ponta do indicador (indice 8) para o gesto circular",
        "citacao": "GOOGLE. MediaPipe Hand Landmarker. developers.google.com/edge/mediapipe/solutions/vision/hand_landmarker",
    },
}


def sha256_de(caminho: Path, bloco: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with caminho.open("rb") as f:
        while True:
            d = f.read(bloco)
            if not d:
                break
            h.update(d)
    return h.hexdigest()


def baixar(nome: str, info: dict) -> Path:
    DESTINO.mkdir(parents=True, exist_ok=True)
    alvo = DESTINO / nome
    if alvo.exists() and alvo.stat().st_size == info["tamanho_aprox"]:
        print(f"[ok] {nome} ja existe ({alvo.stat().st_size:,} bytes)")
        return alvo
    print(f"[..] baixando {nome} (~{info['tamanho_aprox']:,} bytes)")
    print(f"     {info['url']}")
    try:
        urllib.request.urlretrieve(info["url"], alvo)
    except Exception as e:
        print(f"[erro] falhou: {e}", file=sys.stderr)
        print("       baixe manualmente e coloque em bases/modelos/", file=sys.stderr)
        raise SystemExit(1)
    tamanho = alvo.stat().st_size
    if tamanho != info["tamanho_aprox"]:
        print(f"[aviso] tamanho {tamanho:,} difere do esperado {info['tamanho_aprox']:,}",
              file=sys.stderr)
    print(f"[ok] {nome}: {tamanho:,} bytes")
    print(f"     sha256: {sha256_de(alvo)}")
    print(f"     licenca: {info['licenca']}")
    print(f"     cite no README: {info['citacao']}")
    return alvo


def listar() -> None:
    print(f"destino: {DESTINO}\n")
    for nome, info in MODELOS.items():
        alvo = DESTINO / nome
        estado = (f"presente ({alvo.stat().st_size:,} bytes, sha256 {sha256_de(alvo)[:16]}...)")
        if not alvo.exists():
            estado = "AUSENTE"
        print(f"  {nome}\n    estado: {estado}\n    para que: {info['para_que']}\n")


def main() -> int:
    ap = argparse.ArgumentParser(description="Baixa os modelos pre-treinados pequenos do projeto.")
    ap.add_argument("--listar", action="store_true", help="so listar o que existe")
    a = ap.parse_args()
    if a.listar:
        listar()
        return 0
    for nome, info in MODELOS.items():
        baixar(nome, info)
    print("\nPronto. Isso e tudo que a Frente A precisa de modelo pre-treinado.")
    print("Nao ha nada de 79 GB para baixar.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
