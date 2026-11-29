#!/usr/bin/env python3
"""Validate uf2_care.json keys and ranges."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / "sdcard" / "uf2_care.json"

KNOWN = {
    "dim_ms": (1000, 3_600_000),
    "off_ms": (1000, 3_600_000),
    "dim_level": (0, 255),
    "chrome_after_ms": (0, 3_600_000),
    "chrome_period_ms": (1000, 3_600_000),
    "chrome_hide_ms": (0, 3_600_000),
    "shift_ms": (0, 3_600_000),
    "autosave_ms": (0, 3_600_000),
    "batt_low_mv": (2500, 4500),
    "batt_low_dim_ms": (0, 3_600_000),
    "batt_low_off_ms": (0, 3_600_000),
    "theme_ms": (0, 3_600_000),
    "saver_ms": (0, 60_000),
    "shift_invert": None,
    "enabled": None,
}


def validate(path: Path) -> list[str]:
    errs: list[str] = []
    try:
        data = json.loads(path.read_text())
    except Exception as e:
        return [f"parse: {e}"]
    if not isinstance(data, dict):
        return ["root must be object"]
    for k in data:
        if k not in KNOWN:
            errs.append(f"unknown key: {k}")
    for k, bounds in KNOWN.items():
        if k not in data or bounds is None:
            continue
        v = data[k]
        if not isinstance(v, (int, float)):
            errs.append(f"{k}: need number")
            continue
        lo, hi = bounds
        if not lo <= int(v) <= hi:
            errs.append(f"{k}: {v} out of [{lo},{hi}]")
    if "dim_ms" in data and "off_ms" in data and int(data["dim_ms"]) > int(data["off_ms"]):
        errs.append("dim_ms should be <= off_ms")
    return errs


def main(argv: list[str]) -> int:
    path = Path(argv[1]) if len(argv) > 1 else DEFAULT
    errs = validate(path)
    if errs:
        print(path, "INVALID")
        for e in errs:
            print(" ", e)
        return 1
    print(path, "OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
