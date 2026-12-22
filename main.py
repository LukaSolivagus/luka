"""LUKA — giriş noktası.

Programı başlatır, günlüğü ayarlar ve Core'u çalıştırır.
Kullanım:  python main.py            (etkileşimli metin modu)
           python main.py "merhaba"  (tek komut)
"""
from __future__ import annotations

import sys

from config import settings
from core.assistant import Assistant
from core.logging_setup import setup_logging


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    logger = setup_logging(settings.LOGS_DIR, settings.LOG_LEVEL)
    assistant = Assistant()
    logger.info("{} başlatıldı.", settings.ASSISTANT_NAME)

    if argv:
        print(assistant.handle_input(" ".join(argv)))
        return 0

    print(f"{settings.ASSISTANT_NAME} hazır. Çıkmak için 'çık' yaz.")
    while True:
        try:
            text = input("Sen: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGörüşürüz.")
            break
        if not text:
            continue
        reply = assistant.handle_input(text)
        print(f"{settings.ASSISTANT_NAME}: {reply}")
        if not assistant.sessions.is_active:
            break
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
