"""Ring buffer of crash / exception text on SD."""

import os

_PATHS = ("/sd/uf2_crash.log", "uf2_crash.log")
_MAX_BYTES = 4096
_MAX_ENTRIES = 8


def _path():
    for p in _PATHS:
        try:
            d = p.rfind("/")
            if d > 0:
                try:
                    os.mkdir(p[:d])
                except OSError:
                    pass
            with open(p, "a") as f:
                pass
            return p
        except OSError:
            continue
    return _PATHS[-1]


def append(text):
    path = _path()
    try:
        entry = "----\n%s\n" % (text if isinstance(text, str) else str(text))
        try:
            with open(path) as f:
                old = f.read()
        except OSError:
            old = ""
        data = (old + entry)[-_MAX_BYTES:]
        # keep last N separators roughly
        parts = data.split("----\n")
        if len(parts) > _MAX_ENTRIES + 1:
            parts = parts[-( _MAX_ENTRIES + 1) :]
            data = "----\n".join(parts)
        with open(path, "w") as f:
            f.write(data)
        return path
    except OSError:
        return None


def tail(n=3):
    path = None
    for p in _PATHS:
        try:
            with open(p) as f:
                data = f.read()
            path = p
            break
        except OSError:
            continue
    if not path:
        return []
    parts = [p for p in data.split("----\n") if p.strip()]
    return parts[-n:]
