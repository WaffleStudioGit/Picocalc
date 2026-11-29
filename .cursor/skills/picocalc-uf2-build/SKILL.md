---
name: picocalc-uf2-build
description: >-
  Compile PicoCalc UF2 MicroPython firmware with Docker (UF2 + BIN).
  Use when building, compiling, or producing firmware/dist images for
  WaffleStudioGit/Picocalc, RPI_PICO / RPI_PICO2 / RPI_PICO2_W.
---

# PicoCalc UF2 compile

Compile frozen MicroPython firmware for ClockworkPi PicoCalc. Docker only.

## When to use

- User asks to build / compile / make a UF2 or `.bin`
- After changing `firmware/frozen/`, `firmware/c_modules/`, or `apps/`

## Boards

| Arg | Device |
|-----|--------|
| `RPI_PICO2` (default) | Pico 2 / RP2350 |
| `RPI_PICO` | Pico 1 / RP2040 |
| `RPI_PICO2_W` | Pico 2 W |

## Steps

1. Repo root must be Picocalc (has `firmware/Dockerfile` + `tools/build_uf2.sh`).
2. Ensure Docker works (`docker info` or `sudo docker info`). Install `docker.io` and start `dockerd` if needed; use `sudo docker` when the socket is root-only.
3. Run host tests first (optional but preferred):

```bash
./tools/run_tests.sh
```

4. Compile (always rebuild image — frozen Python is copied at **image build** time):

```bash
./tools/build_uf2.sh RPI_PICO2
```

Or the skill wrapper (same thing, with sudo-docker fallback):

```bash
bash .cursor/skills/picocalc-uf2-build/scripts/compile.sh RPI_PICO2
```

5. Hand the user these artifacts (do not invent paths):

| File | Role |
|------|------|
| `firmware/dist/picocalc_uf2_<BOARD>.uf2` | Flash / uf2loader app |
| `firmware/dist/picocalc_uf2_<BOARD>.bin` | Raw firmware binary |
| `sdcard/pico2-apps/PicoCalc_Python.uf2` (or pico1) | Staged by `pack_sdcard.sh` after a successful build |

## Hard rules

- **Do not skip `docker build`** after Python/C module edits; `docker run` alone uses a stale freeze.
- First image build is long (MicroPython + pico-sdk). Later rebuilds still re-COPY frozen modules.
- No Docker → say so; do not pretend a UF2 was produced. Overlay-only pack (`./tools/pack_filesystem.sh`) is not a firmware compile.
- Prefer `RPI_PICO2` unless the user names Pico 1 / Pico 2 W.
