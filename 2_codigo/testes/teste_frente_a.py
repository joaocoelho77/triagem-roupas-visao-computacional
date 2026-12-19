"""Testes da Frente A — rodam sem pytest.

    cd Projeto_CFTV_Lavanderia
    source ativar.sh
    python testes/teste_frente_a.py

Cobre o que é fácil de quebrar sem ninguém perceber:

  * RF1 — a linha do tempo sai de um vídeo sintético (zonas + rastreamento);
  * RF2 — a heurística do gesto circular ACERTA um círculo e REJEITA um vaivém;
  * RF2 — a associação gesto -> peça usa a janela de análise;
  * RF2 — o MediaPipe roda de ponta a ponta no vídeo (sem mão, não deve explodir);
  * contrato — a CLI gera JSON que passa no `kit/validar.py`.
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

FALHAS: list[str] = []
TEMPORARIO = RAIZ / "testes" / "_tmp"
VIDEO = TEMPORARIO / "rol_9002_cenital.mp4"


def checa(nome: str, fn):
    try:
        info = fn()
        print(f"  [ok]   {nome}" + (f" — {info}" if info else ""))
    except Exception as e:  # noqa: BLE001
        FALHAS.append(nome)
        print(f"  [FALHA] {nome}: {type(e).__name__}: {e}")


# ---------------------------------------------------------------- utilidades
def _circulo(n: int = 60, fps: float = 30.0, raio: float = 60.0,
             centro: tuple[float, float] = (640.0, 360.0), voltas: float = 1.0):
    cx, cy = centro
    return [((i / fps),
             cx + raio * math.cos(2 * math.pi * voltas * i / n),
             cy + raio * math.sin(2 * math.pi * voltas * i / n))
            for i in range(n + 1)]


def _vaivem(n: int = 60, fps: float = 30.0):
    pts = []
    for i in range(n + 1):
        x = 400.0 + (200.0 * (i / (n / 2)) if i <= n / 2 else 200.0 * (2 - i / (n / 2)))
        pts.append((i / fps, x, 360.0))
    return pts


def _video_sintetico() -> Path:
    """Vídeo com fundo liso e uma 'peça' atravessando ENTRADA -> ANÁLISE -> SAÍDA."""
    import cv2
    import numpy as np

    TEMPORARIO.mkdir(parents=True, exist_ok=True)
    largura, altura, fps, n = 1280, 720, 30, 240
    escritor = cv2.VideoWriter(str(VIDEO), cv2.VideoWriter_fourcc(*"mp4v"),
                               fps, (largura, altura))
    assert escritor.isOpened(), "VideoWriter nao abriu (codec mp4v indisponivel?)"
    for i in range(n):
        quadro = np.full((altura, largura, 3), 200, np.uint8)
        for frac in (0.35, 0.70):                    # fronteiras das zonas
            cv2.line(quadro, (int(frac * largura), 0), (int(frac * largura), altura),
                     (170, 170, 170), 2)
        if i >= 30:                                  # a peça entra depois do fundo estabilizar
            frac = 0.05 + 0.90 * (i - 30) / (n - 40)
            cx, cy = int(frac * largura), int(altura / 2 + 20 * math.sin(i / 12))
            cv2.ellipse(quadro, (cx, cy), (70, 50), 0, 0, 360, (60, 60, 60), -1)
        escritor.write(quadro)
    escritor.release()
    return VIDEO


# -------------------------------------------------------------------- testes
def teste_circulo_detectado():
    from triagem.gesto import detectar_gestos

    gestos = detectar_gestos(_circulo(), fps=30.0, largura_px=1280)
    assert gestos, "a heuristica nao detectou um circulo sintetico"
    g = gestos[0]
    assert abs(g.giro_graus) >= 300, f"giro baixo para um circulo: {g.giro_graus}"
    assert g.confianca >= 0.55, f"confianca baixa: {g.confianca}"
    return f"1 gesto, giro {g.giro_graus}°, confianca {g.confianca}"


def teste_vaivem_rejeitado():
    from triagem.gesto import detectar_gestos

    gestos = detectar_gestos(_vaivem(), fps=30.0, largura_px=1280)
    assert not gestos, f"falso positivo: {len(gestos)} gesto(s) num vaivem reto"
    return "0 falsos positivos"


def teste_associacao():
    from triagem.gesto import _peca_da_janela

    pecas = [
        {"id_peca": "9002-P01", "t_entrada_analise_s": 5.0, "t_confirmacao_s": 12.0},
        {"id_peca": "9002-P02", "t_entrada_analise_s": 13.0, "t_confirmacao_s": 20.0},
    ]
    assert _peca_da_janela(pecas, 8.0)["id_peca"] == "9002-P01"
    assert _peca_da_janela(pecas, 16.5)["id_peca"] == "9002-P02"
    assert _peca_da_janela(pecas, 12.5)["id_peca"] == "9002-P01"  # buraco -> peca anterior
    return "P01/P02/fallback ok"


def teste_avarias_por_gesto():
    """Valida a ponte gesto -> avaria sem precisar de um vídeo com mão de verdade."""
    from triagem import gesto as mod_gesto

    pecas = [{"id_peca": "9002-P01", "t_entrada_analise_s": 0.0, "t_confirmacao_s": 10.0}]
    orig_traj, orig_nit = mod_gesto.trajetoria_indicador, mod_gesto._quadro_mais_nitido
    mod_gesto.trajetoria_indicador = lambda *a, **k: (_circulo(), 30.0, 1280)
    mod_gesto._quadro_mais_nitido = lambda *a, **k: (42, 123.4)
    try:
        avarias = mod_gesto.detectar_avarias("inexistente.mp4", pecas)
    finally:
        mod_gesto.trajetoria_indicador, mod_gesto._quadro_mais_nitido = orig_traj, orig_nit
    assert "9002-P01" in avarias, f"gesto nao foi preso a peca: {avarias}"
    a = avarias["9002-P01"][0]
    assert a["id_avaria"] == "9002-P01-A1"
    assert a["quadro_fim"] == 42, "nao usou o quadro mais nitido"
    assert a["tipo"] in {"furo", "mancha", "rasgo", "fio_puxado", "desbotamento",
                         "botao_faltando", "outro"}
    return f"{a['id_avaria']} no quadro {a['quadro_fim']}"


def teste_rf1_linha_do_tempo():
    from triagem.zonas import Zonas, detectar

    video = _video_sintetico()
    lt = detectar(video, zonas=Zonas(), passo=1, codigo_rol="9002")
    assert len(lt) >= 1, "RF1 nao detectou nenhuma peca no video sintetico"
    p = lt.pecas[0]
    assert p["t_entrada_analise_s"] is not None, "sem t_entrada_analise"
    assert p["t_confirmacao_s"] is not None, "sem t_confirmacao"
    assert p["t_confirmacao_s"] > p["t_entrada_analise_s"]
    return f"{len(lt)} peca(s), confirmacao em {p['t_confirmacao_s']:.1f}s"


def teste_mediapipe_no_video():
    from triagem.gesto import trajetoria_indicador

    video = _video_sintetico()
    pontos, fps, largura = trajetoria_indicador(video, passo=1, max_quadros=12)
    assert fps > 0 and largura > 0
    assert pontos, "nenhum ponto devolvido"
    return f"{len(pontos)} quadro(s), {fps:.0f} fps, {largura}px (sem mao no video)"


def teste_foto_de_quadro():
    from triagem.prova_visual import foto_de_quadro

    video = _video_sintetico()
    img = foto_de_quadro(video, 100, fps=30.0, destino_dir=TEMPORARIO / "imagens",
                         prefixo="rol_9002", nome="P01-A1.jpg")
    assert img is not None, "nao extraiu a foto"
    assert img["quadro"] == 100, f"quadro errado: {img['quadro']}"
    assert img["nitidez"] is not None and img["nitidez"] > 0
    assert (TEMPORARIO / "imagens" / img["arquivo"]).is_file(), "o JPEG nao foi gravado"
    return f"quadro {img['quadro']}, nitidez {img['nitidez']}, hash {img['sha256'][:8]}"


def teste_prova_visual_no_json():
    from triagem.contrato import SHA256_VAZIO

    video = _video_sintetico()
    saida = TEMPORARIO / "saida_9002_fotos.json"
    imagens = TEMPORARIO / "imagens_fotos"
    r = subprocess.run(
        [sys.executable, "-m", "triagem", "--cenital", str(video), "--rol", "9002",
         "-o", str(saida), "--imagens", str(imagens), "--sem-gestos", "--validar"],
        cwd=RAIZ, capture_output=True, text=True,
        env={**__import__("os").environ, "PYTHONPATH": str(RAIZ / "src")})
    assert r.returncode == 0, f"CLI saiu com {r.returncode}:\n{r.stdout}\n{r.stderr}"
    doc = json.loads(saida.read_text(encoding="utf-8"))
    assert doc["pecas"], "nenhuma peca para fotografar"
    com_foto = [p for p in doc["pecas"] if p["foto"]["sha256"] != SHA256_VAZIO]
    assert com_foto, "todas as pecas ficaram com o marcador sem_foto.jpg"
    for p in com_foto:
        assert (imagens / p["foto"]["arquivo"]).is_file(), f"foto nao gravada: {p['foto']['arquivo']}"
    return f"{len(com_foto)}/{len(doc['pecas'])} peca(s) com foto real"


def _cena_gabarito(comp_mm: float = 32.0, larg_mm: float = 12.0, px_por_mm: float = 10.0):
    """Gabarito ArUco do kit sobre um 'tecido' claro com uma avaria escura conhecida."""
    import cv2
    import numpy as np

    from triagem.medida import _geometria_do_kit

    g = _geometria_do_kit()
    lado = int(round(g.MOLDURA_MM * px_por_mm))
    tecido = np.full((lado, lado, 3), 210, np.uint8)
    centro = int(round(0.5 * (g.JANELA_MIN_MM + g.JANELA_MAX_MM) * px_por_mm))
    eixo = (int(round(comp_mm * px_por_mm / 2)), int(round(larg_mm * px_por_mm / 2)))
    cv2.ellipse(tecido, (centro, centro), eixo, 0, 0, 360, (35, 35, 35), -1)
    gabarito, mascara = g.desenhar_gabarito_px(px_por_mm)
    cena = tecido.copy()
    cena[mascara > 0] = gabarito[mascara > 0]
    return cena


def teste_rf3_medida_sintetica():
    """RF3: com o gabarito plano, a medida tem de cair dentro de 10% da verdade."""
    from triagem.medida import medir

    verdade_c, verdade_l = 32.0, 12.0
    r = medir(_cena_gabarito(verdade_c, verdade_l, px_por_mm=10.0), px_por_mm=10.0)
    assert r.n_marcadores == 4, f"detectou {r.n_marcadores} marcador(es), esperado 4"
    assert r.confiavel, f"medida nao confiavel: {r.motivo}"
    erro_c = abs(r.comprimento_mm - verdade_c) / verdade_c
    erro_l = abs(r.largura_mm - verdade_l) / verdade_l
    assert erro_c <= 0.10, f"comprimento {r.comprimento_mm} mm (verdade {verdade_c})"
    assert erro_l <= 0.10, f"largura {r.largura_mm} mm (verdade {verdade_l})"
    return (f"{r.comprimento_mm} x {r.largura_mm} mm (verdade {verdade_c} x {verdade_l}), "
            f"rep {r.erro_reprojecao_mm} mm, erro {erro_l:.1%}")


def teste_metricas():
    """Definições da seção 8 do PDF: contagem, recall com ±0,5 s, FP e erro de medida."""
    sys.path.insert(0, str(RAIZ / "scripts"))
    import metricas

    anot = {
        "rol": {"codigo": "9002", "contagem_declarada": 2},
        "pecas": [
            {"id_peca": "9002-P01", "avarias": []},
            {"id_peca": "9002-P02", "avarias": [{
                "id_avaria": "9002-P02-A1",
                "gesto": {"t_inicio_s": 30.7, "t_fim_s": 31.6},
                "medida_regua_mm": {"comprimento_mm": 32.0, "largura_mm": 12.0}}]},
        ],
        "anotacao_sem_gesto": {"t_inicio_s": 300.0, "t_fim_s": 620.0, "duracao_min": 5.3},
    }
    saida = {
        "rol": {"codigo": "9002"}, "fonte": {"origem": "sintetico"},
        "contagem": {"pecas_confirmadas": 2},
        "pecas": [
            {"id_peca": "9002-P01", "avarias": []},
            {"id_peca": "9002-P02", "avarias": [{
                "id_avaria": "9002-P02-A1",
                "gesto": {"t_inicio_s": 31.0, "t_fim_s": 31.6},
                "medida": {"comprimento_mm": 32.0, "largura_mm": 12.2,
                           "erro_reprojecao_mm": 0.3, "confiavel": True}}]},
        ],
    }
    m = metricas.avaliar(saida, anot)
    assert m["contagem"]["erro_absoluto"] == 0, m["contagem"]
    assert m["gestos"]["recall"] == 1.0, m["gestos"]
    assert m["falsos_positivos"]["falsos_positivos"] == 0, m["falsos_positivos"]
    assert m["medida"]["comprimento"]["media"] == 0.0, m["medida"]
    assert abs(m["medida"]["largura"]["media"] - (0.2 / 12.0)) < 1e-9, m["medida"]

    # caso ruim: gesto fora da tolerância de ±0,5 s perde o recall e vira falso positivo
    ruim = json.loads(json.dumps(saida))
    ruim["pecas"][1]["avarias"][0]["gesto"]["t_inicio_s"] = 40.0
    m2 = metricas.avaliar(ruim, anot)
    assert m2["gestos"]["recall"] == 0.0, m2["gestos"]
    assert m2["falsos_positivos"]["falsos_positivos"] == 1, m2["falsos_positivos"]
    return (f"contagem 0 erro, recall {m['gestos']['recall']:.2f} "
            f"(IC95 {m['gestos']['ic95'][0]:.2f}-{m['gestos']['ic95'][1]:.2f}), "
            f"erro largura {m['medida']['largura']['media']:.2%}")


def teste_cli_e_contrato():
    video = _video_sintetico()
    saida = TEMPORARIO / "saida_9002.json"
    r = subprocess.run(
        [sys.executable, "-m", "triagem", "--cenital", str(video), "--rol", "9002",
         "-o", str(saida), "--sem-gestos", "--validar"],
        cwd=RAIZ, capture_output=True, text=True,
        env={**__import__("os").environ, "PYTHONPATH": str(RAIZ / "src")})
    assert r.returncode == 0, f"CLI saiu com {r.returncode}:\n{r.stdout}\n{r.stderr}"
    doc = json.loads(saida.read_text(encoding="utf-8"))
    assert doc["rol"]["codigo"] == "9002"
    assert doc["fonte"]["video_cenital"]["sha256"]
    return f"{len(doc['pecas'])} peca(s), {len(doc['eventos'])} eventos, validador OK"


if __name__ == "__main__":
    print("Testes da Frente A\n")
    checa("RF2 heurística — círculo é detectado", teste_circulo_detectado)
    checa("RF2 heurística — vaivém é rejeitado", teste_vaivem_rejeitado)
    checa("RF2 associação gesto -> peça", teste_associacao)
    checa("RF2 gesto -> avaria (quadro mais nítido)", teste_avarias_por_gesto)
    checa("RF1 linha do tempo em vídeo sintético", teste_rf1_linha_do_tempo)
    checa("Prova visual — extrai o quadro e calcula o hash", teste_foto_de_quadro)
    checa("RF2 MediaPipe roda no vídeo", teste_mediapipe_no_video)
    checa("CLI + contrato (kit/validar.py)", teste_cli_e_contrato)
    checa("Prova visual — peça sem 'sem_foto.jpg' no JSON", teste_prova_visual_no_json)
    checa("Métricas — contagem, recall ±0,5 s, FP e erro de medida", teste_metricas)
    checa("RF3 medida com gabarito ArUco (cena sintética 32x12 mm)", teste_rf3_medida_sintetica)
    print()
    if FALHAS:
        print(f"FALHOU: {', '.join(FALHAS)}")
        sys.exit(1)
    print("Frente A verificada.")
