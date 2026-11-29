"""Recent files, favorites, last-run profiler — tiny SD-backed state."""

import os

_RECENT_MAX = 5
_FAV_PATHS = ("/sd/uf2_fav.txt", "uf2_fav.txt")
_RECENT_PATHS = ("/sd/uf2_recent.txt", "uf2_recent.txt")

LAST_RUN_MS = None
LAST_RUN_FILE = None


def _first_writable(paths):
    for p in paths:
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
    return paths[-1]


def _read_lines(paths):
    for p in paths:
        try:
            with open(p) as f:
                return [ln.strip() for ln in f.read().split("\n") if ln.strip()]
        except OSError:
            continue
    return []


def _write_lines(paths, lines):
    path = _first_writable(paths)
    try:
        with open(path, "w") as f:
            f.write("\n".join(lines))
            if lines:
                f.write("\n")
        return path
    except OSError:
        return None


def recent_list():
    return _read_lines(_RECENT_PATHS)[:_RECENT_MAX]


def recent_add(path):
    if not path:
        return
    items = [path] + [p for p in recent_list() if p != path]
    _write_lines(_RECENT_PATHS, items[:_RECENT_MAX])


def recent_get(index):
    """1-based index into recent list."""
    items = recent_list()
    i = int(index)
    if 1 <= i <= len(items):
        return items[i - 1]
    return None


def fav_list():
    return _read_lines(_FAV_PATHS)


def fav_add(path):
    items = fav_list()
    if path not in items:
        items.append(path)
        _write_lines(_FAV_PATHS, items)


def fav_del(path):
    items = [p for p in fav_list() if p != path]
    _write_lines(_FAV_PATHS, items)


def note_run(path, ms):
    global LAST_RUN_MS, LAST_RUN_FILE
    LAST_RUN_MS = ms
    LAST_RUN_FILE = path
