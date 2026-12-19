"""
RF1 — contar as peças do rol na câmera cenital.

A bancada tem três zonas marcadas com fita: ENTRADA -> ANÁLISE -> SAÍDA.
A confirmação de uma peça é a passagem de ANÁLISE para SAÍDA.

Estratégia (explicável, roda em CPU):
  1. as zonas são três faixas verticais; você calibra as fronteiras uma vez
     (por fração do quadro ou clicando nos cantos);
  2. subtração de fundo (MOG2) + morfologia + componentes conexos -> blobs;
  3. rastreamento simples por centroide mais próximo -> identidade da peça;
  4. eventos: entra em ANÁLISE, sai para SAÍDA (confirmação).
  5. alerta se duas peças ocupam ANÁLISE ao mesmo tempo (novo antes da
     confirmação) — o sistema ALERTA e não bloqueia.

Limite honesto: peças sobrepostas e a mão na frente do quadro quebram o
rastreador por centroide. Isso entra no relatório como limitação.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from .linha_tempo import LinhaDoTempo


def _cv2():
    try:
        import cv2  # type: ignore
    except ImportError as e:  # pragma: no cover
        raise SystemExit("OpenCV nao encontrado. pip install -r kit/requirements.txt") from e
    return cv2


@dataclass
class Zonas:
    """Três faixas verticais. `x` em fração da largura (0..1)."""
    x_fim_entrada: float = 0.35
    x_fim_analise: float = 0.70

    def zona_de(self, x_px: float, largura_px: int) -> str:
        f = x_px / largura_px
        if f < self.x_fim_entrada:
            return "entrada"
        if f < self.x_fim_analise:
            return "analise"
        return "saida"


@dataclass
class Rastro:
    """Uma peça acompanhada quadro a quadro."""
    id_rastro: int
    x: float
    y: float
    x_inicial: float
    quadro_inicial: int
    t_inicial: float
    zona: str = "entrada"
    quadro_entrada_analise: int | None = None
    t_entrada_analise: float | None = None
    quadro_confirmacao: int | None = None
    t_confirmacao: float | None = None
    ultimo_quadro_visto: int = 0
    historico: list = field(default_factory=list)

    @property
    def ativo(self) -> bool:
        return self.quadro_confirmacao is None


class Rastreador:
    """Rastreamento por centroide mais próximo — simples e explicável."""

    def __init__(self, dist_max_px: float = 140.0, quadros_para_esquecer: int = 25):
        self.dist_max = dist_max_px
        self.esquecer = quadros_para_esquecer
        self.rastros: list[Rastro] = []
        self._proximo_id = 1

    def atualizar(self, blobs: list[tuple[float, float]], indice: int, t_s: float) -> None:
        usados = set()
        for r in self.rastros:
            if indice - r.ultimo_quadro_visto > self.esquecer:
                continue
            melhor, melhor_d = None, self.dist_max
            for k, (x, y) in enumerate(blobs):
                if k in usados:
                    continue
                d = math.hypot(x - r.x, y - r.y)
                if d < melhor_d:
                    melhor, melhor_d = k, d
            if melhor is not None:
                x, y = blobs[melhor]
                usados.add(melhor)
                r.x, r.y = x, y
                r.ultimo_quadro_visto = indice
                r.historico.append((indice, t_s, x, y))
        for k, (x, y) in enumerate(blobs):
            if k in usados:
                continue
            self.rastros.append(Rastro(
                id_rastro=self._proximo_id, x=x, y=y, x_inicial=x,
                quadro_inicial=indice, t_inicial=t_s, ultimo_quadro_visto=indice,
                historico=[(indice, t_s, x, y)],
            ))
            self._proximo_id += 1


def _blobs(quadro, fundo_mog, area_min_px: float, largura: int, altura: int) -> list[tuple[float, float]]:
    cv2 = _cv2()
    cinza = cv2.cvtColor(quadro, cv2.COLOR_BGR2GRAY)
    cinza = cv2.GaussianBlur(cinza, (7, 7), 0)
    mascara = fundo_mog.apply(cinza)
    _, mascara = cv2.threshold(mascara, 200, 255, cv2.THRESH_BINARY)
    nucleo = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    mascara = cv2.morphologyEx(mascara, cv2.MORPH_OPEN, nucleo, iterations=2)
    mascara = cv2.morphologyEx(mascara, cv2.MORPH_CLOSE, nucleo, iterations=3)
    contornos, _ = cv2.findContours(mascara, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    saida = []
    for c in contornos:
        if cv2.contourArea(c) < area_min_px:
            continue
        M = cv2.moments(c)
        if M["m00"] == 0:
            continue
        saida.append((M["m10"] / M["m00"], M["m01"] / M["m00"]))
    return saida


def detectar(caminho_video: str, zonas: Zonas | None = None, area_min_fracao: float = 0.004,
             passo: int = 1, codigo_rol: str = "") -> LinhaDoTempo:
    """Percorre o vídeo cenital e devolve a linha do tempo detectada (RF1)."""
    cv2 = _cv2()
    zonas = zonas or Zonas()
    cap = cv2.VideoCapture(str(caminho_video))
    if not cap.isOpened():
        raise ValueError(f"nao foi possivel abrir o video: {caminho_video}")
    fps = float(cap.get(cv2.CAP_PROP_FPS)) or 30.0
    largura = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    altura = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    area_min = area_min_fracao * largura * altura

    fundo = cv2.createBackgroundSubtractorMOG2(history=300, varThreshold=36, detectShadows=True)
    rastreador = Rastreador(dist_max_px=0.12 * largura, quadros_para_esquecer=int(1.0 * fps))
    alertas: list[dict] = []
    analise_ocupada: Rastro | None = None

    indice = 0
    try:
        while True:
            ok, quadro = cap.read()
            if not ok:
                break
            if indice % passo == 0:
                t_s = indice / fps
                bs = _blobs(quadro, fundo, area_min, largura, altura)
                # remove sombras/ruido: mantem os maiores blobs
                bs = bs[:8]
                rastreador.atualizar(bs, indice, t_s)
                for r in rastreador.rastros:
                    if indice != r.ultimo_quadro_visto:
                        continue
                    zona = zonas.zona_de(r.x, largura)
                    if zona == "analise" and r.t_entrada_analise is None:
                        r.t_entrada_analise, r.quadro_entrada_analise = t_s, indice
                        r.zona = "analise"
                        if analise_ocupada is not None and analise_ocupada.ativo:
                            alertas.append({
                                "tipo": "nova_peca_antes_da_confirmacao",
                                "t_s": t_s,
                                "id_peca": None,
                                "detalhe": (f"novo rastro #{r.id_rastro} entrou na analise enquanto "
                                            f"#{analise_ocupada.id_rastro} ainda nao confirmava"),
                            })
                        analise_ocupada = r
                    elif zona == "saida" and r.t_entrada_analise is not None and r.t_confirmacao is None:
                        r.t_confirmacao, r.quadro_confirmacao = t_s, indice
                        r.zona = "saida"
                        if analise_ocupada is r:
                            analise_ocupada = None
            indice += 1
    finally:
        cap.release()

    pecas = []
    for i, r in enumerate(sorted(
            (r for r in rastreador.rastros if r.t_entrada_analise is not None),
            key=lambda r: r.t_entrada_analise), start=1):
        id_peca = f"{codigo_rol}-P{i:02d}" if codigo_rol else f"P{i:02d}"
        pecas.append({
            "id_peca": id_peca,
            "sequencia": i,
            "t_entrada_analise_s": float(r.t_entrada_analise),
            "t_confirmacao_s": (None if r.t_confirmacao is None else float(r.t_confirmacao)),
            # índices de quadro: é com eles que a prova visual da peça é extraída
            "quadro_entrada_analise": r.quadro_entrada_analise,
            "quadro_confirmacao": r.quadro_confirmacao,
        })
    lt = LinhaDoTempo(codigo_rol, pecas, alertas=alertas)
    return lt
