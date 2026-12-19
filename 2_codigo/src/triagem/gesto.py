"""
RF2 — detectar o gesto de avaria (dedo indicador circulando por 1 a 2 s).

O PDF sugere começar por uma HEURÍSTICA EXPLÍCITA sobre a série temporal da
ponta do dedo (laço fechado, raio, permanência) e só treinar um classificador
se ela não atingir 90% de captura e 5% de falsos positivos.

E é isso que está aqui. Antes de mexer nos limiares, faça o que o PDF manda:
PLOTE a trajetória da ponta do indicador durante um gesto e durante um
manuseio comum. A heurística costuma sair do gráfico.

Três sinais combinados (todos baratos):
  * LAÇO FECHADO  — a trajetória termina perto de onde começou
    (deslocamento líquido << caminho percorrido);
  * ÂNGULO ACUMULADO — um círculo fecha ~360°; manuseio comum vai e volta;
  * PERMANÊNCIA + RAIO — dura 0,8 a 2,5 s e mantém um raio pequeno e estável.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Gesto:
    t_inicio_s: float
    t_fim_s: float
    confianca: float
    centro_px: tuple[float, float]
    raio_px: float
    giro_graus: float
    fechamento: float

    @property
    def duracao_s(self) -> float:
        return self.t_fim_s - self.t_inicio_s


def _angulo_acumulado(pts: list[tuple[float, float]]) -> float:
    """Soma dos ângulos com sinal entre segmentos consecutivos, em graus."""
    total = 0.0
    for (x0, y0), (x1, y1), (x2, y2) in zip(pts, pts[1:], pts[2:]):
        v1 = (x1 - x0, y1 - y0)
        v2 = (x2 - x1, y2 - y1)
        n1 = math.hypot(*v1)
        n2 = math.hypot(*v2)
        if n1 < 1e-6 or n2 < 1e-6:
            continue
        cos = max(-1.0, min(1.0, (v1[0] * v2[0] + v1[1] * v2[1]) / (n1 * n2)))
        sen = (v1[0] * v2[1] - v1[1] * v2[0]) / (n1 * n2)
        total += math.degrees(math.atan2(sen, cos))
    return total


def _caminho(pts: list[tuple[float, float]]) -> float:
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


def _centro_e_raio(pts: list[tuple[float, float]]) -> tuple[tuple[float, float], float, float]:
    n = len(pts)
    cx = sum(p[0] for p in pts) / n
    cy = sum(p[1] for p in pts) / n
    dists = [math.hypot(p[0] - cx, p[1] - cy) for p in pts]
    raio = sum(dists) / n
    if raio < 1e-6:
        return (cx, cy), 0.0, 1.0
    desvio = (sum((d - raio) ** 2 for d in dists) / n) ** 0.5
    return (cx, cy), raio, desvio / raio


def pontuar_janela(pts: list[tuple[float, float]]) -> tuple[bool, float, float, float]:
    """Devolve (e_gesto, confianca, raio_px, giro_graus) para um trecho."""
    if len(pts) < 8:
        return False, 0.0, 0.0, 0.0
    caminho = _caminho(pts)
    if caminho < 1e-6:
        return False, 0.0, 0.0, 0.0
    deslocamento = math.dist(pts[0], pts[-1])
    fechamento = deslocamento / caminho          # 0 = volta ao início
    giro = _angulo_acumulado(pts)
    (_, _), raio, irregularidade = _centro_e_raio(pts)

    circulo = abs(giro) >= 300.0                 # ~360 graus
    fechado = fechamento <= 0.35
    estavel = irregularidade <= 0.55
    confianca = 0.0
    if circulo:
        confianca += 0.5 * min(1.0, abs(giro) / 360.0)
    if fechado:
        confianca += 0.3 * min(1.0, (0.35 - fechamento) / 0.35)
    if estavel:
        confianca += 0.2 * min(1.0, (0.55 - irregularidade) / 0.55)
    return (circulo and fechado and estavel), confianca, raio, giro


def detectar_gestos(pontos: list[tuple[float, float | None, float | None]],
                    fps: float, largura_px: int,
                    dur_min_s: float = 0.8, dur_max_s: float = 2.5,
                    raio_min_fracao: float = 0.010, raio_max_fracao: float = 0.35,
                    confianca_min: float = 0.55) -> list[Gesto]:
    """Detecta gestos circulares na trajetória da ponta do indicador.

    `pontos` = lista de (t_s, x, y); x/y podem ser None quando a mão não foi
    detectada naquele quadro.
    """
    validos = [(t, x, y) for t, x, y in pontos if x is not None and y is not None]
    if len(validos) < 8:
        return []

    raio_min = raio_min_fracao * largura_px
    raio_max = raio_max_fracao * largura_px
    # índice -> (t, x, y), assumindo amostragem regular
    candidatos: list[Gesto] = []
    passo = max(1, int(round(0.05 * fps)))
    n = len(validos)
    for dur in [dur_min_s + 0.1 * k for k in range(int((dur_max_s - dur_min_s) / 0.1) + 1)]:
        janela_n = int(round(dur * fps))
        if janela_n > n:
            continue
        for ini in range(0, n - janela_n + 1, passo):
            trecho = validos[ini:ini + janela_n]
            # exige continuidade temporal (sem buracos grandes)
            if trecho[-1][0] - trecho[0][0] > dur * 1.4:
                continue
            pts = [(x, y) for _, x, y in trecho]
            ok, conf, raio, giro = pontuar_janela(pts)
            if not ok or conf < confianca_min or not (raio_min <= raio <= raio_max):
                continue
            (cx, cy), _, _ = _centro_e_raio(pts)
            candidatos.append(Gesto(
                t_inicio_s=trecho[0][0], t_fim_s=trecho[-1][0],
                confianca=round(conf, 3), centro_px=(round(cx, 1), round(cy, 1)),
                raio_px=round(raio, 1), giro_graus=round(giro, 1),
                fechamento=round(math.dist(pts[0], pts[-1]) / max(1e-6, _caminho(pts)), 3),
            ))

    # suprime sobreposições: mantém o candidato de maior confiança de cada grupo
    candidatos.sort(key=lambda g: -g.confianca)
    escolhidos: list[Gesto] = []
    for c in candidatos:
        if all(c.t_fim_s <= e.t_inicio_s or c.t_inicio_s >= e.t_fim_s for e in escolhidos):
            escolhidos.append(c)
    escolhidos.sort(key=lambda g: g.t_inicio_s)
    return escolhidos


# --------------------------------------------------------------------------
# Extração da trajetória com MediaPipe (Tasks API)
# --------------------------------------------------------------------------
MODELO_PADRAO = "modelos/hand_landmarker.task"
MODELO_ALTERNATIVO = "bases/modelos/hand_landmarker.task"
URL_MODELO = ("https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
              "hand_landmarker/float16/1/hand_landmarker.task")
INDICE_PONTA_INDICADOR = 8   # modelo de 21 pontos: 8 = ponta do indicador

# Tamanho oficial do bundle (float16/1) — usado para avisar se o download veio torto.
TAMANHO_MODELO_ESPERADO = 7_819_105


def caminho_modelo(modelo: str | Path | None = None) -> Path:
    """Localiza o `hand_landmarker.task`.

    Procura, nesta ordem: o caminho explícito, `bases/modelos/` (onde o
    `scripts/baixar_modelos.py` grava) e `modelos/` na raiz do projeto.
    """
    raiz = Path(__file__).resolve().parents[2]
    if modelo:
        p = Path(modelo)
        if p.exists():
            return p
        raise RuntimeError(f"modelo informado em --modelo nao existe: {p}")
    for relativo in (MODELO_ALTERNATIVO, MODELO_PADRAO):
        p = raiz / relativo
        if p.exists():
            return p
    raise RuntimeError(
        "modelo do Hand Landmarker nao encontrado.\n"
        "baixe com:\n"
        "    python scripts/baixar_modelos.py\n"
        f"ou manualmente:\n"
        f"    curl -L -o {MODELO_ALTERNATIVO} {URL_MODELO}"
    )


def trajetoria_indicador(caminho_video: str, passo: int = 1,
                         max_quadros: int | None = None,
                         modelo: str | Path | None = None
                         ) -> tuple[list[tuple[float, float | None, float | None]], float, int]:
    """Extrai (t_s, x, y) da ponta do indicador com o MediaPipe Hand Landmarker.

    Usa a **Tasks API** (`mediapipe.tasks.python.vision`), que é a única que
    existe a partir do MediaPipe 1.x — a API antiga `mp.solutions.hands` foi
    **removida** e quebra com `No module named 'mediapipe.python'`.
    """
    try:
        import mediapipe as mpp  # type: ignore
        from mediapipe.tasks.python import BaseOptions, vision  # type: ignore
    except ImportError as e:
        raise RuntimeError("mediapipe nao instalado (necessario para o RF2):\n"
                           "    pip install mediapipe") from e

    from .video import _cv2

    cv2 = _cv2()
    modelo_path = caminho_modelo(modelo)
    captura = cv2.VideoCapture(str(caminho_video))
    if not captura.isOpened():
        raise ValueError(f"nao foi possivel abrir o video: {caminho_video}")
    fps = float(captura.get(cv2.CAP_PROP_FPS)) or 30.0
    largura = int(captura.get(cv2.CAP_PROP_FRAME_WIDTH))
    altura = int(captura.get(cv2.CAP_PROP_FRAME_HEIGHT))

    opcoes = vision.HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(modelo_path)),
        running_mode=vision.RunningMode.VIDEO,
        num_hands=1,
        min_hand_detection_confidence=0.5,
        min_tracking_confidence=0.5,
    )
    pontos: list[tuple[float, float | None, float | None]] = []
    with vision.HandLandmarker.create_from_options(opcoes) as maos:
        i = 0
        while True:
            ok, quadro = captura.read()
            if not ok:
                break
            if i % passo == 0:
                t_s = i / fps
                rgb = cv2.cvtColor(quadro, cv2.COLOR_BGR2RGB)
                imagem = mpp.Image(image_format=mpp.ImageFormat.SRGB, data=rgb)
                res = maos.detect_for_video(imagem, int(round(t_s * 1000)))
                x = y = None
                if res.hand_landmarks:
                    ponta = res.hand_landmarks[0][INDICE_PONTA_INDICADOR]
                    x, y = ponta.x * largura, ponta.y * altura
                pontos.append((t_s, x, y))
            i += 1
            if max_quadros and i >= max_quadros:
                break
    captura.release()
    return pontos, fps, largura


# --------------------------------------------------------------------------
# RF2 de ponta a ponta: trajetória -> gestos -> avarias presas às peças
# --------------------------------------------------------------------------
def _quadro_mais_nitido(caminho_video: str, i_ini: int, i_fim: int):
    """Dentro da janela do gesto, o quadro mais nítido (variância do Laplaciano)."""
    from .video import _cv2, nitidez

    cv2 = _cv2()
    captura = cv2.VideoCapture(str(caminho_video))
    if not captura.isOpened():
        return None, None
    melhor_i, melhor_v = None, -1.0
    try:
        captura.set(cv2.CAP_PROP_POS_FRAMES, int(i_ini))
        i = int(i_ini)
        while i <= int(i_fim):
            ok, quadro = captura.read()
            if not ok:
                break
            v = nitidez(quadro)
            if v > melhor_v:
                melhor_i, melhor_v = i, v
            i += 1
    finally:
        captura.release()
    return melhor_i, (None if melhor_v < 0 else round(melhor_v, 1))


def _peca_da_janela(pecas: list[dict], t_s: float) -> dict | None:
    """Peça cuja janela [entrada, confirmação] contém `t_s` (a mais estreita)."""
    dentro = [p for p in pecas
              if p["t_entrada_analise_s"] <= t_s
              and (p.get("t_confirmacao_s") is None or t_s <= p["t_confirmacao_s"])]
    if dentro:
        return min(dentro, key=lambda p: (p.get("t_confirmacao_s") or float("inf"))
                   - p["t_entrada_analise_s"])
    antes = [p for p in pecas if p["t_entrada_analise_s"] <= t_s]
    return max(antes, key=lambda p: p["t_entrada_analise_s"]) if antes else None


def detectar_avarias(caminho_video: str, pecas: list[dict], passo: int = 1,
                     max_quadros: int | None = None, modelo: str | Path | None = None,
                     fps: float | None = None) -> dict[str, list[dict]]:
    """RF2 de ponta a ponta: trajetória -> gestos -> avarias presas às peças.

    Devolve `{id_peca: [avaria, ...]}`, no formato que o `__main__` consome.
    Cada avaria carrega a janela do gesto e o **quadro mais nítido**, que vira a
    prova visual da peça e o quadro em que o RF3 mede.
    """
    pontos, fps_video, largura = trajetoria_indicador(
        caminho_video, passo=passo, max_quadros=max_quadros, modelo=modelo)
    fps = fps or fps_video
    gestos = detectar_gestos(pontos, fps, largura)

    por_peca: dict[str, list[dict]] = {}
    contador: dict[str, int] = {}
    for g in gestos:
        alvo = _peca_da_janela(pecas, 0.5 * (g.t_inicio_s + g.t_fim_s))
        if alvo is None:
            continue
        id_peca = alvo["id_peca"]
        contador[id_peca] = contador.get(id_peca, 0) + 1
        q_ini = int(round(g.t_inicio_s * fps))
        q_fim = int(round(g.t_fim_s * fps))
        q_nitido, nit = _quadro_mais_nitido(caminho_video, q_ini, q_fim)
        por_peca.setdefault(id_peca, []).append({
            "id_avaria": f"{id_peca}-A{contador[id_peca]}",
            "tipo": "outro",      # o tipo real vem da segmentação/rótulo da equipe
            "t_inicio_s": round(g.t_inicio_s, 3),
            "t_fim_s": round(g.t_fim_s, 3),
            "quadro_inicio": q_ini,
            "quadro_fim": q_nitido if q_nitido is not None else q_fim,
            "nitidez": nit,
            "confianca": g.confianca,
            "raio_px": g.raio_px,
            "giro_graus": g.giro_graus,
        })
    return por_peca
