#!/usr/bin/env python3
"""
Prepara a pasta de um rol do conjunto proprio.

O que faz:
  1. Confere se rol_<codigo>/cenital.mp4 e rol_<codigo>/etiqueta.mp4 existem.
  2. Calcula o SHA-256 de cada video (o protocolo exige o hash na anotacao).
  3. Le fps, largura e altura dos videos (se opencv estiver disponivel).
  4. Cria/conserva rol_<codigo>/anotacao.json a partir do modelo, ja com o
     codigo do rol e os hashes preenchidos. Se o arquivo ja existir, NAO
     sobrescreve: so avisa e mostra os hashes.

Uso:
    python scripts/preparar_rol.py rol_1001
    python scripts/preparar_rol.py rol_1001 --forcar   # recria o anotacao.json

Projeto Extensionista - CFTV da lavanderia - PUC-SP 2026.2
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
MODELO = RAIZ / "conjunto_proprio" / "rol_1001" / "anotacao.json"
FUSO = timezone(timedelta(hours=-3))  # America/Sao_Paulo


def sha256_arquivo(caminho: Path, bloco: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with caminho.open("rb") as f:
        while True:
            dados = f.read(bloco)
            if not dados:
                break
            h.update(dados)
    return h.hexdigest()


def info_video(caminho: Path) -> dict:
    """fps, largura, altura. Precisa de opencv; sem ele, devolve vazio."""
    try:
        import cv2  # type: ignore
    except ImportError:
        return {"_aviso": "opencv nao instalado: fps/resolucao nao lidos"}
    cap = cv2.VideoCapture(str(caminho))
    if not cap.isOpened():
        return {"_aviso": f"nao foi possivel abrir {caminho.name}"}
    fps = cap.get(cv2.CAP_PROP_FPS)
    larg = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    alt = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cap.release()
    return {
        "fps": round(fps, 3) if fps else None,
        "largura_px": larg or None,
        "altura_px": alt or None,
        "n_quadros": n or None,
        "duracao_s": round(n / fps, 2) if fps else None,
    }


def codigo_do_rol(nome_pasta: str) -> str:
    m = re.search(r"(\d+)", nome_pasta)
    if not m:
        raise SystemExit(
            f"[erro] a pasta '{nome_pasta}' nao tem codigo numerico.\n"
            "       O protocolo exige codigo numerico inventado pela equipe, ex.: rol_1001"
        )
    return m.group(1)


def main() -> int:
    ap = argparse.ArgumentParser(description="Prepara a pasta de um rol do conjunto proprio.")
    ap.add_argument("pasta", help="ex.: rol_1001 (relativo a conjunto_proprio/ ou um caminho)")
    ap.add_argument("--forcar", action="store_true", help="recria o anotacao.json mesmo se existir")
    a = ap.parse_args()

    pasta = Path(a.pasta)
    if not pasta.is_dir():
        alt = RAIZ / "conjunto_proprio" / a.pasta
        if alt.is_dir():
            pasta = alt
        else:
            raise SystemExit(f"[erro] pasta nao encontrada: {a.pasta} (nem {alt})")

    codigo = codigo_do_rol(pasta.name)
    print(f"rol: {codigo}   pasta: {pasta}")

    achados = {}
    for chave, nome in (("cenital", "cenital.mp4"), ("etiqueta", "etiqueta.mp4")):
        arq = pasta / nome
        if not arq.exists():
            print(f"  [falta] {nome}  <- o protocolo exige este arquivo")
            continue
        dig = sha256_arquivo(arq)
        meta = info_video(arq)
        achados[chave] = {"arquivo": f"{pasta.name}/{nome}", "sha256": dig, **meta}
        print(f"  {nome}: sha256={dig[:16]}...  {meta}")

    if not achados:
        raise SystemExit("[erro] nenhum video encontrado nesta pasta.")

    destino = pasta / "anotacao.json"
    if destino.exists() and not a.forcar:
        print(f"\n[ok] {destino} ja existe — nao sobrescrevi.")
        print("     hashes calculados acima; use --forcar para recriar a partir do modelo.")
        return 0

    if not MODELO.exists():
        raise SystemExit(f"[erro] modelo nao encontrado: {MODELO}")
    doc = json.loads(MODELO.read_text(encoding="utf-8"))

    doc["rol"]["codigo"] = codigo
    doc["rol"]["data_entrada"] = datetime.now(FUSO).strftime("%Y-%m-%d")
    for chave, dados in achados.items():
        alvo = doc["captura"].get(chave)
        if alvo is None:
            doc["captura"][chave] = {}
            alvo = doc["captura"][chave]
        for k, v in dados.items():
            if k.startswith("_"):      # avisos nao entram na anotacao
                continue
            alvo[k] = v
    # ajusta a linha do tempo de exemplo ao codigo novo
    for i, peca in enumerate(doc.get("pecas", []), start=1):
        peca["id_peca"] = f"{codigo}-P{i:02d}"
        for j, av in enumerate(peca.get("avarias", []), start=1):
            av["id_avaria"] = f"{codigo}-P{i:02d}-A{j}"
    for item in doc.get("avarias_medidas_com_gabarito", []):
        item["id_avaria"] = item["id_avaria"].replace("1001-", f"{codigo}-")

    destino.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\n[ok] criado {destino}")
    print("     Preencha a contagem, a linha do tempo, os gestos, as medidas e as etiquetas.")
    print("     Lembre: a anotacao e feita por quem NAO escreveu o modulo.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
