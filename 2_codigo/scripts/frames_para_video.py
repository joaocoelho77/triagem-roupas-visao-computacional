#!/usr/bin/env python3
"""
frames_para_video.py — monta um .mp4 a partir de uma sequência de PNGs.

Por que este script existe
--------------------------
A base pública *Video Folding Demonstrations* (Ghent) **não** vem em .mp4: cada
demonstração é uma pasta de PNGs de 1280x720 (um arquivo por quadro), no formato

    <raiz>/<demonstracao>/<camera>/rgb/0000.png, 0001.png, 0002.png, ...

O pipeline da Frente A (`python -m triagem --cenital ...`) consome **vídeo**, então
falta esta ponte: transformar a sequência de PNGs em um .mp4 que o OpenCV abra.

Uso
---
    python scripts/frames_para_video.py \\
        --entrada bases/_amostra/folding_demonstrations_small/3/left/rgb \\
        --saida /tmp/folding_3_left.mp4 --fps 15

    # só um trecho: quadros 10 a 39 (inclusive), 30 quadros
    python scripts/frames_para_video.py --entrada <pasta> --saida <arquivo.mp4> \\
        --fps 15 --inicio 10 --fim 39

    python scripts/frames_para_video.py --ajuda

Sem dependência nova: usa apenas `opencv-python` (cv2) e a biblioteca padrão.

Definições (para não haver dúvida)
----------------------------------
* A pasta de entrada é lida **não recursivamente**, por padrão com o padrão `*.png`.
* Os quadros são ordenados por **número** (0002.png < 0010.png), não alfabeticamente.
* `--inicio` e `--fim` são **índices de quadro da lista ordenada**, 0-based e
  **ambos inclusive** (`--inicio 10 --fim 39` = 30 quadros).
* O fps é o do vídeo de saída; a base Folding foi capturada a ~30 fps, mas o valor
  correto depende da demonstração — por isso `--fps` é obrigatório-de-decidir e
  aparece no relatório.
* Resolução de saída = resolução do primeiro quadro selecionado (o `cv2.VideoWriter`
  exige tamanho fixo; quadros com tamanho diferente são redimensionados e o script
  avisa quantas vezes isso aconteceu).

Ao final o script **reabre o arquivo com `cv2.VideoCapture`** e imprime o que o
OpenCV lê de fato (nº de quadros e fps) — a mesma prova usada no relatório.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import cv2

CODIGOS_OK = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp"}


def _chave_numerica(caminho: Path):
    """Ordena 0002.png antes de 0010.png; sem número no nome, cai no nome."""
    numeros = re.findall(r"\d+", caminho.stem)
    return (0, int(numeros[-1]), caminho.name) if numeros else (1, 0, caminho.name)


def listar_quadros(entrada: Path, padrao: str) -> list[Path]:
    if entrada.is_file():
        return [entrada]
    if not entrada.is_dir():
        raise SystemExit(f"ERRO: a entrada não existe ou não é pasta/arquivo: {entrada}")
    quadros = sorted(
        (p for p in entrada.glob(padrao) if p.is_file() and p.suffix.lower() in CODIGOS_OK),
        key=_chave_numerica,
    )
    return quadros


def montar(entrada: Path, saida: Path, fps: float, inicio: int | None, fim: int | None,
           padrao: str, codec: str) -> int:
    quadros = listar_quadros(entrada, padrao)
    if not quadros:
        raise SystemExit(f"ERRO: nenhum quadro encontrado em {entrada} com o padrão '{padrao}'")

    total = len(quadros)
    i = 0 if inicio is None else inicio
    f = total - 1 if fim is None else fim
    if i < 0 or i >= total:
        raise SystemExit(f"ERRO: --inicio {i} fora da faixa (0..{total - 1})")
    if f < 0 or f >= total:
        raise SystemExit(f"ERRO: --fim {f} fora da faixa (0..{total - 1})")
    if f < i:
        raise SystemExit(f"ERRO: --fim ({f}) menor que --inicio ({i})")
    selecao = quadros[i:f + 1]

    print(f"entrada ....: {entrada}")
    print(f"quadros ....: {total} disponíveis; usando {len(selecao)} "
          f"(índices {i}..{f}, ambos inclusive)")
    print(f"primeiro ...: {selecao[0].name}   último: {selecao[-1].name}")

    primeiro = cv2.imread(str(selecao[0]))
    if primeiro is None:
        raise SystemExit(f"ERRO: não consegui ler o primeiro quadro: {selecao[0]}")
    altura, largura = primeiro.shape[:2]
    print(f"resolução ..: {largura}x{altura} @ {fps:g} fps")

    saida.parent.mkdir(parents=True, exist_ok=True)
    if saida.suffix.lower() != ".mp4":
        print(f"AVISO: a saída não termina em .mp4 ({saida.name}); o contêiner será MP4 de qualquer forma")
    escritor = cv2.VideoWriter(str(saida), cv2.VideoWriter_fourcc(*codec), float(fps),
                               (largura, altura))
    if not escritor.isOpened():
        raise SystemExit(
            f"ERRO: o cv2.VideoWriter não abriu ({saida}, codec '{codec}'). "
            "Tente outro codec com --codec (ex.: mp4v, avc1, XVID) ou outro caminho de saída."
        )

    redimensionados = 0
    for n, caminho in enumerate(selecao):
        quadro = cv2.imread(str(caminho))
        if quadro is None:
            raise SystemExit(f"ERRO: falha ao ler o quadro {caminho}")
        if quadro.shape[:2] != (altura, largura):
            quadro = cv2.resize(quadro, (largura, altura))
            redimensionados += 1
        escritor.write(quadro)
        if len(selecao) >= 10 and (n + 1) % max(1, len(selecao) // 10) == 0:
            print(f"  ... {n + 1}/{len(selecao)} quadros")
    escritor.release()

    if redimensionados:
        print(f"AVISO: {redimensionados} quadro(s) tinham resolução diferente e foram redimensionados")
    if not saida.is_file():
        raise SystemExit("ERRO: o arquivo de saída não foi criado")
    print(f"gravado ....: {saida} ({saida.stat().st_size / 1e6:.2f} MB)")

    # --- prova: reabre o arquivo com o OpenCV e diz o que ele lê de verdade -------
    leitor = cv2.VideoCapture(str(saida))
    if not leitor.isOpened():
        print("AVISO: cv2.VideoCapture NÃO abriu o arquivo gerado", file=sys.stderr)
        return 1
    lidos = int(leitor.get(cv2.CAP_PROP_FRAME_COUNT))
    fps_lido = leitor.get(cv2.CAP_PROP_FPS)
    largura_lida = int(leitor.get(cv2.CAP_PROP_FRAME_WIDTH))
    altura_lida = int(leitor.get(cv2.CAP_PROP_FRAME_HEIGHT))
    leitor.release()
    print("verificação : cv2.VideoCapture leu "
          f"{lidos} quadros, {fps_lido:.3f} fps, {largura_lida}x{altura_lida}")
    if lidos != len(selecao):
        print(f"AVISO: esperava {len(selecao)} quadros e o OpenCV leu {lidos}", file=sys.stderr)
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="frames_para_video.py",
        add_help=False,
        description="Monta um .mp4 a partir de uma sequência de PNGs (ex.: base Video Folding).",
        epilog="Exemplo: python scripts/frames_para_video.py --entrada bases/_amostra/"
               "folding_demonstrations_small/3/left/rgb --saida /tmp/folding.mp4 --fps 15",
    )
    ap.add_argument("-h", "--help", "--ajuda", action="help",
                    help="mostra esta ajuda e sai")
    ap.add_argument("--entrada", required=True,
                    help="pasta com os quadros (ou um único arquivo de imagem)")
    ap.add_argument("--saida", required=True, help="caminho do .mp4 de saída")
    ap.add_argument("--fps", type=float, default=30.0,
                    help="quadros por segundo do vídeo de saída (padrão: 30)")
    ap.add_argument("--inicio", type=int, default=None,
                    help="índice do primeiro quadro da lista ordenada, 0-based e inclusive")
    ap.add_argument("--fim", type=int, default=None,
                    help="índice do último quadro da lista ordenada, inclusive")
    ap.add_argument("--padrao", default="*.png",
                    help="padrão glob dos quadros dentro de --entrada (padrão: *.png)")
    ap.add_argument("--codec", default="mp4v",
                    help="codec FourCC do cv2.VideoWriter (padrão: mp4v; alternativas: avc1, XVID)")
    a = ap.parse_args(argv)

    if a.fps <= 0:
        print("ERRO: --fps deve ser maior que zero", file=sys.stderr)
        return 2
    try:
        return montar(Path(a.entrada), Path(a.saida), a.fps, a.inicio, a.fim, a.padrao, a.codec)
    except SystemExit as e:
        print(str(e), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
