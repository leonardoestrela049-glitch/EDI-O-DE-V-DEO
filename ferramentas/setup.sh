#!/usr/bin/env bash
# Cria o ambiente Python do editor (idempotente).
# Uso: bash ferramentas/setup.sh   (venv em $EDITOR_VENV, padrão /opt/editor-venv)
set -euo pipefail
AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV="${EDITOR_VENV:-/opt/editor-venv}"
[ -x "$VENV/bin/python" ] || python3 -m venv "$VENV"
"$VENV/bin/pip" install -q --disable-pip-version-check -r "$AQUI/requirements.txt"
"$VENV/bin/python" -c "import cv2, faster_whisper, librosa, PIL; assert hasattr(cv2, 'CascadeClassifier'); print('editor-venv ok:', cv2.__version__)"
