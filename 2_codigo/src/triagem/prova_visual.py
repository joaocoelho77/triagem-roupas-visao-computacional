"""
Prova visual — o quadro que vira evidência.

O PDF trata a prova visual como diferencial (critério 7): "foto por peça, avaria
com medida em mm e registro com hash transformam a palavra da loja em evidência".

Este módulo tira o marcador `sem_foto.jpg` do JSON: extrai o quadro real do vídeo
cenital, grava em JPEG e devolve o objeto `imagem` do contrato — com SHA-256,
índice do quadro, instante e nitidez (variância do Laplaciano).

Dois modos:

  * `foto_de_quadro(...)`  — um quadro específico (é o quadro mais nítido do
    gesto que o RF2 já escolheu);
  * `foto_mais_nitida(...)` — varre a janela de análise da peça e escolhe o
    quadro mais nítido dela.

O arquivo é gravado em `<destino_dir>/<prefixo>/<nome>`; no JSON o campo
`arquivo` fica `<prefixo>/<nome>`, o mesmo estilo de `fonte.video_cenital`.
"""
from __future__ import annotations

from pathlib import Path

from .contrato import imagem_de_arquivo
from .video import _cv2, nitidez


def _abrir(caminho_video: str | Path):
    cv2 = _cv2()
    captura = cv2.VideoCapture(str(caminho_video))
    if not captura.isOpened():
        return None, None
    return cv2, captura


def _gravar(frame, destino: Path, qualidade: int) -> None:
    cv2 = _cv2()
    destino.parent.mkdir(parents=True, exist_ok=True)
    if not cv2.imwrite(str(destino), frame, [int(cv2.IMWRITE_JPEG_QUALITY), int(qualidade)]):
        raise RuntimeError(f"falha ao gravar a imagem: {destino}")


def _montar(destino: Path, quadro: int, fps: float, nitidez_valor, prefixo: str, nome: str) -> dict:
    t_s = float(quadro) / fps if fps else 0.0
    return imagem_de_arquivo(
        destino, quadro, t_s, nitidez_valor, arquivo_no_json=f"{prefixo}/{nome}"
    )


def foto_de_quadro(
    caminho_video: str | Path,
    indice: int,
    *,
    fps: float,
    destino_dir: str | Path,
    prefixo: str,
    nome: str,
    nitidez_valor: float | None = None,
    qualidade: int = 92,
) -> dict | None:
    """Extrai o quadro `indice` e devolve o objeto `imagem` do contrato."""
    cv2, captura = _abrir(caminho_video)
    if captura is None:
        return None
    try:
        captura.set(cv2.CAP_PROP_POS_FRAMES, int(indice))
        ok, frame = captura.read()
    finally:
        captura.release()
    if not ok or frame is None:
        return None
    if nitidez_valor is None:
        nitidez_valor = round(nitidez(frame), 1)
    destino = Path(destino_dir) / prefixo / nome
    _gravar(frame, destino, qualidade)
    return _montar(destino, int(indice), fps, nitidez_valor, prefixo, nome)


def foto_mais_nitida(
    caminho_video: str | Path,
    i_ini: int,
    i_fim: int | None,
    *,
    fps: float,
    destino_dir: str | Path,
    prefixo: str,
    nome: str,
    qualidade: int = 92,
) -> dict | None:
    """Grava o quadro mais nítido da janela `[i_ini, i_fim]` e devolve o `imagem`."""
    cv2, captura = _abrir(caminho_video)
    if captura is None:
        return None
    if i_fim is None or int(i_fim) < int(i_ini):
        i_fim = int(i_ini)
    melhor_i, melhor_frame, melhor_v = None, None, -1.0
    try:
        captura.set(cv2.CAP_PROP_POS_FRAMES, int(i_ini))
        i = int(i_ini)
        while i <= int(i_fim):
            ok, frame = captura.read()
            if not ok:
                break
            v = nitidez(frame)
            if v > melhor_v:
                melhor_i, melhor_frame, melhor_v = i, frame, v
            i += 1
    finally:
        captura.release()
    if melhor_frame is None or melhor_i is None:
        return None
    destino = Path(destino_dir) / prefixo / nome
    _gravar(melhor_frame, destino, qualidade)
    return _montar(destino, melhor_i, fps, round(melhor_v, 1), prefixo, nome)


def quadro_mais_nitido(caminho_video: str | Path, i_ini: int, i_fim: int) -> tuple[int | None, float | None]:
    """Só o índice e a nitidez do quadro mais nítido da janela (sem gravar nada)."""
    cv2, captura = _abrir(caminho_video)
    if captura is None:
        return None, None
    melhor_i, melhor_v = None, -1.0
    try:
        captura.set(cv2.CAP_PROP_POS_FRAMES, int(i_ini))
        i = int(i_ini)
        while i <= int(i_fim):
            ok, frame = captura.read()
            if not ok:
                break
            v = nitidez(frame)
            if v > melhor_v:
                melhor_i, melhor_v = i, v
            i += 1
    finally:
        captura.release()
    return melhor_i, (None if melhor_v < 0 else round(melhor_v, 1))
