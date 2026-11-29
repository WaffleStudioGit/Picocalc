"""Append-only CSV logger for short sensor sessions."""

import os


class CsvLog:
    def __init__(self, path="/sd/log.csv", header=None):
        self.path = path
        d = path.rfind("/")
        if d > 0:
            try:
                os.mkdir(path[:d])
            except OSError:
                pass
        self._new = False
        try:
            os.stat(path)
        except OSError:
            self._new = True
        if self._new and header:
            self.row(header)

    def row(self, values):
        parts = []
        for v in values:
            parts.append(str(v))
        line = ",".join(parts) + "\n"
        with open(self.path, "a") as f:
            f.write(line)


def open_log(path="/sd/log.csv", header=None):
    return CsvLog(path, header)
