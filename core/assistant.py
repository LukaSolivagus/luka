"""LUKA — orkestrasyon: tek karar noktası.

Girişi alır, komut işleyiciyi çalıştırır, hafızaya yazar ve yanıtı döndürür.
Yapay zekâ opsiyoneldir: erişilemezse temel komutlar yine çalışır.
"""
from __future__ import annotations

from datetime import datetime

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
        memory=None,
        ai=None,
        use_tools: bool = True,
    ) -> None:
        self.handler = handler or CommandHandler()
        self.events = events or EventManager()
        self.sessions = sessions or SessionManager()
        self.name = settings.ASSISTANT_NAME
        self.memory = memory
        self.ai = ai
        self.use_tools = use_tools

    # --- ana giriş noktası ---------------------------------------------------
    def handle_input(self, text: str, source: str = "text") -> str:
        """Kullanıcıdan gelen metni işle ve yanıt döndür."""
        if not self.sessions.is_active:
            self.sessions.start()
        session = self.sessions.current
        if session is not None:
            session.touch()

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
        if self.memory is not None:
            try:
                self.memory.log_exchange(text, reply, command.intent)
            except Exception:
                pass
        return reply

    # --- yönlendirme ---------------------------------------------------------
    def _dispatch(self, command: Command) -> str:
        intent = command.intent

        if intent == "greeting":
            return f"Merhaba efendim, ben {self.name}. Size nasıl yardımcı olabilirim?"
        if intent == "time":
            return f"Şu an saat {datetime.now().strftime('%H:%M')} efendim."
        if intent == "date":
            return f"Bugün {datetime.now().strftime('%d.%m.%Y')} efendim."
        if intent == "system_info":
            return self._system_info()
        if intent == "open_app":
            return self._open_app(command.args.get("target", ""))
        if intent == "close_app":
            return self._close_app(command.args.get("target", ""))
        if intent == "list_apps":
            return self._list_apps()
        if intent == "web_search":
            return self._web_search(command.args.get("query", ""))
        if intent == "remember":
            return self._remember(command.args.get("content", ""))
        if intent == "memory_search":
            return self._memory_search(command.args.get("query", "") or command.raw)
        if intent == "help":
            return self._help()
        if intent == "exit":
            self.sessions.close()
            return "Görüşmek üzere efendim."
        # unknown → yapay zekâ (varsa)
        return self._ai_fallback(command.raw)

    # --- araç köprüleri ------------------------------------------------------
    def _system_info(self) -> str:
        if not self.use_tools:
            return "Sistem bilgisi modülü bağlı değil efendim."
        permissions.require("system_control", "info")
        from tools import system_control

        return system_control.info_text()

    def _open_app(self, target: str) -> str:
        if not target:
            return "Hangi uygulamayı açmamı istersiniz efendim?"
        if not self.use_tools:
            return f"Uygulama açma modülü bağlı değil: {target}"
        permissions.require("application_control", "open")
        from tools import application_control

        ok, msg = application_control.open_app(target)
        return f"{target} açılıyor efendim." if ok else f"Açamadım: {msg}"
        if not self.use_tools:
            return f"Uygulama açma modülü bağlı değil: {target}"
        permissions.require("application_control", "open")
        from tools import application_control

        ok, msg = application_control.open_app(target)
        return f"{target} açılıyor efendim." if ok else f"Açamadım: {msg}"

    def _close_app(self, target: str) -> str:
        if not target:
            return "Hangi uygulamayı kapatmamı istersiniz efendim?"
        if not self.use_tools:
            return f"Uygulama kapatma modülü bağlı değil: {target}"
        permissions.require("application_control", "close")
        from tools import application_control

        ok, msg = application_control.close_app(target)
        return f"{target} kapatıldı efendim." if ok else f"Kapatamadım: {msg}"

    def _list_apps(self) -> str:
        if not self.use_tools:
            return "Uygulama listesi modülü bağlı değil efendim."
        from tools import application_control

        names = application_control.list_running(limit=15)
        return "Çalışan uygulamalar: " + ", ".join(names) if names else "Çalışan uygulama listesini okuyamadım efendim."

    def _web_search(self, query: str) -> str:
        if not query:
            # "Google'da ara" → tarayıcıda Google aç
            ok, msg = self._open_url("https://www.google.com")
            return msg if ok else "Ne aramamı istersin?"
        if not self.use_tools:
            return f"Web arama modülü bağlı değil: {query}"
        permissions.require("web_search", "search")
        from tools import web_search

        return web_search.search_text(query)

    def _open_url(self, url: str) -> tuple[bool, str]:
        import webbrowser

        try:
            webbrowser.open(url)
            return True, "Tarayıcı açılıyor efendim."
        except Exception as exc:
            return False, f"Tarayıcı açılamadı: {exc}"

    def _remember(self, content: str) -> str:
        if not content:
            return "Neyi hatırlamamı istersiniz efendim?"
        if self.memory is None:
            return "Hafıza modülü henüz bağlı değil efendim."
        permissions.require("memory", "write")
        self.memory.remember(content)
        return f"Kaydettim efendim: {content}"

    def _memory_search(self, query: str) -> str:
        if self.memory is None:
            return "Hafıza modülü henüz bağlı değil efendim."
        permissions.require("memory", "read")
        hits = self.memory.recall(query)
        if not hits:
            return "Hafızamda bununla ilgili bir şey bulamadım efendim."
        return "Hatırladıklarım:\n" + "\n".join(f"- {h.content}" for h in hits[:5])

    def _ai_fallback(self, text: str) -> str:
        if self.ai is not None:
            return self.ai.answer(text)
        if not settings.AI_ENABLED:
            return "Bunu anlayamadım efendim. Yapay zekâ şu anda kapalı; \"yardım\" yazarsanız yapabildiklerimi söylerim."
        return "Yapay zekâ modülü henüz bağlı değil efendim."

    def _help(self) -> str:
        return (
            "Elbette efendim. Şunları yapabilirim: "
            "saat kaç, tarih ne, sistem durumu, "
            "bir uygulamayı aç ya da kapat (örnek: Chrome'u aç), "
            "internette ara (örnek: ara: hava durumu), "
            "bir şeyi hatırlamamı isteyin (örnek: hatırla süt al), "
            "hatırladıklarımı sorun (örnek: hatırlıyor musun süt), "
            "çalışan uygulamaları sayayım, "
            "ayrıca normal sohbet edebilirim. Çıkmak için çık yazın efendim."
        )
