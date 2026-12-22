"""LUKA — giriş noktası.

Programı başlatır, günlüğü ayarlar ve Core'u çalıştırır.
Kullanım:  python main.py                    (etkileşimli metin modu)
           python main.py "merhaba"          (tek komut)
           python main.py --gui              (masaüstü penceresi)
           python main.py --voice            (yanıtları sesli oku)
           python main.py --ai               (yapay zekâ açık)
"""
from __future__ import annotations

import sys

from config import settings
from core.assistant import Assistant
from core.logging_setup import setup_logging


def build_assistant(use_ai: bool = False) -> Assistant:
    """Core'u gerekli modüllerle kur. Modüller yoksa da çalışır."""
    memory = None
    try:
        from memory.memory_manager import MemoryManager

        memory = MemoryManager()
    except Exception:
        memory = None

    ai = None
    try:
        from ai.ai_manager import AIManager

        ai = AIManager(enabled=bool(use_ai or settings.AI_ENABLED))
    except Exception:
        ai = None

    return Assistant(memory=memory, ai=ai)


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    logger = setup_logging(settings.LOGS_DIR, settings.LOG_LEVEL)

    flags = {a for a in argv if a.startswith("--")}
    words = [a for a in argv if not a.startswith("--")]

    assistant = build_assistant(use_ai="--ai" in flags)
    logger.info("{} başlatıldı.", settings.ASSISTANT_NAME)

    # İlk kurulum taraması: sistemdeki uygulamaları tara (data/apps.json)
    try:
        from tools import app_scanner

        apps = app_scanner.ensure_scanned()
        if apps:
            logger.info("Sistem tarandı: {} uygulama bulundu.", len(apps))
    except Exception:
        pass

    if "--gui" in flags:
        from interface.desktop import DesktopApp

        DesktopApp(assistant=assistant, speak="--voice" in flags).run()
        return 0

    if words:
        print(assistant.handle_input(" ".join(words)))
        return 0

    speak = "--voice" in flags or settings.VOICE_ENABLED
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
        if speak:
            try:
                from voice.text_to_speech import speak as say

                say(reply)
            except Exception:
                pass
        if not assistant.sessions.is_active:
            break
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
