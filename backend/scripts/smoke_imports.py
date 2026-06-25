from __future__ import annotations

import sys


def main() -> int:
    try:
        import julius
        print(f"julius ok: {julius.__file__}")
    except Exception as exc:
        print(f"julius import failed: {exc}")
        return 1

    try:
        import pyannote.audio  # noqa: F401
        print("pyannote.audio ok")
    except Exception as exc:
        print(f"pyannote.audio import failed: {exc}")
        return 2

    return 0


if __name__ == "__main__":
    raise SystemExit(main())