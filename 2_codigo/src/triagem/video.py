"""
Leitura de vídeo e utilidades de quadro.

O OpenCV é importado dentro das funções para o pacote poder ser importado (e a
CLI exibir ajuda) mesmo em uma máquina onde ele ainda não foi instalado.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .contrato import sha256_arquivo


def _cv2():
    try:
        import cv2  # type: ignore
    except ImportError as e:  # pragma: no cover
        raise SystemExit(
            "OpenCV nao encontrado. Instale as dependencias do kit:\n"
            "    pip install -r kit/requirements.txt"
        ) from e
    return cv2


@dataclass
class InfoVideo:
    caminho: str
    sha256: str
    fps: float
    largura_px: int
    altura_px: int
    n_quadros: int

    @property
    def duracao_s(self) -> float:
        return self.n_quadros / self.fps if self.fps else 0.0

    def t_de(self, quadro: int) -> float:
        return quadro / self.fps if self.fps else 0.0


def abrir(caminho: str | Path) -> InfoVideo:
    """Lê metadados do vídeo e calcula o SHA-256 (o protocolo exige o hash)."""
    cv2 = _cv2()
    p = Path(caminho)
    if not p.exists():
        raise FileNotFoundError(f"video nao encontrado: {p}")
    cap = cv2.VideoCapture(str(p))
    if not cap.isOpened():
        raise ValueError(f"nao foi possivel abrir o video: {p}")
    fps = float(cap.get(cv2.CAP_PROP_FPS)) or 0.0
    largura = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    altura = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cap.release()
    return InfoVideo(str(p), sha256_arquivo(p), fps, largura, altura, n)


def nitidez(quadro) -> float:
    """Variância do Laplaciano — RF2 pede 'o quadro mais nítido'.

    Quanto maior, mais definida a borda. Serve para escolher, dentro da janela
    do gesto, o quadro que vira a prova visual da avaria.
    """
    cv2 = _cv2()
    cinza = cv2.cvtColor(quadro, cv2.COLOR_BGR2GRAY) if quadro.ndim == 3 else quadro
    return float(cv2.Laplacian(cinza, cv2.CV_64F).var())


def ler_quadro(cap, indice: int):
    """Lê um quadro específico (busca sequencial; suficiente para poucos saltos)."""
    cap.set(1, indice)  # CAP_PROP_POS_FRAMES
    ok, quadro = cap.read()
    return quadro if ok else None


def quadros(caminho: str | Path, passo: int = 1):
    """Itera (indice, t_s, quadro) do vídeo."""
    cv2 = _cv2()
    cap = cv2.VideoCapture(str(caminho))
    if not cap.isOpened():
        raise ValueError(f"nao foi possivel abrir o video: {caminho}")
    fps = float(cap.get(cv2.CAP_PROP_FPS)) or 30.0
    i = 0
    try:
        while True:
            ok, quadro = cap.read()
            if not ok:
                break
            if i % passo == 0:
                yield i, i / fps, quadro
            i += 1
    finally:
        cap.release()
