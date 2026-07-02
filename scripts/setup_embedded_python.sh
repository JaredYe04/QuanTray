#!/usr/bin/env bash
# Download and configure an embedded Python runtime for QuanTray bundles (Linux/macOS dev helper).
set -euo pipefail

PYTHON_VERSION="${PYTHON_VERSION:-3.12.7}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
RUNTIME_DIR="${RUNTIME_DIR:-${PROJECT_ROOT}/python-backend/runtime}"
REQUIREMENTS="${PROJECT_ROOT}/python-backend/requirements.txt"
TEMP_DIR="$(mktemp -d)"
PYTHON_BIN="${RUNTIME_DIR}/bin/python3"

echo "QuanTray embedded Python setup"
echo "  Version : ${PYTHON_VERSION}"
echo "  Runtime : ${RUNTIME_DIR}"

if [[ "$(uname -s)" == "Linux" ]]; then
  ARCH="$(uname -m)"
  case "${ARCH}" in
    x86_64) ARCH_TAG="x86_64" ;;
    aarch64|arm64) ARCH_TAG="aarch64" ;;
    *) echo "Unsupported architecture: ${ARCH}" >&2; exit 1 ;;
  esac
  TARBALL="Python-${PYTHON_VERSION}-embed-${ARCH_TAG}.tar.gz"
  URL="https://github.com/indygreg/python-build-standalone/releases/download/20241016/${TARBALL}"
  echo "Downloading standalone Python build..."
  curl -fsSL "${URL}" -o "${TEMP_DIR}/${TARBALL}"
  rm -rf "${RUNTIME_DIR}"
  mkdir -p "${RUNTIME_DIR}"
  tar -xzf "${TEMP_DIR}/${TARBALL}" -C "${RUNTIME_DIR}" --strip-components=1
  PYTHON_BIN="${RUNTIME_DIR}/bin/python3"
else
  echo "On macOS, use system Python or pyenv; creating venv-style runtime instead."
  rm -rf "${RUNTIME_DIR}"
  python3 -m venv "${RUNTIME_DIR}"
  PYTHON_BIN="${RUNTIME_DIR}/bin/python"
fi

"${PYTHON_BIN}" -m pip install --upgrade pip
"${PYTHON_BIN}" -m pip install -r "${REQUIREMENTS}"

echo "Embedded Python ready at ${RUNTIME_DIR}"
