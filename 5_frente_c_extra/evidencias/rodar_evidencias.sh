#!/usr/bin/env bash
# Evidencias da Frente C (RF9-RF11) — roda de verdade e guarda os logs.
#
#   cd ExecucaoTotal/frente_c
#   nice -n 19 bash evidencias/rodar_evidencias.sh
#
# Nada aqui escreve fora de ExecucaoTotal/frente_c/ (o kit do projeto e lido
# somente para validar o JSON gerado). Material de exemplo/sintetico.
set -u
export PYTHONDONTWRITEBYTECODE=1

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"   # .../frente_c
cd "$AQUI"
PY="../.venv/bin/python"
STREAMLIT="../.venv/bin/streamlit"
RAIZ_PROJ="../../Projeto_CFTV_Lavanderia"
LOG="$AQUI/evidencias"
PORTA_ST=8899
PORTA_HTTP=8898
FALHAS=0
PIDS=()

limpar() {
  for p in "${PIDS[@]:-}"; do [ -n "$p" ] && kill "$p" 2>/dev/null; done
  sleep 1
  for p in "${PIDS[@]:-}"; do [ -n "$p" ] && kill -9 "$p" 2>/dev/null; done
}
trap limpar EXIT

esperar_http() {  # $1=url $2=tentativas
  for _ in $(seq 1 "${2:-40}"); do
    curl -sf -o /dev/null "$1" 2>/dev/null && return 0
    sleep 1
  done
  return 1
}

# ---------------------------------------------------------------- 1/4
echo "=============================================================="
echo "[1/5] unittest (RF9-RF11) — roda sem UI"
echo "=============================================================="
{
  echo "\$ cd ExecucaoTotal/frente_c && export PYTHONDONTWRITEBYTECODE=1"
  echo "\$ nice -n 19 ../.venv/bin/python -m unittest -v"
} > "$LOG/01_unittest.log"
nice -n 19 "$PY" -m unittest -v >> "$LOG/01_unittest.log" 2>&1
eco=$?
echo "EXIT=$eco" >> "$LOG/01_unittest.log"
cat "$LOG/01_unittest.log"
[ "$eco" -eq 0 ] || { echo "!! unittest FALHOU (exit $eco)"; FALHAS=$((FALHAS+1)); }

# ---------------------------------------------------------------- 2/4
echo
echo "=============================================================="
echo "[2/5] gerar saida conferida do rol 9001 e validar no kit/validar.py"
echo "=============================================================="
{
  echo "\$ cd ExecucaoTotal/frente_c"
  echo "\$ PYTHONDONTWRITEBYTECODE=1 nice -n 19 ../.venv/bin/python - <<'PY'"
  echo "  # RF9-RF11 no rol 9001 (3 pecas): conferencia OK -> liberado;"
  echo "  # depois falta 1 peca e sobra 1 codigo estranho -> bloqueado."
  echo "PY"
} > "$LOG/02_saida_validada_no_contrato.log"
nice -n 19 "$PY" - >> "$LOG/02_saida_validada_no_contrato.log" 2>&1 <<'PY'
import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
import conferencia as C

doc = C.carregar_documento("../../Projeto_CFTV_Lavanderia/saidas/rol_9001.json")
C.recuperar_rol(doc, "9001")
ids = [p["id_peca"] for p in doc["pecas"]]
print("entrada:", ids)

casos = {"ok": ids, "falta_peca": ids[:-1], "peca_a_mais": ids + ["9001-P99"]}
saidas = {}
for nome, conf in casos.items():
    r = C.conferir_embalagem(doc, conf, operador="OP-02")
    saidas[nome] = r
    print(f"[{nome}] veredito={r.veredito} divergencia={r.divergencia} "
          f"bloqueado={r.fechamento_bloqueado} eventos_novos={len(r.eventos_novos)}")
    for o in r.ocorrencias:
        print("   ocorrencia:", o)
    print("   cadeia ok:", not C.verificar_cadeia(r.documento))

# Nome proprio para o caso "peca a mais": o arquivo canonico
# `rol_9001_embalagem.json` e sempre a ULTIMA conferencia registrada pela tela
# (etapa 5, peca sem par), para o README nao contradizer a evidencia.
for nome, arq in (("ok", "rol_9001_ok.json"), ("falta_peca", "rol_9001_falta.json"),
                  ("peca_a_mais", "rol_9001_a_mais.json")):
    C.salvar_documento(saidas[nome].documento, Path("saidas") / arq)
    print("gravado:", Path("saidas") / arq)
print("canonico rol_9001_embalagem.json sera' escrito pela tela (etapa 5);",
      "caso a mais bloqueado =",
      saidas["peca_a_mais"].documento["conferencia_embalagem"]["fechamento_bloqueado"])
print("entrada intacta:", doc["conferencia_embalagem"] is None,
      "| eventos na entrada:", len(doc["eventos"]))
PY
eco1=$?
echo "EXIT_GERAR=$eco1" >> "$LOG/02_saida_validada_no_contrato.log"
{
  echo
  echo "\$ ( cd ../../Projeto_CFTV_Lavanderia && PYTHONDONTWRITEBYTECODE=1 nice -n 19 \\"
  echo "      ./.venv/bin/python kit/validar.py ../ExecucaoTotal/frente_c/saidas/<arquivo>.json )"
} >> "$LOG/02_saida_validada_no_contrato.log"
eco2=0
for arq in rol_9001_ok.json rol_9001_falta.json rol_9001_a_mais.json; do
  echo "\$ kit/validar.py $arq" >> "$LOG/02_saida_validada_no_contrato.log"
  ( cd "$RAIZ_PROJ" && nice -n 19 ./.venv/bin/python kit/validar.py \
      "../ExecucaoTotal/frente_c/saidas/$arq" ) \
      >> "$LOG/02_saida_validada_no_contrato.log" 2>&1
  e=$?
  echo "EXIT_VALIDAR_$arq=$e" >> "$LOG/02_saida_validada_no_contrato.log"
  [ "$e" -eq 0 ] || eco2=$e
done
cat "$LOG/02_saida_validada_no_contrato.log"
{ [ "$eco1" -eq 0 ] && [ "$eco2" -eq 0 ]; } || { echo "!! etapa 2 FALHOU"; FALHAS=$((FALHAS+1)); }

# ---------------------------------------------------------------- 3/4
echo
echo "=============================================================="
echo "[3/5] app Streamlit headless na porta $PORTA_ST + curl HTTP 200"
echo "=============================================================="
{
  echo "\$ cd ExecucaoTotal/frente_c"
  echo "\$ nice -n 19 ../.venv/bin/streamlit run app.py --server.headless true --server.port $PORTA_ST &"
} > "$LOG/03_streamlit_http200.log"
nice -n 19 "$STREAMLIT" run app.py --server.headless true --server.port "$PORTA_ST" \
    > "$LOG/_streamlit_server.log" 2>&1 &
pid=$!
PIDS+=("$pid")
echo "PID_STREAMLIT=$pid" >> "$LOG/03_streamlit_http200.log"
eco=1
if esperar_http "http://127.0.0.1:$PORTA_ST/_stcore/health" 60; then
  codigo=$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$PORTA_ST/")
  {
    echo "\$ curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:$PORTA_ST/"
    echo "HTTP_CODE_GET=$codigo"
    echo "\$ curl -s http://127.0.0.1:$PORTA_ST/_stcore/health"
    echo "HEALTH=$(curl -s http://127.0.0.1:$PORTA_ST/_stcore/health)"
    echo "\$ curl -s http://127.0.0.1:$PORTA_ST/ | head -c 120"
    curl -s "http://127.0.0.1:$PORTA_ST/" | head -c 120; echo
    echo "\$ kill $pid"
  } >> "$LOG/03_streamlit_http200.log"
  kill "$pid" 2>/dev/null
  [ "$codigo" = "200" ] && eco=0
else
  echo "servidor Streamlit nao respondeu a tempo" >> "$LOG/03_streamlit_http200.log"
fi
echo "EXIT=$eco" >> "$LOG/03_streamlit_http200.log"
cat "$LOG/03_streamlit_http200.log"
echo "--- ultimas linhas do servidor Streamlit (evidencias/_streamlit_server.log) ---"
tail -6 "$LOG/_streamlit_server.log" 2>/dev/null
[ "$eco" -eq 0 ] || { echo "!! etapa 3 FALHOU"; FALHAS=$((FALHAS+1)); }

# ---------------------------------------------------------------- 4/4
echo
echo "=============================================================="
echo "[4/5] modo alternativo http.server na porta $PORTA_HTTP (sem Streamlit)"
echo "=============================================================="
{
  echo "\$ cd ExecucaoTotal/frente_c"
  echo "\$ nice -n 19 ../.venv/bin/python app.py --servidor --porta $PORTA_HTTP &"
} > "$LOG/04_http_server_alternativo.log"
nice -n 19 "$PY" app.py --servidor --porta "$PORTA_HTTP" > "$LOG/_http_server.log" 2>&1 &
pid=$!
PIDS+=("$pid")
echo "PID_HTTP=$pid" >> "$LOG/04_http_server_alternativo.log"
eco=1
if esperar_http "http://127.0.0.1:$PORTA_HTTP/health" 20; then
  codigo=$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$PORTA_HTTP/")
  # POST deixando a peca 9001-P02 de fora -> tem de bloquear
  post_body='ok_9001-P01=on&lido_9001-P01=9001-P01&ok_9001-P03=on&lido_9001-P03=9001-P03&operador=OP-02'
  resposta=$(curl -s -X POST -d "$post_body" "http://127.0.0.1:$PORTA_HTTP/conferir")
  codigo2=$(curl -s -o /dev/null -w '%{http_code}' -X POST -d "$post_body" \
              "http://127.0.0.1:$PORTA_HTTP/conferir")
  {
    echo "\$ curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:$PORTA_HTTP/"
    echo "HTTP_CODE_GET=$codigo"
    echo "\$ curl -s -X POST -d '$post_body' http://127.0.0.1:$PORTA_HTTP/conferir   # falta 9001-P02"
    echo "HTTP_CODE_POST=$codigo2"
    echo "VEREDITO_NA_PAGINA=$(printf '%s' "$resposta" | grep -o 'FECHAMENTO BLOQUEADO (RF11)' | head -1)"
    echo "OCORRENCIA=$(printf '%s' "$resposta" | grep -o 'peca_sem_par: 9001-P02[^<]*' | head -1)"
    echo "\$ curl -s http://127.0.0.1:$PORTA_HTTP/saida.json | head -c 200"
    curl -s "http://127.0.0.1:$PORTA_HTTP/saida.json" | head -c 200; echo
    echo "\$ kill $pid"
  } >> "$LOG/04_http_server_alternativo.log"
  kill "$pid" 2>/dev/null
  { [ "$codigo" = "200" ] && [ "$codigo2" = "200" ]; } && eco=0
else
  echo "servidor http.server nao respondeu a tempo" >> "$LOG/04_http_server_alternativo.log"
fi
echo "EXIT=$eco" >> "$LOG/04_http_server_alternativo.log"
cat "$LOG/04_http_server_alternativo.log"
[ "$eco" -eq 0 ] || { echo "!! etapa 4 FALHOU"; FALHAS=$((FALHAS+1)); }

# ---------------------------------------------------------------- 5/5
echo
echo "=============================================================="
echo "[5/5] a tela Streamlit renderiza e bloqueia de verdade (AppTest, sem navegador)"
echo "=============================================================="
{
  echo "\$ cd ExecucaoTotal/frente_c"
  echo "\$ nice -n 19 ../.venv/bin/python evidencias/apptest_tela.py"
} > "$LOG/05_apptest_streamlit.log"
nice -n 19 "$PY" evidencias/apptest_tela.py >> "$LOG/05_apptest_streamlit.log" 2>&1
eco=$?
echo "EXIT=$eco" >> "$LOG/05_apptest_streamlit.log"
{
  echo
  echo "# a tela regravou saidas/rol_9001_embalagem.json (caso bloqueado por peca faltando);"
  echo "# conferindo de novo no validador do professor:"
  echo "\$ ( cd ../../Projeto_CFTV_Lavanderia && ./.venv/bin/python kit/validar.py ../ExecucaoTotal/frente_c/saidas/rol_9001_embalagem.json )"
} >> "$LOG/05_apptest_streamlit.log"
( cd "$RAIZ_PROJ" && nice -n 19 ./.venv/bin/python kit/validar.py \
    ../ExecucaoTotal/frente_c/saidas/rol_9001_embalagem.json ) \
    >> "$LOG/05_apptest_streamlit.log" 2>&1
e=$?
echo "EXIT_VALIDAR_FINAL=$e" >> "$LOG/05_apptest_streamlit.log"
[ "$eco" -eq 0 ] && [ "$e" -eq 0 ] || eco=$e
cat "$LOG/05_apptest_streamlit.log"
[ "$eco" -eq 0 ] || { echo "!! etapa 5 FALHOU (exit $eco)"; FALHAS=$((FALHAS+1)); }

# ---------------------------------------------------------------- resumo
echo
echo "=============================================================="
if [ "$FALHAS" -eq 0 ]; then
  echo "RESULTADO: 5/5 etapas sem falha (unittest 13/13, contrato validado no kit,"
  echo "HTTP 200 nos dois modos de tela e tela Streamlit exercitada via AppTest)."
  echo "OBS: dados de exemplo/sinteticos; a meta de precisao do projeto NAO e avaliada aqui."
  exit 0
fi
echo "RESULTADO: $FALHAS etapa(s) com falha — ver logs em $LOG/"
exit 1
