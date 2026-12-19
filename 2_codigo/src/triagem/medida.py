"""
RF3 — medir a avaria em milímetros pela escala do gabarito.

Pipeline (o mesmo do `kit/medir_avaria.ipynb`, que é o ponto de partida sugerido):
    marcadores ArUco -> homografia -> janela retificada -> segmentação -> medida em mm

A geometria do gabarito NÃO é recopiada aqui: ela é importada de
`kit/gerar_gabarito.py`, que é a fonte única da verdade (o kit é explícito:
"não existe uma segunda cópia das medidas para divergir da primeira").

O ERRO DE REPROJEÇÃO é devolvido como medida de confiança: quando ele é grande,
a medida não merece crédito.
"""
from __future__ import annotations

import importlib.util
from dataclasses import dataclass
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent.parent
KIT = RAIZ / "kit"


def _cv2():
    try:
        import cv2  # type: ignore
    except ImportError as e:  # pragma: no cover
        raise SystemExit(
            "OpenCV nao encontrado. Instale as dependencias do kit:\n"
            "    pip install -r kit/requirements.txt"
        ) from e
    return cv2


def _geometria_do_kit():
    """Carrega kit/gerar_gabarito.py sem depender de empacotamento."""
    caminho = KIT / "gerar_gabarito.py"
    if not caminho.exists():
        raise FileNotFoundError(f"nao encontrei a geometria do gabarito em {caminho}")
    spec = importlib.util.spec_from_file_location("gerar_gabarito", caminho)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@dataclass
class ResultadoMedida:
    comprimento_mm: float
    largura_mm: float
    area_mm2: float
    erro_reprojecao_mm: float
    n_marcadores: int
    confiavel: bool
    mascara: "np.ndarray | None" = None
    janela: "np.ndarray | None" = None
    motivo: str = ""  # preenchido quando a medida nao e confiavel


def detectar_marcadores(quadro, dicionario=None):
    """Detecta os ArUco do gabarito (DICT_4X4_50, ids 0..3)."""
    cv2 = _cv2()
    g = _geometria_do_kit()
    dic = cv2.aruco.getPredefinedDictionary(dicionario if dicionario is not None
                                            else g.DICIONARIO)
    detector = cv2.aruco.ArucoDetector(dic, cv2.aruco.DetectorParameters())
    cantos, ids, _ = detector.detectMarkers(quadro)
    if ids is None:
        return {}, g
    return {int(i): c[0] for i, c in zip(ids.flatten(), cantos)}, g


def _homografia(cantos_px: dict, g) -> tuple["np.ndarray", float, int]:
    """Homografia px -> mm usando os cantos dos marcadores. Erro em mm."""
    cv2 = _cv2()
    mm = g.pontos_marcadores_mm()
    origem_px, destino_mm = [], []
    for i in sorted(mm):
        if i in cantos_px:
            origem_px.append(cantos_px[i])
            destino_mm.append(mm[i])
    if len(origem_px) < 4:
        return None, float("inf"), len(origem_px)
    pts_px = np.concatenate(origem_px, axis=0).astype(np.float64)
    pts_mm = np.concatenate(destino_mm, axis=0).astype(np.float64)
    H, _ = cv2.findHomography(pts_px, pts_mm, cv2.RANSAC, 3.0)
    if H is None:
        return None, float("inf"), len(origem_px)
    # erro de reprojecao: leva mm -> px com a inversa e compara com o detectado
    Hi = np.linalg.inv(H)
    proj = cv2.perspectiveTransform(pts_mm.reshape(-1, 1, 2), Hi).reshape(-1, 2)
    erro_px = np.linalg.norm(proj - pts_px, axis=1).mean()
    # converte erro de px para mm usando a escala local (1 px ~ 1/||H|| em mm)
    escala_px_mm = np.linalg.norm(H[:, :2], axis=0).mean()  # mm por px (aprox.)
    return H, float(erro_px * escala_px_mm), len(origem_px)


def retificar(quadro, H, g, janela_min_mm: float, janela_max_mm: float, px_por_mm: float = 10.0):
    """Recorta e retifica a janela vazada do gabarito, já em mm."""
    cv2 = _cv2()
    lado_px = int(round((janela_max_mm - janela_min_mm) * px_por_mm))
    # mapeia a janela em mm para a imagem de destino
    destino = np.array([
        [0.0, 0.0],
        [lado_px - 1.0, 0.0],
        [lado_px - 1.0, lado_px - 1.0],
        [0.0, lado_px - 1.0],
    ], dtype=np.float64)
    fonte = np.array([
        [janela_min_mm, janela_min_mm],
        [janela_max_mm, janela_min_mm],
        [janela_max_mm, janela_max_mm],
        [janela_min_mm, janela_max_mm],
    ], dtype=np.float64)
    Hi = np.linalg.inv(H)  # mm -> px
    pts_px = cv2.perspectiveTransform(fonte.reshape(-1, 1, 2), Hi).reshape(-1, 2)
    M = cv2.getPerspectiveTransform(pts_px.astype(np.float32), destino.astype(np.float32))
    return cv2.warpPerspective(quadro, M, (lado_px, lado_px)), lado_px


def segmentar_avaria(janela, px_por_mm: float = 10.0):
    """Segmenta a região danificada dentro da janela retificada.

    Baseline EXPLICÁVEL: Otsu local + morfologia + maior componente.
    O sintético do kit é otimista; aqui é onde o trabalho de verdade começa.
    """
    cv2 = _cv2()
    cinza = cv2.cvtColor(janela, cv2.COLOR_BGR2GRAY) if janela.ndim == 3 else janela
    cinza = cv2.GaussianBlur(cinza, (5, 5), 0)
    _, binaria = cv2.threshold(cinza, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    nucleo = np.ones((3, 3), np.uint8)
    binaria = cv2.morphologyEx(binaria, cv2.MORPH_OPEN, nucleo, iterations=2)
    binaria = cv2.morphologyEx(binaria, cv2.MORPH_CLOSE, nucleo, iterations=2)
    contornos, _ = cv2.findContours(binaria, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contornos:
        return None, None
    maior = max(contornos, key=cv2.contourArea)
    if cv2.contourArea(maior) < 0.0005 * janela.shape[0] * janela.shape[1]:
        return None, None  # pequeno demais para ser avaria
    mascara = np.zeros_like(binaria)
    cv2.drawContours(mascara, [maior], -1, 255, -1)
    caixa = cv2.minAreaRect(maior)
    (_, _), (lado_a, lado_b), _ = caixa
    comprimento = max(lado_a, lado_b) / px_por_mm
    largura = min(lado_a, lado_b) / px_por_mm
    return (comprimento, largura), mascara


def medir(quadro, px_por_mm: float = 10.0, erro_max_mm: float = 1.0) -> ResultadoMedida:
    """Mede a avaria num quadro onde o gabarito está visível e plano."""
    cantos_px, g = detectar_marcadores(quadro)
    H, erro_mm, n = _homografia(cantos_px, g)
    if H is None:
        return ResultadoMedida(0.0, 0.0, 0.0, float("inf"), n, False,
                               motivo=f"gabarito insuficiente: {n} marcador(es) visivel(is) (minimo 4)")
    janela, lado_px = retificar(quadro, H, g, g.JANELA_MIN_MM, g.JANELA_MAX_MM, px_por_mm)
    medida, mascara = segmentar_avaria(janela, px_por_mm)
    if medida is None:
        return ResultadoMedida(0.0, 0.0, 0.0, erro_mm, n, False,
                               janela=janela, motivo="nao segmentei avaria dentro da janela")
    comprimento, largura = medida
    confiavel = erro_mm <= erro_max_mm and largura_medivel(largura, px_por_mm)
    return ResultadoMedida(
        comprimento_mm=round(comprimento, 2),
        largura_mm=round(largura, 2),
        area_mm2=round(comprimento * largura, 2),
        erro_reprojecao_mm=round(erro_mm, 3),
        n_marcadores=n,
        confiavel=confiavel,
        mascara=mascara,
        janela=janela,
        motivo="" if confiavel else (
            f"erro de reprojecao {erro_mm:.2f} mm acima de {erro_max_mm} mm"
            if erro_mm > erro_max_mm else ""
        ),
    )


def largura_medivel(largura_mm: float, px_por_mm: float) -> bool:
    """Aviso físico do kit: a avaria pequena é onde o método quebra.

    O kit mediu, para largura dentro de 10% no pior caso:
      1,6 px/mm -> 4,8 mm     (camara cenital cobrindo 1,2 m em 1080p)
      3,2 px/mm -> 3,6 mm
    Interpolamos linearmente entre esses dois pontos (piso de 1 mm).
    """
    limite = 4.8 - 0.75 * (px_por_mm - 1.6)
    limite = max(1.0, limite)
    return largura_mm >= limite
