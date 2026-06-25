from __future__ import annotations

import time


def simple_repr(obj) -> str:
    args = []
    for name in ("old_sr", "new_sr", "cutoffs", "stride", "pad", "zeros", "fft"):
        if hasattr(obj, name):
            args.append(f"{name}={getattr(obj, name)!r}")
    return f"{obj.__class__.__name__}({', '.join(args)})"


class Chrono:
    def __enter__(self):
        self._t0 = time.time()
        return self

    def __exit__(self, exc_type, exc, tb):
        self.duration = time.time() - self._t0
        return False


class MarkdownTable:
    def __init__(self, headers):
        self.headers = list(headers)
        self.rows = []

    def header(self):
        self.rows.append(self.headers)

    def line(self, row):
        self.rows.append(list(row))
