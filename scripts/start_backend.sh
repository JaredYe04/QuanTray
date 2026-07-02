#!/usr/bin/env bash
set -euo pipefail

HOST="${HOST:-127.0.0.1}"
PORT="${PORT:-8765}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
BACKEND_DIR="${PROJECT_ROOT}/python-backend"
DATA_DIR="${DATA_DIR:-${PROJECT_ROOT}/data/storage}"

export QUANTRAY_API_HOST="${HOST}"
export QUANTRAY_API_PORT="${PORT}"
export QUANTRAY_DATA_DIR="${DATA_DIR}"

if [[ -x "${BACKEND_DIR}/runtime/bin/python3" ]]; then
  PYTHON="${BACKEND_DIR}/runtime/bin/python3"
  echo "Starting backend with embedded Python: ${PYTHON}"
elif [[ -x "${BACKEND_DIR}/runtime/bin/python" ]]; then
  PYTHON="${BACKEND_DIR}/runtime/bin/python"
  echo "Starting backend with embedded Python: ${PYTHON}"
else
  PYTHON="${PYTHON:-python3}"
  echo "Embedded runtime not found; falling back to ${PYTHON}"
fi

cd "${BACKEND_DIR}"
exec "${PYTHON}" -m quantray
