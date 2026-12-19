"""Operação degradada (seção 2.4 do PDF) e avaria sem gabarito (Figura 2).

    python testes/teste_operacao_degradada.py

1. câmera indisponível (vídeo que não existe): o JSON sai válido, com o alerta
   `camera_indisponivel`, e a divergência com a contagem declarada é registrada;
2. vídeo corrompido: mesmo comportamento, a triagem não para;
3. avaria sem gabarito no quadro: sem medida e com o motivo, para virar o alerta
   `gabarito_nao_detectado` (a avaria vai para revisão com régua).
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from argparse import Namespace
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))


def _rodar(video: Path, saida: Path) -> dict:
    cmd = [sys.executable, "-m", "triagem", "--cenital", str(video), "--rol", "7001",
           "--contagem", "3", "--sem-fotos", "-o", str(saida)]
    env = {"PYTHONPATH": str(RAIZ / "src"), "PATH": "/usr/bin:/bin"}
    import os
    env = {**os.environ, **env}
    r = subprocess.run(cmd, cwd=RAIZ, env=env, capture_output=True, text=True)
    assert r.returncode == 0, f"o modulo parou (exit {r.returncode}):\n{r.stderr[-800:]}"
    v = subprocess.run([sys.executable, str(RAIZ / "kit" / "validar.py"), str(saida)],
                       capture_output=True, text=True)
    assert v.returncode == 0, f"saida reprovada no validar.py:\n{v.stdout[-800:]}{v.stderr[-800:]}"
    return json.loads(saida.read_text(encoding="utf-8"))


def _confere(doc: dict) -> str:
    tipos = [a["tipo"] for a in doc["contagem"]["alertas"]]
    assert "camera_indisponivel" in tipos, tipos
    assert doc["contagem"]["contagem_declarada"] == 3 and doc["contagem"]["divergencia"] is True
    return f"alertas {tipos}, divergencia registrada, validar.py OK"


def teste_camera_inexistente(tmp: Path) -> str:
    return _confere(_rodar(tmp / "nao_existe.mp4", tmp / "s1.json"))


def teste_video_corrompido(tmp: Path) -> str:
    ruim = tmp / "corrompido.mp4"
    ruim.write_bytes(b"isto nao e um video")
    return _confere(_rodar(ruim, tmp / "s2.json"))


def teste_avaria_sem_gabarito(tmp: Path) -> str:
    import cv2
    import numpy as np
    from triagem.__main__ import _medir_no_quadro
    video = tmp / "sem_gabarito.mp4"
    w = cv2.VideoWriter(str(video), cv2.VideoWriter_fourcc(*"mp4v"), 10, (640, 360))
    for _ in range(5):
        quadro = np.full((360, 640, 3), 200, np.uint8)
        cv2.circle(quadro, (320, 180), 20, (40, 40, 40), -1)  # uma "avaria", sem marcadores
        w.write(quadro)
    w.release()
    args = Namespace(cenital=str(video), px_por_mm=None)
    medida, motivo = _medir_no_quadro(args, {"id_avaria": "7001-P01-A1", "quadro_fim": 2})
    assert medida is None and "gabarito" in motivo, (medida, motivo)
    return f"sem medida, motivo: {motivo}"


if __name__ == "__main__":
    print("Testes de operacao degradada\n")
    falhas = 0
    with tempfile.TemporaryDirectory() as d:
        for nome, f in [("camera indisponivel (video inexistente)", teste_camera_inexistente),
                        ("video corrompido", teste_video_corrompido),
                        ("avaria sem gabarito", teste_avaria_sem_gabarito)]:
            try:
                print(f"  [ok]   {nome} — {f(Path(d))}")
            except Exception as e:  # noqa: BLE001
                falhas += 1
                print(f"  [FALHA] {nome}: {type(e).__name__}: {e}")
    print("\nTODOS PASSARAM" if not falhas else f"\n{falhas} FALHA(S)")
    sys.exit(1 if falhas else 0)
