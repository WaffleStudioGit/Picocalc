#!/usr/bin/env bash
# PicoCalc UF2 compiler wrapper (Docker). Prefer repo tools/build_uf2.sh.
set -euo pipefail

BOARD="${1:-RPI_PICO2}"

# Resolve Picocalc repo root from this script or CWD
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT=""
for cand in \
  "$SCRIPT_DIR/../../../.." \
  "$SCRIPT_DIR/../../.." \
  "$PWD"
do
  if [[ -f "$cand/tools/build_uf2.sh" && -f "$cand/firmware/Dockerfile" ]]; then
    ROOT="$(cd "$cand" && pwd)"
    break
  fi
done

if [[ -z "$ROOT" ]]; then
  echo "error: Picocalc repo not found (need tools/build_uf2.sh + firmware/Dockerfile)" >&2
  exit 1
fi

DOCKER=(docker)
if ! docker info >/dev/null 2>&1; then
  if sudo docker info >/dev/null 2>&1; then
    DOCKER=(sudo docker)
  else
    echo "error: Docker daemon not available (tried docker / sudo docker)" >&2
    exit 1
  fi
fi

mkdir -p "$ROOT/firmware/dist"
cd "$ROOT"

echo "==> docker build (BOARD freeze happens here)"
"${DOCKER[@]}" build -t picocalc-uf2-build -f "$ROOT/firmware/Dockerfile" "$ROOT"

echo "==> docker run make BOARD=${BOARD}"
"${DOCKER[@]}" run --rm \
  -e "BOARD=${BOARD}" \
  -v "$ROOT/firmware/dist:/out" \
  picocalc-uf2-build

echo "==> outputs"
ls -la "$ROOT/firmware/dist/"picocalc_uf2_"${BOARD}".* 2>/dev/null || ls -la "$ROOT/firmware/dist/"

if [[ -x "$ROOT/tools/pack_sdcard.sh" ]]; then
  "$ROOT/tools/pack_sdcard.sh" || true
fi
