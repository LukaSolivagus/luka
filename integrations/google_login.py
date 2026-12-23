"""LUKA — Google girişini ayrı süreçte başlatır (tarayıcı açılır).

Kullanım: python -m integrations.google_login
"""
from __future__ import annotations

import sys


def main() -> int:
    from integrations import google_auth

    result = google_auth.connect(interactive=True)
    print(result.message)
    return 0 if result.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
