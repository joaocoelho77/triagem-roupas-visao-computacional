"""
Linha de comando única do módulo (seção 11 do PDF).

    python -m triagem --cenital rol_1001/cenital.mp4 \
                      --etiqueta rol_1001/etiqueta.mp4 \
                      --rol 1001 -o saida.json

Dois modos:

  * DETECÇÃO (padrão) — precisa do OpenCV: lê o vídeo cenital, detecta as peças
    pelas zonas (RF1) e mede as avarias com o gabarito (RF3).

  * ANOTAÇÃO (`--anotacao`) — usa a linha do tempo JÁ ANOTADA do conjunto
    próprio. O PDF permite isso explicitamente enquanto a detecção não está
    pronta ("use a linha do tempo anotada do conjunto próprio — é exatamente o
    mesmo formato"). Este modo roda SEM OpenCV e serve para a Frente B começar
    hoje e para provar o contrato de ponta a ponta.

Em qualquer modo, a saída é selada (cadeia de eventos + hash do documento) e
deve passar no `kit/validar.py`.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from .contrato import (
    DocumentoBuilder,
    avaria as nova_avaria,
    imagem_de_arquivo,
    imagem_placeholder,
    medida as nova_medida,
    peca_vazia,
    salvar,
    sha256_arquivo,
    SHA256_VAZIO,
)

# Operacao degradada (secao 2.4 do PDF): se a camera falhar, a triagem nao para.
# O JSON sai valido, com o alerta `camera_indisponivel`, e a conferencia segue pelo
# rol impresso. Sem o video, os metadados sao os nominais do protocolo (1080p, 30 fps).
FPS_NOMINAL, LARGURA_NOMINAL, ALTURA_NOMINAL = 30.0, 1920, 1080


def _video_indisponivel(construtor, caminho: str, erro: Exception, qual: str) -> None:
    p = Path(caminho)
    sha = sha256_arquivo(p) if p.is_file() else SHA256_VAZIO
    if qual == "cenital":
        construtor.definir_video_cenital(caminho, sha, FPS_NOMINAL, LARGURA_NOMINAL, ALTURA_NOMINAL)
    construtor.alerta(
        "camera_indisponivel", None, 0.0,
        f"video {qual} nao pode ser lido ({erro}); a triagem segue pelo rol impresso e a "
        "divergencia e registrada depois"
        + ("; metadados nominais do protocolo (1080p, 30 fps)" if qual == "cenital" else ""),
    )
    print(f"[aviso] camera {qual} indisponivel: {erro} — alerta registrado, a triagem segue.",
          file=sys.stderr)

RAIZ = Path(__file__).resolve().parent.parent.parent


def _cv2_instalado() -> bool:
    try:
        import cv2  # type: ignore  # noqa: F401
        return True
    except ImportError:
        return False


def _ler_info_anotacao(anot: dict, chave: str) -> dict | None:
    cap = (anot.get("captura") or {}).get(chave)
    if not cap:
        return None
    if cap.get("fps") and cap.get("largura_px") and cap.get("altura_px"):
        return cap
    return None


def _aplicar_gestos(args, lt) -> None:
    """RF2: detecta o gesto circular (dedo indicador) e prende as avarias às peças.

    Sem MediaPipe ou sem o modelo, avisa e segue — o pipeline continua válido,
    apenas sem avarias detectadas automaticamente.
    """
    from .gesto import detectar_avarias

    try:
        avarias = detectar_avarias(args.cenital, lt.pecas, passo=args.passo,
                                   max_quadros=args.max_quadros, modelo=args.modelo)
    except (RuntimeError, ValueError, OSError, ImportError) as e:
        print(f"[aviso] RF2 (gesto) nao rodou: {e}", file=sys.stderr)
        return
    total = sum(len(v) for v in avarias.values())
    print(f"RF2: {total} gesto(s) de avaria em {len(avarias)} peca(s)")
    for p in lt.pecas:
        p["avarias"] = avarias.get(p["id_peca"], [])


def construir(args) -> dict:
    codigo = str(args.rol)
    if not codigo.isdigit():
        raise SystemExit(f"[erro] --rol deve ser numerico (o contrato nao tem campo para cliente). veio: {args.rol!r}")

    anot = None
    if args.anotacao:
        anot = json.loads(Path(args.anotacao).read_text(encoding="utf-8"))

    construtor = DocumentoBuilder(
        codigo_rol=codigo,
        operador=args.operador,
        origem=args.origem,
        dispositivo=args.dispositivo,
        data_entrada=args.data_entrada,
        data_entrega_prevista=args.data_entrega,
    )
    construtor.evento("abertura_rol", payload={"rol": codigo, "origem": args.origem})

    # ------------------------------------------------------------------ fonte
    info_cenital = _ler_info_anotacao(anot, "cenital") if anot else None
    fps_cenital: float | None = None
    camera_ok = True
    if info_cenital is None and args.cenital:
        if not _cv2_instalado():
            raise SystemExit(
                "[erro] sem OpenCV nao consigo ler o video para saber fps/resolucao.\n"
                "       Use --anotacao (que ja traz esses dados) ou instale o kit:\n"
                "           pip install -r kit/requirements.txt"
            )
        from .video import abrir
        try:
            v = abrir(args.cenital)
        except (FileNotFoundError, ValueError, OSError) as e:
            _video_indisponivel(construtor, args.cenital, e, "cenital")
            camera_ok = False
        else:
            fps_cenital = v.fps
            construtor.definir_video_cenital(args.cenital, v.sha256, v.fps, v.largura_px, v.altura_px)
    elif info_cenital is not None:
        fps_cenital = float(info_cenital["fps"])
        construtor.definir_video_cenital(
            args.cenital or info_cenital.get("arquivo", ""),
            info_cenital["sha256"], info_cenital["fps"],
            info_cenital["largura_px"], info_cenital["altura_px"],
        )
    elif args.cenital:
        raise SystemExit("[erro] informe tambem --anotacao ou instale o OpenCV.")

    # provas visuais: pasta de destino e prefixo do rol (vira `rol_<codigo>/...`)
    imagens_dir = Path(args.imagens) if args.imagens else Path(args.saida).parent
    prefixo_rol = f"rol_{codigo}"
    extrair_fotos = (
        not args.sem_fotos and bool(args.cenital) and fps_cenital is not None and _cv2_instalado()
    )

    if args.etiqueta:
        if not _cv2_instalado():
            print("[aviso] sem OpenCV: nao li os metadados do video de etiqueta.", file=sys.stderr)
        else:
            from .video import abrir
            try:
                v = abrir(args.etiqueta)
            except (FileNotFoundError, ValueError, OSError) as e:
                _video_indisponivel(construtor, args.etiqueta, e, "de etiqueta")
            else:
                construtor.definir_video_etiqueta(args.etiqueta, v.sha256, v.fps, v.largura_px, v.altura_px)

    # ------------------------------------------------- linha do tempo da vez
    if anot is not None:
        from .linha_tempo import da_anotacao
        lt = da_anotacao(args.anotacao, codigo)
    else:
        if not _cv2_instalado():
            raise SystemExit("[erro] a deteccao automatica precisa do OpenCV.")
        from .linha_tempo import LinhaDoTempo
        from .zonas import Zonas, detectar
        lt = LinhaDoTempo(codigo)
        if camera_ok:
            zonas = Zonas(x_fim_entrada=args.zona_entrada, x_fim_analise=args.zona_analise)
            try:
                lt = detectar(args.cenital, zonas=zonas, passo=args.passo, codigo_rol=codigo)
            except Exception as e:  # falha de software no meio do video: nao interrompe a triagem
                _video_indisponivel(construtor, args.cenital, e, "cenital (falha durante a leitura)")
                lt = LinhaDoTempo(codigo)
            else:
                if not args.sem_gestos:
                    _aplicar_gestos(args, lt)

    print(f"linha do tempo: {len(lt)} peca(s)")

    # ------------------------------------------------------------------ peças
    latencias = []
    for p in lt:
        t0 = time.perf_counter()
        peca = peca_vazia(p["id_peca"], p["sequencia"],
                          p["t_entrada_analise_s"], p.get("t_confirmacao_s"))
        construtor.evento("peca_capturada", peca["id_peca"],
                          payload={"t_entrada_s": peca["t_entrada_analise_s"]})

        # prova visual da peça: o quadro mais nítido da janela de análise
        if extrair_fotos and p.get("quadro_entrada_analise") is not None:
            from .prova_visual import foto_mais_nitida
            foto = foto_mais_nitida(
                args.cenital, int(p["quadro_entrada_analise"]), p.get("quadro_confirmacao"),
                fps=fps_cenital, destino_dir=imagens_dir, prefixo=prefixo_rol,
                nome=f"P{peca['sequencia']:02d}_foto.jpg")
            if foto is not None:
                peca["foto"] = foto

        for a in p.get("avarias", []):
            t_ini = a.get("t_inicio_s")
            t_fim = a.get("t_fim_s")
            if t_ini is None or t_fim is None:
                continue
            if t_fim < t_ini:
                t_ini, t_fim = t_fim, t_ini
            av = nova_avaria(a["id_avaria"], a.get("tipo") or "outro", t_ini, t_fim,
                             a.get("confianca", 0.0), raio_px=a.get("raio_px"))
            # prova visual da avaria: o quadro mais nítido do gesto (o RF2 já escolheu)
            if extrair_fotos and a.get("quadro_fim") is not None:
                from .prova_visual import foto_de_quadro
                foto = foto_de_quadro(
                    args.cenital, int(a["quadro_fim"]), fps=fps_cenital,
                    destino_dir=imagens_dir, prefixo=prefixo_rol,
                    nome=f"{a['id_avaria'].removeprefix(codigo + '-')}.jpg",
                    nitidez_valor=a.get("nitidez"))
                if foto is not None:
                    av["foto"] = foto
            if args.medir and args.cenital and _cv2_instalado() and a.get("quadro_fim") is not None:
                av["medida"], motivo = _medir_no_quadro(args, a)
                if av["medida"] is None and "gabarito" in motivo:
                    # avaria sem gabarito e estado normal: alerta, sem medida, vai para revisao
                    construtor.alerta("gabarito_nao_detectado", peca["id_peca"], t_fim,
                                      f"{a['id_avaria']}: {motivo}; medida fica para revisao com regua")
            peca["avarias"].append(av)
            construtor.evento("avaria_registrada", peca["id_peca"],
                              payload={"id_avaria": a["id_avaria"], "tipo": av["tipo"]})

        # etiqueta: a Frente B preenche. Aqui so marcamos o que veio anotado.
        et = p.get("etiqueta_anotada")
        if et and et.get("simbolos"):
            peca["etiqueta"]["legivel"] = bool(et.get("legivel", True))
            peca["etiqueta"]["simbolos"] = [
                {"categoria": s["categoria"], "codigo": s["codigo_equipe"],
                 "confianca": float(s.get("confianca", args.confianca_etiqueta))}
                for s in et["simbolos"] if s.get("codigo_equipe")
            ]
            peca["etiqueta"]["composicao"] = et.get("composicao") or []
            peca["etiqueta"]["marca"] = et.get("marca")
            peca["etiqueta"]["texto_ocr"] = et.get("texto_ocr_anotado")
            fim = peca["t_confirmacao_s"]
            janela = (f"{peca['t_entrada_analise_s']:.1f}-"
                      f"{'em aberto' if fim is None else f'{fim:.1f}'}s")
            peca["etiqueta"]["associacao"] = (
                f"etiqueta associada a {peca['id_peca']} na janela de analise ({janela})"
            )
            peca["valoracao"]["metodo"] = "regras da equipe (a preencher pela Frente B)"

        construtor.adicionar_peca(peca)
        if peca["t_confirmacao_s"] is not None:
            construtor.evento("peca_confirmada", peca["id_peca"],
                              payload={"t_confirmacao_s": peca["t_confirmacao_s"]})
        # latencia do ciclo por peca: o que o modulo levou para escrever esta peca
        latencias.append(1000.0 * (time.perf_counter() - t0))

    # alertas de sobreposição (RF1) — alerta, não bloqueia
    for al in lt.alertas:
        construtor.alerta(al["tipo"], al.get("id_peca"), al.get("t_s"), al["detalhe"])

    if args.contagem is not None:
        construtor.recalcular_contagem(args.contagem)
    doc = construtor.fechar(latencias_ms=latencias or None)

    faltando = getattr(construtor, "fotos_faltando", 0)
    if faltando:
        print(
            f"[aviso] {faltando} imagem(ns) ficaram sem foto real (marcador 'sem_foto.jpg').\n"
            "        O JSON e valido, mas a PROVA VISUAL e diferencial no criterio 7:\n"
            "        extraia o quadro mais nitido de cada peca e de cada avaria.",
            file=sys.stderr,
        )
    return doc


def _medir_no_quadro(args, a: dict):
    """RF3: abre o quadro indicado e mede a avaria com o gabarito ArUco."""
    from .medida import medir
    from .video import ler_quadro
    import cv2  # type: ignore

    cap = cv2.VideoCapture(str(args.cenital))
    quadro = ler_quadro(cap, int(a["quadro_fim"]))
    cap.release()
    if quadro is None:
        return None, "quadro nao lido"
    r = medir(quadro, px_por_mm=args.px_por_mm)
    if not r.confiavel or r.comprimento_mm <= 0:
        motivo = r.motivo or "sem avaria segmentada"
        print(f"  [medida] {a['id_avaria']}: nao confiavel ({motivo})", file=sys.stderr)
        return None, motivo
    return nova_medida(r.comprimento_mm, r.largura_mm, r.erro_reprojecao_mm,
                       r.n_marcadores, r.area_mm2), ""


def validar(caminho_saida: str, contrato: str | None = None) -> int:
    """Roda o validador do kit, se as dependências estiverem instaladas."""
    try:
        from jsonschema import Draft202012Validator, FormatChecker
    except ImportError:
        print("[aviso] jsonschema nao instalado: rode voce mesmo o validador do kit.", file=sys.stderr)
        return 0
    sys.path.insert(0, str(RAIZ / "kit"))
    import validar as validador_kit  # type: ignore
    schema = json.loads(Path(contrato or (RAIZ / "kit" / "contrato.json")).read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    doc = json.loads(Path(caminho_saida).read_text(encoding="utf-8"))
    erros = sorted(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(doc),
                   key=lambda x: list(x.path))
    for e in erros:
        print(f"SCHEMA  {'/'.join(map(str, e.path)) or '(raiz)'}: {e.message}")
    if erros:
        return 1
    regras = validador_kit.regras(doc)
    for r in regras:
        print("REGRA  ", r)
    if regras:
        return 1
    print(f"OK — {caminho_saida} valido contra o contrato {doc['versao_contrato']}: "
          f"{len(doc['pecas'])} pecas, "
          f"{sum(len(p['avarias']) for p in doc['pecas'])} avarias, "
          f"{len(doc['eventos'])} eventos encadeados.")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="python -m triagem",
        description="Triagem de roupas por visao computacional: video -> JSON do contrato.",
    )
    ap.add_argument("--cenital", help="video da camera cenital, ex.: rol_1001/cenital.mp4")
    ap.add_argument("--etiqueta", help="video da camera de etiqueta (opcional)")
    ap.add_argument("--rol", required=True, help="codigo numerico do rol, ex.: 1001")
    ap.add_argument("-o", "--saida", required=True, help="arquivo JSON de saida")
    ap.add_argument("--anotacao", help="anotacao.json do conjunto proprio (linha do tempo anotada)")
    ap.add_argument("--contagem", type=int, help="contagem declarada do rol (para a divergencia)")
    ap.add_argument("--imagens", help="pasta das provas visuais (padrao: a pasta do arquivo -o)")
    ap.add_argument("--sem-fotos", dest="sem_fotos", action="store_true",
                    help="nao extrair as provas visuais (o JSON sai valido, mas com 'sem_foto.jpg')")
    ap.add_argument("--operador", default="OP-01", help="identificacao do operador (RF12)")
    ap.add_argument("--origem", default="conjunto_proprio",
                    choices=["conjunto_proprio", "base_publica", "proponente", "sintetico"],
                    help="origem dos dados (tem de ser um valor do enum do contrato 1.0.0)")
    ap.add_argument("--dispositivo", default="CPU local (declarar o hardware no relatorio)")
    ap.add_argument("--data-entrada", dest="data_entrada", help="AAAA-MM-DD")
    ap.add_argument("--data-entrega", dest="data_entrega", help="AAAA-MM-DD")
    ap.add_argument("--passo", type=int, default=1, help="processar 1 quadro a cada N (mais rapido)")
    ap.add_argument("--sem-gestos", dest="sem_gestos", action="store_true",
                    help="nao rodar o detector de gesto de avaria (RF2)")
    ap.add_argument("--modelo", help="caminho do hand_landmarker.task (padrao: bases/modelos/ ou modelos/)")
    ap.add_argument("--max-quadros", dest="max_quadros", type=int,
                    help="processar no maximo N quadros do video (teste rapido)")
    ap.add_argument("--zona-entrada", type=float, default=0.35, help="fim da zona de entrada (fracao)")
    ap.add_argument("--zona-analise", type=float, default=0.70, help="fim da zona de analise (fracao)")
    ap.add_argument("--medir", action="store_true", help="medir avarias com o gabarito (RF3)")
    ap.add_argument("--px-por-mm", type=float, default=10.0, help="resolucao da janela retificada")
    ap.add_argument("--confianca-etiqueta", type=float, default=0.5)
    ap.add_argument("--validar", action="store_true", help="rodar o validador do kit no fim")
    ap.add_argument("--sem-validar", action="store_true", help="nao rodar o validador do kit no fim")
    args = ap.parse_args(argv)

    if not args.cenital and not args.anotacao:
        ap.error("informe --cenital e/ou --anotacao")

    doc = construir(args)
    salvar(doc, args.saida)
    print(f"salvo: {args.saida}")
    print(f"  pecas: {len(doc['pecas'])}  "
          f"confirmadas: {doc['contagem']['pecas_confirmadas']}  "
          f"divergencia: {doc['contagem']['divergencia']}")
    if not args.sem_validar:
        return validar(args.saida)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
