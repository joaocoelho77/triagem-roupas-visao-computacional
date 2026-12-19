#!/usr/bin/env bash
# Critério 7 — roda os três scripts da leitura de rede e guarda o log com exit code.
# Uso:  bash ExecucaoTotal/rede/rodar_tudo.sh ; echo "EXIT=$?"
set -u

AQUI="$(cd "$(dirname "$0")" && pwd)"
cd "$AQUI"

export PYTHONDONTWRITEBYTECODE=1
export MPLCONFIGDIR="$AQUI/.mplcache"
PY="../.venv/bin/python"; [ -x "$PY" ] || PY="python3"   # no zip de entrega nao ha .venv
EVID="$AQUI/evidencias"
mkdir -p "$EVID" "$AQUI/figuras" "$AQUI/resultados"

RESUMO="$EVID/RESUMO_EXECUCAO.log"
: > "$RESUMO"
echo "Critério 7 — leitura de rede e de marketing" | tee -a "$RESUMO"
echo "data: $(date -Iseconds)" | tee -a "$RESUMO"
echo "python: $("$PY" -V 2>&1)  ($PY)" | tee -a "$RESUMO"
echo "nice: -n 19  |  PYTHONDONTWRITEBYTECODE=1" | tee -a "$RESUMO"
echo "dados: SIMULADOS (rol 1001 fictício, cliente pseudônimo CLI-A)" | tee -a "$RESUMO"
echo "-------------------------------------------------------------" | tee -a "$RESUMO"

FALHAS=0
for script in grafo_bipartido.py grafo_temporal.py gerar_figura4.py verificar_figuras.py; do
    log="$EVID/${script%.py}.log"
    echo "== $script" | tee -a "$RESUMO"
    nice -n 19 "$PY" "$script" > "$log" 2>&1
    codigo=$?
    if [ "$codigo" -ne 0 ]; then FALHAS=$((FALHAS + 1)); fi
    echo "   exit code = $codigo   (log: evidencias/${script%.py}.log)" | tee -a "$RESUMO"
done

echo "-------------------------------------------------------------" | tee -a "$RESUMO"
echo "figuras geradas:" | tee -a "$RESUMO"
ls -1 "$AQUI/figuras"/*.png 2>/dev/null | sed "s|$AQUI/||; s|^|   |" | tee -a "$RESUMO"
echo "resultados gerados:" | tee -a "$RESUMO"
ls -1 "$AQUI/resultados"/*.json 2>/dev/null | sed "s|$AQUI/||; s|^|   |" | tee -a "$RESUMO"
echo "-------------------------------------------------------------" | tee -a "$RESUMO"
if [ "$FALHAS" -eq 0 ]; then
    echo "RESULTADO: 4/4 scripts com exit code 0" | tee -a "$RESUMO"
else
    echo "RESULTADO: $FALHAS script(s) com falha" | tee -a "$RESUMO"
fi

exit "$FALHAS"
