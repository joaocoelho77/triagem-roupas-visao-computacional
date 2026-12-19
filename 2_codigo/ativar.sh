#!/usr/bin/env bash
# Ativa o ambiente do projeto CFTV Lavanderia (Frente A).
#
#   cd Projeto_CFTV_Lavanderia
#   source ativar.sh
#   python -m triagem --help
#
# O script ativa o venv do projeto, aponta o matplotlib para uma pasta gravável
# e põe as bibliotecas gráficas locais no LD_LIBRARY_PATH (o OpenCV e o
# MediaPipe precisam de libGL / libEGL, que não existem neste container).

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# shellcheck disable=SC1091
source "$DIR/.venv/bin/activate"

export MPLCONFIGDIR="$DIR/.cache/matplotlib"
mkdir -p "$MPLCONFIGDIR"

export LD_LIBRARY_PATH="$DIR/.libs_gl/root/usr/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH:-}"
export PYTHONPATH="$DIR/src:${PYTHONPATH:-}"

echo "Ambiente do projeto ativo — $(python -V 2>&1)"
python - <<'PY'
import cv2, numpy, mediapipe
print(f"  opencv {cv2.__version__} (aruco: {hasattr(cv2,'aruco')})"
      f" | numpy {numpy.__version__} | mediapipe {mediapipe.__version__}")
PY
