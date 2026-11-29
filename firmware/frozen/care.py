"""Display care: Gruvbox + aggressive anti burn-in. Optional /sd/uf2_care.json."""

try:
    import array
    import time
except ImportError:
    array = time = None

# Aggressive defaults (ms) — override via load_config()
_DIM_MS = 30_000
_OFF_MS = 60_000
_DIM = 4
_CHROME_AFTER = 60_000
_CHROME_PERIOD = 60_000
_CHROME_HIDE = 50_000
_SHIFT_MS = 120_000
_AUTOSAVE_MS = 300_000
_BATT_LOW_MV = 3500
_BATT_LOW_DIM_MS = 10_000
_BATT_LOW_OFF_MS = 25_000
_THEME_MS = 600_000  # rotate LUT every 10 min
_SAVER_MS = 3_000  # sparse pixel nudge while blanked
_SHIFT_INVERT = True

_CFG_PATHS = ("/sd/uf2_care.json", "uf2_care.json", "/uf2_care.json")

# Gruvbox dark + slightly shifted alt palette (fg-friendly)
_GRUV16 = (
    (40, 40, 40),
    (204, 36, 29),
    (152, 151, 26),
    (215, 153, 33),
    (69, 133, 136),
    (177, 98, 134),
    (104, 157, 106),
    (213, 196, 161),
    (146, 131, 116),
    (251, 73, 52),
    (184, 187, 38),
    (250, 189, 47),
    (131, 165, 152),
    (211, 134, 155),
    (142, 192, 124),
    (235, 219, 178),
)
_GRUV16_ALT = (
    (36, 36, 36),
    (190, 40, 30),
    (140, 145, 30),
    (200, 145, 40),
    (60, 125, 130),
    (165, 90, 125),
    (95, 150, 100),
    (200, 185, 150),
    (135, 120, 105),
    (240, 70, 55),
    (170, 175, 40),
    (235, 175, 50),
    (120, 155, 145),
    (200, 125, 145),
    (130, 180, 115),
    (220, 205, 165),
)

# Runtime overrides from `# uf2:care ...` headers (cleared after run)
_override = {}


def _ticks():
    if time and hasattr(time, "ticks_ms"):
        return time.ticks_ms()
    return int((time.time() if time else 0) * 1000)


def _diff(a, b):
    if time and hasattr(time, "ticks_diff"):
        return time.ticks_diff(a, b)
    return a - b


def _rgb565(r, g, b):
    c = ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)
    return ((c & 0xFF) << 8) | (c >> 8)


def _lut_for(palette):
    return array.array("H", (_rgb565(*c) for c in palette))


def apply_gruvbox(display=None, alt=False):
    try:
        import picocalc
    except ImportError:
        picocalc = None
    disp = display or (getattr(picocalc, "display", None) if picocalc else None)
    if not disp or not hasattr(disp, "setLUT") or array is None:
        return False
    pal = _GRUV16_ALT if alt else _GRUV16
    disp.setLUT(_lut_for(pal))
    return True


def _read_json(path):
    try:
        import ujson as json
    except ImportError:
        import json
    with open(path) as f:
        return json.load(f)


def load_config(path=None):
    """Load care timings from JSON."""
    global _DIM_MS, _OFF_MS, _DIM, _CHROME_AFTER, _CHROME_PERIOD
    global _CHROME_HIDE, _SHIFT_MS, _AUTOSAVE_MS
    global _BATT_LOW_MV, _BATT_LOW_DIM_MS, _BATT_LOW_OFF_MS
    global _THEME_MS, _SAVER_MS, _SHIFT_INVERT
    paths = (path,) if path else _CFG_PATHS
    data = None
    used = None
    for p in paths:
        if not p:
            continue
        try:
            data = _read_json(p)
            used = p
            break
        except Exception:
            continue
    if not data:
        return None

    def g(*keys, default=None):
        for k in keys:
            if k in data:
                return data[k]
        return default

    _DIM_MS = int(g("dim_ms", "idle_dim_ms", default=_DIM_MS))
    _OFF_MS = int(g("off_ms", "idle_off_ms", default=_OFF_MS))
    _DIM = int(g("dim_level", default=_DIM))
    _CHROME_AFTER = int(g("chrome_after_ms", default=_CHROME_AFTER))
    _CHROME_PERIOD = int(g("chrome_period_ms", default=_CHROME_PERIOD))
    _CHROME_HIDE = int(g("chrome_hide_ms", default=_CHROME_HIDE))
    _SHIFT_MS = int(g("shift_ms", default=_SHIFT_MS))
    _AUTOSAVE_MS = int(g("autosave_ms", default=_AUTOSAVE_MS))
    _BATT_LOW_MV = int(g("batt_low_mv", default=_BATT_LOW_MV))
    _BATT_LOW_DIM_MS = int(g("batt_low_dim_ms", default=_BATT_LOW_DIM_MS))
    _BATT_LOW_OFF_MS = int(g("batt_low_off_ms", default=_BATT_LOW_OFF_MS))
    _THEME_MS = int(g("theme_ms", default=_THEME_MS))
    _SAVER_MS = int(g("saver_ms", default=_SAVER_MS))
    if "shift_invert" in data:
        _SHIFT_INVERT = bool(data["shift_invert"])
    if "enabled" in data:
        care.enabled = bool(data["enabled"])
    return used


def settings():
    return {
        "dim_ms": _DIM_MS,
        "off_ms": _OFF_MS,
        "dim_level": _DIM,
        "chrome_after_ms": _CHROME_AFTER,
        "chrome_period_ms": _CHROME_PERIOD,
        "chrome_hide_ms": _CHROME_HIDE,
        "shift_ms": _SHIFT_MS,
        "autosave_ms": _AUTOSAVE_MS,
        "batt_low_mv": _BATT_LOW_MV,
        "batt_low_dim_ms": _BATT_LOW_DIM_MS,
        "batt_low_off_ms": _BATT_LOW_OFF_MS,
        "theme_ms": _THEME_MS,
        "saver_ms": _SAVER_MS,
        "shift_invert": _SHIFT_INVERT,
        "enabled": care.enabled,
        "override": dict(_override),
    }


def battery_mv():
    kb = care._kb
    if kb is None:
        try:
            import picocalc

            kb = getattr(picocalc, "keyboard", None)
        except ImportError:
            kb = None
    if not kb or not hasattr(kb, "battery"):
        return None
    try:
        return int(kb.battery())
    except Exception:
        return None


def _ov(key, default):
    if key in _override:
        try:
            return int(_override[key])
        except Exception:
            return default
    return default


def effective_idle_ms():
    dim_ms, off_ms = _ov("dim_ms", _DIM_MS), _ov("off_ms", _OFF_MS)
    mv = battery_mv()
    if mv is not None and 0 < mv < _BATT_LOW_MV:
        if _BATT_LOW_DIM_MS > 0:
            dim_ms = min(dim_ms, _BATT_LOW_DIM_MS)
        if _BATT_LOW_OFF_MS > 0:
            off_ms = min(off_ms, _BATT_LOW_OFF_MS)
    return dim_ms, off_ms


def clear_overrides():
    _override.clear()


def apply_overrides(mapping):
    """Apply per-run care knobs (e.g. from `# uf2:care dim_ms=120000`)."""
    clear_overrides()
    if not mapping:
        return
    for k, v in mapping.items():
        _override[str(k)] = v


def parse_care_header(source):
    """Parse leading `# uf2:care key=val ...` lines into a dict."""
    out = {}
    if not source:
        return out
    for raw in source.split("\n")[:8]:
        line = raw.strip()
        if not line.startswith("#"):
            if line:
                break
            continue
        if "uf2:care" not in line:
            continue
        # after uf2:care
        i = line.find("uf2:care")
        rest = line[i + 8 :].strip()
        for tok in rest.split():
            if "=" in tok:
                k, v = tok.split("=", 1)
                try:
                    out[k.strip()] = int(v.strip())
                except Exception:
                    out[k.strip()] = v.strip()
    return out


def demo():
    """One-shot dim / off / shift / theme cycle for hardware check."""
    print("care demo: dim")
    care._backlight(_DIM)
    care.dimmed = True
    print("care demo: off")
    care._backlight(0)
    care.blanked = True
    print("care demo: wake")
    care.note()
    print("care demo: theme alt")
    apply_gruvbox(alt=True)
    print("care demo: theme main")
    apply_gruvbox(alt=False)
    print("care demo: shift", pixel_shift())
    print("ok")


class Care:
    def __init__(self):
        t = _ticks()
        self.last_input = self.session_start = t
        self.blanked = self.dimmed = False
        self._bkl = 20
        self._kb = None
        self.enabled = True
        self._theme_alt = False
        self._last_theme = t
        self._last_saver = t
        self._saver_x = 0

    def bind(self, keyboard):
        self._kb = keyboard

    def note(self):
        self.last_input = _ticks()
        if self.blanked or self.dimmed:
            self._backlight(self._bkl or 20)
            self.blanked = self.dimmed = False

    def chrome_visible(self):
        if not self.enabled:
            return True
        age = _diff(_ticks(), self.session_start)
        if age < _CHROME_AFTER:
            return True
        return (age % _CHROME_PERIOD) >= _CHROME_HIDE

    def pixel_shift(self):
        shift_ms = _ov("shift_ms", _SHIFT_MS)
        if not self.enabled or shift_ms <= 0:
            return 0
        step = _diff(_ticks(), self.session_start) // shift_ms
        bit = step % 2
        if _SHIFT_INVERT and (step // 2) % 2:
            bit = 1 - bit
        return bit

    def autosave_due(self, last_save_ticks):
        autosave = _ov("autosave_ms", _AUTOSAVE_MS)
        if autosave <= 0:
            return False
        return _diff(_ticks(), last_save_ticks) >= autosave

    def _backlight(self, level):
        kb = self._kb
        if kb is None:
            try:
                import picocalc

                kb = getattr(picocalc, "keyboard", None)
            except ImportError:
                return
        if not kb or not hasattr(kb, "setBacklight"):
            return
        try:
            if not self.dimmed and not self.blanked and hasattr(kb, "backlight"):
                self._bkl = kb.backlight()
            kb.setBacklight(max(0, min(255, int(level))))
        except Exception:
            pass

    def _theme_tick(self):
        if _THEME_MS <= 0:
            return
        now = _ticks()
        if _diff(now, self._last_theme) < _THEME_MS:
            return
        self._last_theme = now
        self._theme_alt = not self._theme_alt
        apply_gruvbox(alt=self._theme_alt)

    def _saver_tick(self):
        """Sparse moving pixel while blanked (no logo)."""
        if not self.blanked or _SAVER_MS <= 0:
            return
        now = _ticks()
        if _diff(now, self._last_saver) < _SAVER_MS:
            return
        self._last_saver = now
        self._saver_x = (self._saver_x + 7) % 320
        try:
            import picocalc

            disp = getattr(picocalc, "display", None)
            if disp is None:
                return
            y = 100 + (self._saver_x % 40)
            if hasattr(disp, "pixel"):
                disp.pixel(self._saver_x % 320, y, 1)
            elif hasattr(disp, "fill_rect"):
                disp.fill_rect(self._saver_x % 310, y, 2, 2, 1)
        except Exception:
            pass

    def tick(self):
        if not self.enabled:
            return
        self._theme_tick()
        idle = _diff(_ticks(), self.last_input)
        dim_ms, off_ms = effective_idle_ms()
        if idle >= off_ms:
            if not self.blanked:
                self._backlight(0)
                self.blanked = self.dimmed = True
            self._saver_tick()
        elif idle >= dim_ms:
            if not self.dimmed:
                self._backlight(_DIM)
                self.dimmed = True


care = Care()


def note_input():
    care.note()


def tick():
    care.tick()


def chrome_visible():
    return care.chrome_visible()


def pixel_shift():
    return care.pixel_shift()


def autosave_ms():
    return _ov("autosave_ms", _AUTOSAVE_MS)
