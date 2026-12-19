"""
Frente C (opcional, +5) — tela de embalagem: RF9, RF10 e RF11.

O que a tela faz
----------------
  * RF9  — pede o CODIGO numerico do rol, carrega a saida do contrato e mostra a
           grade: foto (ou o hash quando nao ha arquivo), etiqueta, avarias com
           medida e ordem de separacao;
  * RF10 — registra a conferencia PECA A PECA na estacao de embalagem e compara
           com a entrada;
  * RF11 — BLOQUEIA o fechamento em caso de divergencia e registra a ocorrencia
           como EVENTO NOVO (nunca sobrescreve o evento anterior: a cadeia de
           hash do contrato v1.0.0 continua valida).

Como rodar (banca)
------------------
Interface Streamlit (principal):

    cd ExecucaoTotal/frente_c
    PYTHONDONTWRITEBYTECODE=1 ../.venv/bin/streamlit run app.py \
        --server.headless true --server.port 8899

Modo alternativo SEM Streamlit (stdlib `http.server`, mesma logica):

    cd ExecucaoTotal/frente_c
    PYTHONDONTWRITEBYTECODE=1 ../.venv/bin/python app.py --servidor --porta 8899

Se voce rodar `python app.py` sem nenhuma flag e o Streamlit NAO estiver
instalado, o proprio app cai no modo `http.server` (robustez para a banca).

Privacidade: a tela so mostra codigo numerico de rol e id de peca. Campos com
nome de pessoa na anotacao (ex.: `contagem_conferida_por`) NAO sao renderizados.
"""
from __future__ import annotations

import argparse
import html
import json
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]

sys.path.insert(0, str(AQUI))
import conferencia as C  # noqa: E402

#: saida real do contrato — SOMENTE LEITURA (nunca gravamos no projeto)
SAIDA_REAL_PADRAO = RAIZ / "Projeto_CFTV_Lavanderia" / "saidas" / "rol_9001.json"
#: anotacao do conjunto proprio, quando existir — SOMENTE LEITURA
ANOTACAO_PADRAO = RAIZ / "Projeto_CFTV_Lavanderia" / "conjunto_proprio" / "rol_1001" / "anotacao.json"
#: unica pasta em que este app grava
PASTA_SAIDAS = AQUI / "saidas"

OPERADORES = ["OP-01", "OP-02", "OP-03"]


# --------------------------------------------------------------------------
# Núcleo compartilhado pelas duas telas
# --------------------------------------------------------------------------
def carregar_rol(codigo: str, caminho: Path | None = None) -> dict:
    """RF9: carrega o documento e confere o codigo do rol (somente leitura)."""
    doc = C.carregar_documento(caminho or SAIDA_REAL_PADRAO)
    C.recuperar_rol(doc, codigo)
    return doc


def ler_anotacao(caminho: Path | None = None) -> dict | None:
    """Le a anotacao do conjunto proprio, se existir (somente leitura).

    Devolve apenas os campos numericos/booleanos usados na tela — campos com
    nome de pessoa ficam de fora (LGPD / regra do brief).
    """
    p = caminho or ANOTACAO_PADRAO
    if not p.is_file():
        return None
    try:
        a = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    rol = a.get("rol") or {}
    return {
        "codigo": rol.get("codigo"),
        "contagem_declarada": rol.get("contagem_declarada"),
        "contagem_identica_entre_anotadores": rol.get("contagem_identica_entre_anotadores"),
        "n_anotadores": len(rol.get("contagem_conferida_por") or []),
        "protocolo_seguido": (a.get("captura") or {}).get("protocolo_seguido"),
    }


def _resolver_foto(doc: dict, arquivo: str | None) -> Path | None:
    if not arquivo:
        return None
    candidatos = [
        RAIZ / "Projeto_CFTV_Lavanderia" / arquivo,
        SAIDA_REAL_PADRAO.parent / arquivo,
        AQUI / arquivo,
    ]
    for c in candidatos:
        if c.is_file():
            return c
    return None


def conferir(
    doc: dict,
    conferidos: list[Any],
    operador: str = "OP-02",
    contagem_declarada: int | None = None,
) -> dict:
    """Roda RF10/RF11 e grava a saida conferida DENTRO de `frente_c/saidas/`."""
    r = C.conferir_embalagem(doc, conferidos, operador=operador,
                             contagem_declarada=contagem_declarada)
    codigo = r.codigo_rol or "sem_codigo"
    destino = PASTA_SAIDAS / f"rol_{codigo}_embalagem.json"
    C.salvar_documento(r.documento, destino)
    return {
        "resultado": r,
        "caminho_saida": destino,
        "texto": r.resumo(),
        "bloco": r.para_contrato(),
    }


# --------------------------------------------------------------------------
# Tela Streamlit
# --------------------------------------------------------------------------
def render_streamlit() -> None:  # pragma: no cover - precisa de `streamlit run`
    import streamlit as st

    st.set_page_config(page_title="Frente C — embalagem (RF9–RF11)", layout="wide")
    st.title("Frente C — tela de embalagem e rastreabilidade")
    st.caption("RF9 recupera o rol · RF10 confere peça a peça · RF11 bloqueia o fechamento "
               "em caso de divergência e registra evento novo. Dados sintéticos/exemplo.")

    with st.sidebar:
        st.header("RF9 — recuperar o rol")
        caminho = st.text_input("JSON de saída (somente leitura)",
                                value=str(SAIDA_REAL_PADRAO))
        codigo = st.text_input("Código numérico do rol", value="9001")
        operador = st.selectbox("Operador da embalagem (OP-xx)", OPERADORES)
        st.divider()
        anot = ler_anotacao()
        if anot:
            st.subheader("Anotação do conjunto próprio")
            st.write(f"rol {anot['codigo']} · contagem declarada: {anot['contagem_declarada']}")
            st.write(f"anotadores que contaram: {anot['n_anotadores']} (nomes não exibidos)")
            st.write(f"contagens idênticas: {anot['contagem_identica_entre_anotadores']}")
            st.caption("Anotação em preenchimento — [pendente: vídeo e medidas do rol 1001]")
        else:
            st.info("Sem anotação do conjunto próprio (leitura opcional).")

    try:
        doc = carregar_rol(codigo, Path(caminho))
    except (FileNotFoundError, ValueError, KeyError) as e:
        st.error(f"Não consegui abrir o rol: {e}")
        return

    grade = C.grade_pecas(doc)
    st.subheader(f"Grade de entrada — rol {doc['rol']['codigo']} · {len(grade)} peça(s)")
    for linha in grade:
        c1, c2 = st.columns([1, 3])
        with c1:
            foto = _resolver_foto(doc, linha["foto_arquivo"])
            if foto:
                st.image(str(foto), caption=f"t_s={linha['foto_t_s']}")
            else:
                st.markdown(
                    f"**sem arquivo de foto**\n\n`{(linha['foto_sha256'] or '')[:16]}…`"
                    f"\n\n(quadro t={linha['foto_t_s']}s)"
                )
        with c2:
            st.markdown(f"**{linha['id_peca']}** · seq {linha['sequencia']} · status "
                        f"`{linha['status']}` · tipo `{linha['tipo_classe']}`")
            st.write(f"etiqueta legível: **{linha['etiqueta_legivel']}** · "
                     f"símbolos: {linha['n_simbolos']} · avarias: {linha['n_avarias']}")
            for a in linha["avarias"]:
                med = a["medida"]
                if isinstance(med, dict):
                    mm = (f"{med.get('comprimento_mm')} × {med.get('largura_mm')} mm "
                          f"(erro reproj. {med.get('erro_reprojecao_mm')} mm)")
                else:
                    mm = "sem medida (medida ainda nula no exemplo)"
                st.write(f"- {a['id_avaria']} · {a['tipo']} · {mm}")
            st.caption("ordem de separação: " + ", ".join(linha["ordem_separacao"]))
        st.divider()

    st.subheader("RF10 — conferência peça a peça")
    st.caption("Marque a peça conferida e informe o código lido. Código diferente do esperado "
               "conta como peça trocada.")
    conferidos: list[Any] = []
    for linha in grade:
        pid = linha["id_peca"]
        c1, c2, c3 = st.columns([1, 1, 2])
        with c1:
            ok = st.checkbox("conferida", value=True, key=f"ok_{pid}")
        with c2:
            lido = st.text_input("código lido", value=pid, key=f"lido_{pid}",
                                 label_visibility="collapsed")
        with c3:
            st.write(pid)
        if ok:
            conferidos.append({"id_peca": pid, "codigo_lido": (lido or pid).strip()})

    extras = st.text_input("Códigos lidos que NÃO estão na entrada (separe por vírgula)",
                           value="")
    for cod in [x.strip() for x in extras.split(",") if x.strip()]:
        conferidos.append(cod)

    usar_contagem = st.checkbox("Conferir pelo rol impresso (operação degradada, só contagem)")
    contagem = None
    if usar_contagem:
        contagem = st.number_input("Contagem declarada no papel", min_value=0,
                                   value=len(grade), step=1)

    if st.button("Registrar conferência e fechar", type="primary"):
        saida = conferir(doc, conferidos, operador=operador, contagem_declarada=contagem)
        r = saida["resultado"]
        if r.fechamento_bloqueado:
            st.error("FECHAMENTO BLOQUEADO (RF11) — divergência registrada como evento novo.")
        else:
            st.success("Fechamento liberado — conferência sem divergência.")
        st.code(saida["texto"])
        st.json(saida["bloco"])
        st.caption(f"Saída gravada em `{saida['caminho_saida']}` (evento novo, cadeia de hash "
                   f"refeita; o JSON de entrada não foi alterado).")
        st.download_button("Baixar JSON conferido",
                           data=json.dumps(r.documento, ensure_ascii=False, indent=2),
                           file_name=saida["caminho_saida"].name,
                           mime="application/json")


# --------------------------------------------------------------------------
# Modo alternativo: stdlib http.server (sem Streamlit)
# --------------------------------------------------------------------------
def _pagina_html(doc: dict, operador: str = "OP-02", resultado: dict | None = None,
                 erro: str | None = None) -> str:
    codigo = html.escape(str(doc["rol"]["codigo"]))
    linhas = []
    for g in C.grade_pecas(doc):
        pid = html.escape(str(g["id_peca"]))
        avarias = "; ".join(
            f"{html.escape(str(a['id_avaria']))} ({html.escape(str(a['tipo']))})"
            for a in g["avarias"]
        ) or "nenhuma"
        linhas.append(
            f"<tr><td><code>{pid}</code><br><small>seq {g['sequencia']} · "
            f"{html.escape(str(g['tipo_classe']))}</small></td>"
            f"<td><small>foto: {html.escape(str(g['foto_arquivo']))}<br>"
            f"sha256: {html.escape((g['foto_sha256'] or '')[:16])}…<br>"
            f"etiqueta legível: {g['etiqueta_legivel']}</small></td>"
            f"<td><small>avarias: {html.escape(avarias)}</small></td>"
            f"<td><input type='checkbox' name='ok_{pid}' checked> "
            f"<input name='lido_{pid}' value='{pid}' size='14'></td></tr>"
        )

    opcoes = "".join(
        f"<option value='{o}'{' selected' if o == operador else ''}>{o}</option>"
        for o in OPERADORES
    )

    bloco = ""
    if erro:
        bloco = f"<p style='color:#b00'><b>ERRO:</b> {html.escape(erro)}</p>"
    if resultado:
        r = resultado["resultado"]
        cor = "#b00" if r.fechamento_bloqueado else "#070"
        rotulo = "FECHAMENTO BLOQUEADO (RF11)" if r.fechamento_bloqueado else "fechamento liberado"
        oc = "".join(f"<li>{html.escape(o)}</li>" for o in r.ocorrencias) or "<li>nenhuma</li>"
        bloco += (
            f"<h2 style='color:{cor}'>{rotulo}</h2>"
            f"<pre>{html.escape(resultado['texto'])}</pre>"
            f"<h3>ocorrências registradas</h3><ul>{oc}</ul>"
            f"<p>Saída gravada em <code>{html.escape(str(resultado['caminho_saida']))}</code> "
            f"(evento novo; cadeia de hash refeita; entrada não alterada).</p>"
            f"<p><a href='/saida.json'>ver JSON conferido</a></p>"
        )

    return f"""<!doctype html><html lang="pt-br"><meta charset="utf-8">
<title>Frente C — embalagem rol {codigo}</title>
<style>
 body {{ font-family: system-ui, sans-serif; margin: 2rem; max-width: 1000px; }}
 table {{ border-collapse: collapse; width: 100%; }}
 td, th {{ border: 1px solid #ccc; padding: .4rem .6rem; vertical-align: top; }}
 code {{ background: #f4f4f4; padding: 0 .2rem; }}
 pre {{ background: #f7f7f7; padding: .6rem; white-space: pre-wrap; }}
</style>
<h1>Frente C — tela de embalagem (RF9–RF11)</h1>
<p>Modo alternativo <code>http.server</code> da stdlib. Dados de exemplo/sintéticos;
somente código numérico de rol.</p>
<form method="post" action="/conferir">
 <p>Operador da embalagem: <select name="operador">{opcoes}</select>
 &nbsp; Contagem do papel (opcional, operação degradada):
 <input name="contagem" type="number" min="0" size="4" placeholder="—"></p>
 <table>
  <tr><th>peça</th><th>foto</th><th>avarias</th><th>conferida / código lido</th></tr>
  {''.join(linhas)}
 </table>
 <p>Códigos lidos que NÃO estão na entrada (separe por vírgula):
 <input name="extras" size="30"></p>
 <button type="submit">Registrar conferência e fechar</button>
</form>
{bloco}
</html>"""


class _Handler(BaseHTTPRequestHandler):
    doc: dict = {}
    ultimo_json: dict | None = None

    def _responder(self, corpo: bytes, status: int = 200, tipo: str = "text/html; charset=utf-8"):
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):  # noqa: N802
        rota = urllib.parse.urlparse(self.path).path
        if rota in ("/", "/index.html"):
            self._responder(_pagina_html(self.doc).encode("utf-8"))
        elif rota == "/saida.json":
            if self.ultimo_json is None:
                self._responder(b'{"erro":"nenhuma conferencia registrada"}', 404,
                                "application/json; charset=utf-8")
            else:
                self._responder(json.dumps(self.ultimo_json, ensure_ascii=False,
                                           indent=2).encode("utf-8"),
                                tipo="application/json; charset=utf-8")
        elif rota == "/health":
            self._responder(b"ok", tipo="text/plain; charset=utf-8")
        else:
            self._responder(b"nao encontrado", 404, "text/plain; charset=utf-8")

    def do_POST(self):  # noqa: N802
        if urllib.parse.urlparse(self.path).path != "/conferir":
            self._responder(b"nao encontrado", 404, "text/plain; charset=utf-8")
            return
        n = int(self.headers.get("Content-Length") or 0)
        form = urllib.parse.parse_qs(self.rfile.read(n).decode("utf-8"), keep_blank_values=True)
        conferidos: list[Any] = []
        for g in C.grade_pecas(self.doc):
            pid = str(g["id_peca"])
            if form.get(f"ok_{pid}"):
                conferidos.append({"id_peca": pid,
                                   "codigo_lido": (form.get(f"lido_{pid}") or [pid])[0].strip()})
        for extra in (form.get("extras") or [""])[0].split(","):
            if extra.strip():
                conferidos.append(extra.strip())
        operador = (form.get("operador") or ["OP-02"])[0]
        bruto = (form.get("contagem") or [""])[0].strip()
        contagem = int(bruto) if bruto.isdigit() else None
        try:
            resultado = conferir(self.doc, conferidos, operador=operador,
                                 contagem_declarada=contagem)
        except ValueError as e:
            self._responder(_pagina_html(self.doc, operador, erro=str(e)).encode("utf-8"), 400)
            return
        type(self).ultimo_json = resultado["resultado"].documento
        self._responder(_pagina_html(self.doc, operador, resultado).encode("utf-8"))
        print(f"[frente_c] conferencia rol {resultado['resultado'].codigo_rol}: "
              f"{resultado['resultado'].veredito} -> {resultado['caminho_saida']}")

    def log_message(self, fmt, *args):  # silencia o log padrao por request
        sys.stderr.write("[frente_c-http] " + fmt % args + "\n")


def rodar_servidor(codigo: str, porta: int = 8899) -> None:
    doc = carregar_rol(codigo)
    _Handler.doc = doc
    srv = ThreadingHTTPServer(("127.0.0.1", porta), _Handler)
    print(f"[frente_c] tela de embalagem (stdlib http.server) em http://127.0.0.1:{porta}/ "
          f"— rol {codigo}, {len(doc['pecas'])} peca(s)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


# --------------------------------------------------------------------------
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Tela de embalagem da Frente C (RF9-RF11)")
    ap.add_argument("--servidor", action="store_true",
                    help="usa o modo alternativo http.server (sem Streamlit)")
    ap.add_argument("--porta", type=int, default=8899)
    ap.add_argument("--codigo", default="9001", help="codigo numerico do rol")
    args = ap.parse_args(argv)

    if args.servidor:
        rodar_servidor(args.codigo, args.porta)
        return 0

    if _streamlit_disponivel() and _runtime_streamlit_ativo():
        render_streamlit()
        return 0

    if not _streamlit_disponivel():
        print("[frente_c] Streamlit nao instalado — usando o modo http.server alternativo.")
    else:
        print("[frente_c] Para a tela Streamlit rode:")
        print(f"    cd {AQUI}")
        print(f"    PYTHONDONTWRITEBYTECODE=1 ../.venv/bin/streamlit run app.py "
              f"--server.headless true --server.port {args.porta}")
        print("[frente_c] Iniciando o modo http.server alternativo...")
    rodar_servidor(args.codigo, args.porta)
    return 0


def _streamlit_disponivel() -> bool:
    try:
        import streamlit  # noqa: F401
        return True
    except ImportError:
        return False


def _runtime_streamlit_ativo() -> bool:
    """True quando o script esta sendo executado DENTRO do Streamlit
    (`streamlit run app.py`, `AppTest`). Sem isso, `python app.py` e CLI."""
    try:
        from streamlit.runtime import exists
        return bool(exists())
    except Exception:  # Streamlit ausente ou versao sem esse helper
        return False


if __name__ == "__main__":
    # Sob `streamlit run` / AppTest o script e' executado com __name__ == "__main__":
    # e a propria runtime ja esta ativa: basta renderizar (nada de SystemExit,
    # que abortaria o script runner).
    if _runtime_streamlit_ativo():
        render_streamlit()
    else:
        raise SystemExit(main())
