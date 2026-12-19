#!/usr/bin/env python3
"""Baixa classes da base pública **HaGRID v2** (SberDevices).

Página: https://github.com/hukenovs/hagrid
Licença: **variante da CC BY-SA 4.0** — é *ShareAlike*: se você derivar e
publicar, a derivação herda a mesma licença. Cite no README (critério 6).

O PDF sugere a classe `point` (50,4 GB) para treinar classificador de gesto.
Só que o gargalo do RF2 não é acertar o gesto — é **não** disparar em manuseio
comum (a meta é ≤ 5% de falsos positivos). Para isso, a classe útil é a
**`no_gesture`**, que tem posturas naturais de mão SEM gesto, e custa só ~0,5 GB.

Tamanhos conferidos em 30/10/2026 na fonte:

    no_gesture.zip    517.860.551 bytes  ( 0,52 GB)  <- use esta
    annotations.zip   719.041.314 bytes  ( 0,72 GB)  anotações + landmarks da mão
    point.zip      54.069.078.248 bytes  (54,07 GB)
    hagridv2_512.zip 128.252.037.404 bytes (128,25 GB)

Uso:
    python scripts/baixar_base_hagrid.py                      # no_gesture + anotações
    python scripts/baixar_base_hagrid.py --classes point      # 54 GB, pesado
    python scripts/baixar_base_hagrid.py --conferir
"""
from __future__ import annotations

import argparse
import sys
import time
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DESTINO = RAIZ / "bases" / "hagrid_v2"
BASE = "https://rndml-team-cv.obs.ru-moscow-1.hc.sbercloud.ru/datasets/hagrid_v2/"
CABECALHO = {"User-Agent": "Mozilla/5.0 (projeto-extensionista-cftv)"}

ITENS = {
    "no_gesture": {"url": BASE + "hagrid_v2_zip/no_gesture.zip",
                   "bytes": 517_860_551},
    "point": {"url": BASE + "hagrid_v2_zip/point.zip",
              "bytes": 54_069_078_248},
    "annotations": {"url": BASE + "annotations_with_landmarks/annotations.zip",
                    "bytes": 719_041_314},
}


def baixar(url: str, destino: Path, total: int | None) -> Path:
    parcial = destino.with_suffix(destino.suffix + ".parcial")
    ja_tem = parcial.stat().st_size if parcial.exists() else 0
    cabecalho = dict(CABECALHO)
    if ja_tem:
        cabecalho["Range"] = f"bytes={ja_tem}-"
        print(f"  retomando de {ja_tem/1e6:.1f} MB")
    req = urllib.request.Request(url, headers=cabecalho)
    with urllib.request.urlopen(req, timeout=60) as r:
        if total is None:
            cr = r.headers.get("Content-Range")
            total = int(cr.split("/")[-1]) if cr else int(r.headers.get("Content-Length") or 0)
        modo = "ab" if ja_tem and r.status == 206 else "wb"
        if modo == "wb":
            ja_tem = 0
        lido, t0, ultimo = ja_tem, time.time(), time.time()
        with open(parcial, modo) as f:
            while True:
                bloco = r.read(1 << 20)
                if not bloco:
                    break
                f.write(bloco)
                lido += len(bloco)
                if time.time() - ultimo >= 10:
                    v = (lido - ja_tem) / (time.time() - t0) / 1e6
                    print(f"  {lido/1e6:8.1f}/{total/1e6:.1f} MB "
                          f"({100*lido/total:5.1f}%)  {v:.2f} MB/s", flush=True)
                    ultimo = time.time()
    parcial.rename(destino)
    print(f"  pronto: {destino} ({destino.stat().st_size:,} bytes)")
    return destino


def conferir() -> int:
    print("HaGRID v2 em bases/hagrid_v2/:\n")
    for nome, info in ITENS.items():
        p = DESTINO / f"{nome}.zip"
        ok = p.exists() and p.stat().st_size == info["bytes"]
        estado = f"{p.stat().st_size:,} bytes" if p.exists() else "ausente"
        print(f"  [{'ok' if ok else '  '}] {nome:<12} {estado:<18} (esperado {info['bytes']:,})")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--classes", nargs="+", default=["no_gesture", "annotations"],
                    choices=sorted(ITENS), help="quais baixar (padrão: no_gesture annotations)")
    ap.add_argument("--conferir", action="store_true")
    args = ap.parse_args()

    if args.conferir:
        return conferir()

    DESTINO.mkdir(parents=True, exist_ok=True)
    print("Base: HaGRID v2 — CC BY-SA 4.0 (ShareAlike: cite e respeite a licença)\n")
    for nome in args.classes:
        info = ITENS[nome]
        print(f"--- {nome}  ({info['bytes']/1e6:.1f} MB)")
        if nome == "point":
            print("    [aviso] 54 GB a ~1 MB/s levam ~15 h. O PDF sugere, mas o")
            print("    ganho real para o RF2 está na no_gesture (falsos positivos).",
                  file=sys.stderr)
        baixar(info["url"], DESTINO / f"{nome}.zip", info["bytes"])
    print("\npronto.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
