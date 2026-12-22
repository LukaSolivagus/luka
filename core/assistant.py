"""LUKA — orkestrasyon: tek karar noktası.

Girişi alır, komut işleyiciyi çalıştırır, hafızaya yazar ve yanıtı döndürür.
Yapay zekâ opsiyoneldir: erişilemezse temel komutlar yine çalışır.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from config import permissions, settings
from core.command_handler import Command, CommandHandler
from core.event_manager import EventManager
from core.session_manager import SessionManager


class Assistant:
    def __init__(
        self,
        handler: CommandHandler | None = None,
        events: EventManager | None = None,
        sessions: SessionManager | None = None,
    ) -> None:
        self.handler = handler or CommandHandler()
        self.events = events or EventManager()
        self.sessions = sessions or SessionManager()
        self.name = settings.ASSISTANT_NAME

    # --- ana giriş noktası ---------------------------------------------------
    def handle_input(self, text: str, source: str = "text") -> str:
        """Kullanıcıdan gelen metni işle ve yanıt döndür."""
        if not self.sessions.is_active:
            self.sessions.start()

        self.events.publish("command.received", {"text": text, "source": source})
        command = self.handler.handle(text, source=source)
        try:
            reply = self._dispatch(command)
        except permissions.PermissionDenied as exc:
            reply = f"Bu işlem izinli değil: {exc}"
            self.events.publish("permission.denied", {"intent": command.intent, "text": text})
        except Exception as exc:  # beklenmeyen hata: uygulama çökmesin
            reply = "Bir sorun oluştu, lütfen tekrar dene."
            self.events.publish("error", {"error": str(exc), "intent": command.intent})

        self.events.publish("command.executed", {"intent": command.intent, "reply": reply})
        return reply

    # --- yönlendirme ---------------------------------------------------------
    def _dispatch(self, command: Command) -> str:
        intent = command.intent

        if intent == "greeting":
            return f"Merhaba, ben {self.name}. Ne yapmamı istersin?"
        if intent == "time":
            return f"Şu an {datetime.now().strftime('%H:%M')}."
        if intent == "system_info":
            return self._system_info()
        if intent == "open_app":
            return self._open_app(command.args.get("target", ""))
        if intent == "close_app":
            return self._close_app(command.args.get("target", ""))
        if intent == "web_search":
            return self._web_search(command.args.get("query", ""))
        if intent == "memory_search":
            return "Hafıza modülü henüz bağlı değil."
        if intent == "help":
            return self._help()
        if intent == "exit":
            self.sessions.close()
            return "Görüşürüz."
        # unknown → yapay zekâ (varsa)
        return self._ai_fallback(command.raw)

    # --- araç köprüleri (Faz 4'te doldurulacak) -----------------------------
    def _system_info(self) -> str:
        return "Sistem bilgisi modülü henüz bağlı değil."

    def _open_app(self, target: str) -> str:
        if not target:
            return "Hangi uygulamayı açmamı istersin?"
        return f"Uygulama açma modülü henüz bağlı değil: {target}"

    def _close_app(self, target: str) -> str:
        if not target:
            return "Hangi uygulamayı kapatmamı istersin?"
        return f"Uygulama kapatma modülü henüz bağlı değil: {target}"

    def _web_search(self, query: str) -> str:
        if not query:
            return "Ne aramamı istersin?"
        return f"Web arama modülü henüz bağlı değil: {query}"

    def _ai_fallback(self, text: str) -> str:
        if not settings.AI_ENABLED:
            return "Bunu anlayamadım. Yapay zekâ şu anda kapalı, temel komutlardan birini dene (yardım)."
        return "Yapay zekâ modülü henüz bağlı değil."

    def _help(self) -> str:
        return (
            "Şunları yapabilirim: merhaba, saat kaç, sistem durumu, "
            "<uygulama> aç, <uygulama> kapat, ara: <konu>, yardım, çık."
        )
