"""LUKA — giriş noktası.

Programı başlatır, günlüğü ayarlar ve Core'u çalıştırır.
Kullanım:  python main.py                    (etkileşimli metin modu)
           python main.py "merhaba"          (tek komut)
           python main.py --gui              (masaüstü penceresi)
           python main.py --voice            (yanıtları sesli oku)
           python main.py --ai               (yapay zekâ açık)
           python main.py --voice-session    (sesli oturum: "Luka" deyip konuş)
           python main.py --help             (bu yardımı göster)
"""
from __future__ import annotations

import sys
import time

from config import settings
from core.assistant import Assistant
from core.logging_setup import setup_logging


HELP_TEXT = """LUKA — kişisel yapay zekâ asistanı

KULLANIM
  python main.py                    Etkileşimli metin modu
  python main.py "saat kaç"         Tek komut çalıştır ve çık
  python main.py --gui              Masaüstü penceresi (PySide6)
  python main.py --voice            Yanıtları sesli oku
  python main.py --voice-session    Sesli oturum ("Luka" deyip konuş)
  python main.py --ai               Yapay zekâyı aç (varsayılan: .env)
  python main.py --help             Bu yardımı göster

ÖRNEK KOMUTLAR
  merhaba                       Selamlaşma
  saat kaç / tarih ne           Saat ve tarih
  sistem durumu                 CPU, RAM, disk, pil
  Chrome'u aç / kapat           Uygulama aç/kapat
  hesap makinesini aç           Uygulama aç (Mağaza uygulamaları dahil)
  gople aç                      Yanlış yazımda öneri: "google chrome mu demek istediniz?"
  ara: hava durumu              İnternette ara
  ses seviyesini 50 yap         Ses seviyesi
  bilgisayarı kilitle           Ekranı kilitle
  hatırla <not>                 Hafızaya kaydet
  hatırlıyor musun <konu>       Hafızadan ara
  hakkımda ne biliyorsun        Hafızadaki her şey
  hafızayı durdur / hafızayı aç Hafıza kaydını aç/kapat
  yardım / çık                  Yardım, çıkış

AYARLAR (.env)
  LUKA_AI_ENABLED=1             Yapay zekâ açık
  LUKA_AI_PREFER_LOCAL=1        Yerel modeli tercih et
  LUKA_LOCAL_AI_MODEL=llama3.2  Yerel model adı
  LUKA_VOICE_ENABLED=1          Sesli yanıt
  LUKA_IDLE_TIMEOUT=900         Hareketsizlik süresi (saniye)
"""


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

    if "--help" in flags or "-h" in argv:
        print(HELP_TEXT)
        return 0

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

    if "--voice-session" in flags:
        from voice.voice_session import VoiceSession

        vs = VoiceSession(
            assistant,
            on_text=lambda user, reply: print(
                f"Sen: {user}\n{settings.ASSISTANT_NAME}: {reply}" if user else f"{settings.ASSISTANT_NAME}: {reply}"
            ),
        )
        if not vs.available():
            print("Sesli oturum başlatılamadı: mikrofon veya ses paketleri bulunamadı.")
            return 1
        print(f"{settings.ASSISTANT_NAME} dinliyor. 'Luka' deyin (çıkmak için Ctrl+C).")
        vs.start()
        try:
            while vs.running:
                time.sleep(0.5)
        except KeyboardInterrupt:
            vs.stop()
            print("\nSesli oturum kapatıldı.")
        return 0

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
