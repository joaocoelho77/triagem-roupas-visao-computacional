#!/usr/bin/env python3
"""Baixa a base pública de vídeos da Frente A.

Base: **Video Folding Demonstrations** — Verleysen, Biondina & wyffels
(IDLab-AIRO, Ghent University-imec), 8,5 h de demonstrações de dobra de roupa,
múltiplas câmeras e ângulos. É o que mais se parece com "mãos manipulando roupa
sobre uma mesa", que é o que a Frente A precisa desenvolver.

Página: https://adverley.github.io/folding-demonstrations/
Licença: **CC BY 4.0** — cite no README e no relatório (critério 6).

ATENÇÃO (o PDF avisa, e foi conferido em 30/10/2026):

    amostra  5%  ->   2.851.110.264 bytes  ( 2,85 GB)   <- use esta
    amostra 20%  -> 139.143.065.354 bytes  (  139 GB)   <- o rótulo está errado
    completo     ->  79.211.945.188 bytes  ( 79,2 GB)

Ou seja: o link "20%" baixa MAIS que o "completo". Não use o 20%.

Uso:
    python scripts/baixar_base_folding.py            # amostra de 5%
    python scripts/baixar_base_folding.py --completo
    python scripts/baixar_base_folding.py --conferir # só confere o que já existe

As bases ficam em `bases/` (fora do git e fora do zip de entrega, como o PDF manda).
"""
from __future__ import annotations

import argparse
import sys
import time
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DESTINO = RAIZ / "bases"

AMOSTRAS = {
    "5": {
        "url": "https://cloud.ilabt.imec.be/index.php/s/JLFNpSZ2YeRE7rE/download",
        "arquivo": "folding_demonstrations_small.tar.gz",
        "bytes": 2_851_110_264,
    },
    "20": {
        "url": "https://cloud.ilabt.imec.be/index.php/s/5T8BAr6TcJK64Yj/download",
        "arquivo": "folding_demonstrations_20pct.tar.gz",
        "bytes": 139_143_065_354,
    },
    "completo": {
        "url": "https://cloud.ilabt.imec.be/index.php/s/ZQbrpiHcRmosaHe/download",
        "arquivo": "folding_data_c_anom.tar.xz",
        "bytes": 79_211_945_188,
    },
}
CABECALHO = {"User-Agent": "Mozilla/5.0 (projeto-extensionista-cftv)"}


def baixar(url: str, destino: Path, total_esperado: int | None) -> Path:
    """Baixa com retomada (Range) — se cair, é só rodar de novo."""
    parcial = destino.with_suffix(destino.suffix + ".parcial")
    ja_tem = parcial.stat().st_size if parcial.exists() else 0
    cabecalho = dict(CABECALHO)
    if ja_tem:
        cabecalho["Range"] = f"bytes={ja_tem}-"
        print(f"retomando de {ja_tem/1e9:.2f} GB")

    req = urllib.request.Request(url, headers=cabecalho)
    with urllib.request.urlopen(req, timeout=60) as r:
        if total_esperado is None:
            cr = r.headers.get("Content-Range")
            total_esperado = int(cr.split("/")[-1]) if cr else int(r.headers.get("Content-Length") or 0)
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
                if time.time() - ultimo >= 5:
                    v = (lido - ja_tem) / (time.time() - t0) / 1e6
                    pct = 100 * lido / total_esperado if total_esperado else 0
                    print(f"  {lido/1e9:6.2f}/{total_esperado/1e9:.2f} GB "
                          f"({pct:5.1f}%)  {v:.2f} MB/s", flush=True)
                    ultimo = time.time()
    parcial.rename(destino)
    tamanho = destino.stat().st_size
    print(f"pronto: {destino}  ({tamanho:,} bytes)")
    if total_esperado and tamanho != total_esperado:
        print(f"[aviso] tamanho difere do esperado: {total_esperado:,}", file=sys.stderr)
    return destino


def conferir() -> int:
    print("Conferindo o que já está em bases/:\n")
    for chave, info in AMOSTRAS.items():
        p = DESTINO / info["arquivo"]
        estado = f"{p.stat().st_size:,} bytes" if p.exists() else "ausente"
        alvo = info["bytes"]
        ok = p.exists() and p.stat().st_size == alvo
        print(f"  [{'ok' if ok else '  '}] {chave:<8} {estado:<20} (esperado {alvo:,})")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--completo", action="store_true", help="baixar o dataset completo (79,2 GB)")
    ap.add_argument("--conferir", action="store_true", help="só conferir o que já foi baixado")
    args = ap.parse_args()

    if args.conferir:
        return conferir()

    chave = "completo" if args.completo else "5"
    info = AMOSTRAS[chave]
    DESTINO.mkdir(parents=True, exist_ok=True)
    print(f"Base: Video Folding Demonstrations — amostra {chave} (CC BY 4.0)")
    print(f"  {info['url']}")
    print(f"  destino: {DESTINO / info['arquivo']}")
    print(f"  esperado: {info['bytes']:,} bytes ({info['bytes']/1e9:.2f} GB)\n")
    if chave == "20":
        print("[aviso] o link '20%' mede 139 GB — o PDF recomenda NÃO usar.\n", file=sys.stderr)
    baixar(info["url"], DESTINO / info["arquivo"], info["bytes"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
