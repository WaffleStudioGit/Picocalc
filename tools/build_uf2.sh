#!/usr/bin/env bash
# Build PicoCalc MicroPython UF2 (+ BIN) images via Docker.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BOARD="${1:-RPI_PICO2}"
mkdir -p "$ROOT/firmware/dist"

DOCKER=(docker)
if ! command -v docker >/dev/null 2>&1; then
  echo "Docker is required to cross-compile MicroPython UF2 images."
  echo "Overlay-only (not a firmware compile): ./tools/pack_filesystem.sh"
  exit 1
fi
if ! docker info >/dev/null 2>&1; then
  if sudo docker info >/dev/null 2>&1; then
    DOCKER=(sudo docker)
  else
    echo "Docker daemon not reachable (tried docker / sudo docker)."
    exit 1
  fi
fi

# Frozen Python is COPY'd at image-build time — always rebuild after firmware edits.
"${DOCKER[@]}" build -t picocalc-uf2-build -f "$ROOT/firmware/Dockerfile" "$ROOT"
"${DOCKER[@]}" run --rm \
  -e "BOARD=${BOARD}" \
  -v "$ROOT/firmware/dist:/out" \
  picocalc-uf2-build

echo "UF2 + BIN + fs stub written to firmware/dist/"
ls -la "$ROOT/firmware/dist/"
if [[ -x "$ROOT/tools/pack_sdcard.sh" ]]; then
  "$ROOT/tools/pack_sdcard.sh" || true
fi
