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
        self.pending_app: str | None = None
        self.pending_search: str | None = None
        self.pending_system: str | None = None

    # --- ana giriş noktası ---------------------------------------------------
    def handle_input(self, text: str, source: str = "text") -> str:
        """Kullanıcıdan gelen metni işle ve yanıt döndür."""
        if not self.sessions.is_active:
            self.sessions.start()
        session = self.sessions.current
        if session is not None:
            session.touch()

        self.events.publish("command.received", {"text": text, "source": source})

        # Düzeltme bekliyorsak bu cümleyi doğru bilgi olarak işle
        if self.memory is not None and getattr(self.memory, "pending_correction", False):
            self.memory.pending_correction = False
            extracted = self.memory.consider(text)
            if extracted is not None:
                result = self.memory.updater.add_or_update(
                    extracted.content, kind=extracted.kind,
                    subject=extracted.subject, source="correction",
                    confidence=extracted.confidence,
                )
                self.events.publish("command.executed", {"intent": "memory_correct", "reply": result.message})
                if self.memory is not None:
                    try:
                        self.memory.log_exchange(text, result.message, "memory_correct")
                    except Exception:
                        pass
                return result.message
            return "Bu bilgiyi anlayamadım efendim. Örnek: 'Ahmet'in doğum günü 20 Mayıs'."

        # Onay bekleyen hafıza bilgisi varsa "evet/hayır" onu çözer
        confirmation = (self._handle_system_confirmation(text)
                        or self._handle_search_confirmation(text)
                        or self._handle_app_confirmation(text)
                        or self._handle_confirmation(text))
        if confirmation is not None:
            self.events.publish("command.executed", {"intent": "memory_confirm", "reply": confirmation})
            if self.memory is not None:
                try:
                    self.memory.log_exchange(text, confirmation, "memory_confirm")
                except Exception:
                    pass
            return confirmation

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

        # Faz 4: konuşmadan hatırlanabilir bilgi çıkar (onay ister)
        if command.intent in ("unknown", "greeting") and self.memory is not None:
            try:
                extracted = self.memory.consider(text)
                if extracted is not None:
                    self.memory.pending = {
                        "content": extracted.content,
                        "kind": extracted.kind,
                        "subject": extracted.subject,
                        "confidence": extracted.confidence,
                    }
                    reply = (
                        f"{reply}\n\nBu bilgiyi hafızama kaydetmemi ister misiniz efendim? "
                        f"({extracted.content})"
                    )
            except Exception:
                pass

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
        if intent == "volume":
            return self._volume(command.args.get("level", 50))
        if intent == "lock":
            return self._system_action("lock")
        if intent == "sleep":
            return self._system_action("sleep")
        if intent == "shutdown":
            return self._system_action("shutdown")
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
        if intent == "memory_list":
            return self._memory_list()
        if intent == "memory_show_subject":
            return self._memory_show_subject(command.args.get("subject", ""))
        if intent == "memory_delete":
            return self._memory_delete(command.args.get("query", ""))
        if intent == "memory_correct":
            return self._memory_correct(command.args.get("query", ""))
        if intent == "memory_pause":
            return self._memory_pause(True)
        if intent == "memory_resume":
            return self._memory_pause(False)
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

    def _volume(self, level: int) -> str:
        if not self.use_tools:
            return "Ses kontrolü modülü bağlı değil efendim."
        permissions.require("system_control", "volume")
        from tools import system_control

        ok, msg = system_control.set_volume(level)
        return msg if ok else f"Ses ayarlanamadı efendim: {msg}"

    def _system_action(self, action: str) -> str:
        """Kilitle / uyku / kapat — onay ister (CONFIRM)."""
        if not self.use_tools:
            return "Sistem kontrolü modülü bağlı değil efendim."
        permissions.require("system_control", action)
        labels = {"lock": "kilitleme", "sleep": "uykuya alma", "shutdown": "kapatma"}
        if action != "lock":
            # Onay gerektiren işlem: kullanıcıya sor
            self.pending_system = action
            return (f"Bilgisayarı {labels.get(action, action)} işlemini onaylıyor musunuz efendim? "
                    "Evet derseniz yapacağım.")
        from tools import system_control

        ok, msg = system_control.lock()
        return msg if ok else f"Kilitlenemedi efendim: {msg}"

    def _open_app(self, target: str) -> str:
        if not target:
            return "Hangi uygulamayı açmamı istersiniz efendim?"
        if not self.use_tools:
            return f"Uygulama açma modülü bağlı değil: {target}"
        permissions.require("application_control", "open")
        from tools import application_control

        ok, msg = application_control.open_app(target)
        if ok:
            return f"{target} açılıyor efendim."

        # Yanlış yazım mı? En yakın uygulamayı öner ve onay bekle
        suggestion, score = application_control.suggest(target)
        if suggestion and score >= 0.6:
            self.pending_app = suggestion
            return (
                f"'{target}' adında bir uygulama bulamadım efendim. "
                f"'{suggestion}' mi demek istediniz?"
            )
        return f"Açamadım: {msg}"
        if not self.use_tools:
            return f"Uygulama açma modülü bağlı değil: {target}"
        permissions.require("application_control", "open")
        from tools import application_control

        ok, msg = application_control.open_app(target)
        if ok:
            return f"{target} açılıyor efendim."

        # Yanlış yazım mı? En yakın uygulamayı öner ve onay bekle
        suggestion, score = application_control.suggest(target)
        if suggestion and score >= 0.6:
            self.pending_app = suggestion
            return (
                f"'{target}' adında bir uygulama bulamadım efendim. "
                f"'{suggestion}' mi demek istediniz?"
            )
        return f"Açamadım: {msg}"

    def _close_app(self, target: str) -> str:
        if not target:
            return "Hangi uygulamayı kapatmamı istersiniz efendim?"
        if not self.use_tools:
            return f"Uygulama kapatma modülü bağlı değil: {target}"
        permissions.require("application_control", "close")
        from tools import application_control

        # "hesap makinesini" → uygulamanın gerçek adı (calc.exe) üzerinden kapat
        try:
            resolved = application_control.resolve(target)
        except Exception:
            resolved = target
        display = target
        if resolved and resolved.lower() != target.lower():
            import os as _os

            display = _os.path.splitext(_os.path.basename(resolved))[0]

        ok, msg = application_control.close_app(target)
        if not ok and display != target:
            ok, msg = application_control.close_app(display)
        if ok:
            return f"{target} kapatıldı efendim."

        suggestion, score = application_control.suggest(target)
        if suggestion and score >= 0.6:
            self.pending_app = suggestion
            return (
                f"'{target}' adında açık bir uygulama bulamadım efendim. "
                f"'{suggestion}' mi demek istediniz?"
            )
        return f"Kapatamadım: {msg}"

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

        result = web_search.search_text(query)
        if "Aramayı tarayıcıda açmamı ister misiniz" in result:
            # onay için beklet; "evet" derse tarayıcıda açar
            self.pending_search = query
        return result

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
        # yalnızca hafıza kayıtları, tekrarsız
        lines: list[str] = []
        for h in hits:
            if h.kind != "memory":
                continue
            text = h.content.strip()
            if text and text not in lines:
                lines.append(text)
        if not lines:
            return "Hafızamda bununla ilgili bir şey bulamadım efendim."
        return "Hatırladıklarım:\n" + "\n".join(f"- {t}" for t in lines[:5])

    # --- hafıza yönetimi (Faz 4) ---------------------------------------------
    def _handle_confirmation(self, text: str) -> str | None:
        """Onay bekleyen hafıza bilgisi varsa 'evet'/'hayır' ile çöz."""
        if self.memory is None or not getattr(self.memory, "pending", None):
            return None
        lowered = (text or "").strip().lower()
        if lowered in ("evet", "evet kaydet", "kaydet", "tabii", "olur", "evet efendim"):
            result = self.memory.confirm_pending()
            return result.message if result else "Kaydettim efendim."
        if lowered in ("hayır", "hayir", "vazgeç", "vazgec", "istemiyorum", "hayır kaydetme"):
            self.memory.reject_pending()
            return "Peki efendim, kaydetmedim."
        return None

    def _handle_system_confirmation(self, text: str) -> str | None:
        """'Bilgisayarı kapatayım mı?' onayını çöz."""
        if not self.pending_system:
            return None
        lowered = (text or "").strip().lower()
        action = self.pending_system
        if lowered in ("evet", "evet yap", "onaylıyorum", "tabii", "olur", "evet efendim"):
            self.pending_system = None
            from tools import system_control

            fn = getattr(system_control, action, None)
            if fn is None:
                return "Bu işlemi yapamıyorum efendim."
            ok, msg = fn()
            return msg if ok else f"Yapılamadı efendim: {msg}"
        if lowered in ("hayır", "hayir", "vazgeç", "vazgec", "istemiyorum", "iptal"):
            self.pending_system = None
            return "Peki efendim, iptal ettim."
        return None

    def _handle_search_confirmation(self, text: str) -> str | None:
        """'Aramayı tarayıcıda açayım mı?' onayını çöz."""
        if not self.pending_search:
            return None
        lowered = (text or "").strip().lower()
        if lowered in ("evet", "evet aç", "aç", "tabii", "olur", "evet efendim"):
            query = self.pending_search
            self.pending_search = None
            from tools import web_search

            ok = web_search.open_in_browser(query)
            return ("Tarayıcıda açtım efendim." if ok
                    else "Tarayıcıyı açamadım efendim.")
        if lowered in ("hayır", "hayir", "vazgeç", "vazgec", "istemiyorum"):
            self.pending_search = None
            return "Peki efendim."
        return None

    def _handle_app_confirmation(self, text: str) -> str | None:
        """'gople' → 'google mi demek istediniz?' onayını çöz."""
        if not self.pending_app:
            return None
        lowered = (text or "").strip().lower()
        if lowered in ("evet", "evet aç", "aç", "tabii", "olur", "evet efendim"):
            target = self.pending_app
            self.pending_app = None
            return self._open_app(target)
        if lowered in ("hayır", "hayir", "vazgeç", "vazgec", "istemiyorum", "hayır açma"):
            self.pending_app = None
            return "Peki efendim."
        return None

    def _memory_list(self) -> str:
        if self.memory is None:
            return "Hafıza modülü henüz bağlı değil efendim."
        permissions.require("memory", "read")
        rows = self.memory.all(limit=20)
        if not rows:
            return "Hafızamda henüz bir bilgi yok efendim."
        lines: list[str] = []
        seen: set[str] = set()
        for r in rows:
            content = (r.get("content") or "").strip()
            if not content or content.lower() in seen:
                continue
            seen.add(content.lower())
            label = self.memory.kind_label(r.get("kind", "info"))
            lines.append(f"- ({label}) {content}")
        return "Hafızamda şunlar var efendim:\n" + "\n".join(lines)

    def _memory_show_subject(self, subject: str) -> str:
        if self.memory is None:
            return "Hafıza modülü henüz bağlı değil efendim."
        if not subject:
            return "Kimin hakkında bilgi istediğinizi söyler misiniz efendim?"
        permissions.require("memory", "read")
        rows = self.memory.db.find_memories_by_subject(subject, limit=10)
        if not rows:
            hits = self.memory.recall(subject, limit=5)
            rows = [{"content": h.content} for h in hits]
        if not rows:
            return f"{subject} hakkında kayıtlı bir bilgim yok efendim."
        return f"{subject} hakkında bildiklerim:\n" + "\n".join(f"- {r['content']}" for r in rows)

    def _memory_delete(self, query: str) -> str:
        if self.memory is None:
            return "Hafıza modülü henüz bağlı değil efendim."
        if not query:
            return "Hangi bilgiyi silmemi istersiniz efendim?"
        permissions.require("memory", "write")
        hits = self.memory.recall(query, limit=3)
        if not hits:
            return "Bunu hafızamda bulamadım efendim."
        top = hits[0]
        if top.id is not None:
            self.memory.delete(top.id)
        else:
            # konuşma kaydında geçiyorsa oradan da sil
            try:
                self.memory.db.execute("DELETE FROM messages WHERE content LIKE ?", (f"%{top.content}%",))
            except Exception:
                pass
        return f"Silindi efendim: {top.content}"

    def _memory_correct(self, query: str) -> str:
        if self.memory is None:
            return "Hafıza modülü henüz bağlı değil efendim."
        # "şu bilgiyi düzelt: Ahmet'in doğum günü 20 Mayıs" → doğrudan güncelle
        if query:
            extracted = self.memory.consider(query) or None
            if extracted is not None:
                result = self.memory.updater.add_or_update(
                    extracted.content, kind=extracted.kind,
                    subject=extracted.subject, source="correction",
                    confidence=extracted.confidence,
                )
                return result.message
            return ("Doğru bilgiyi anlayamadım efendim. Örnek: "
                    "'Ahmet'in doğum günü 20 Mayıs' gibi yazın.")
        self.memory.pending_correction = True
        return ("Hangi bilgiyi düzeltmemi istediğinizi ve doğrusunu yazar mısınız efendim? "
                "Örnek: 'Ahmet'in doğum günü 20 Mayıs' deyin, ben güncelleyeyim.")

    def _memory_pause(self, pause: bool) -> str:
        if self.memory is None:
            return "Hafıza modülü henüz bağlı değil efendim."
        self.memory.paused = pause
        if pause:
            return "Hafızayı geçici olarak durdurdum efendim. Yeni bilgi kaydetmeyeceğim."
        return "Hafızayı yeniden açtım efendim."

    def _ai_fallback(self, text: str) -> str:
        # Faz 4.7: önce hafızada doğrudan cevap var mı?
        if self.memory is not None:
            try:
                direct = self.memory.retriever.answer_direct(text)
                if direct:
                    return direct
            except Exception:
                pass

        if self.ai is not None:
            # Hafızadaki ilgili bilgileri bağlam olarak ver
            prompt = text
            if self.memory is not None:
                try:
                    context = self.memory.retriever.context_text(text, limit=3)
                    if context:
                        prompt = f"{context}\n\nKullanıcı sordu: {text}"
                except Exception:
                    pass
            return self.ai.answer(prompt)
        if not settings.AI_ENABLED:
            return "Bunu anlayamadım efendim. Yapay zekâ şu anda kapalı; \"yardım\" yazarsanız yapabildiklerimi söylerim."
        return "Yapay zekâ modülü henüz bağlı değil efendim."

    def _help(self) -> str:
        return (
            "Elbette efendim. Şunları yapabilirim:\n"
            "• saat kaç, tarih ne\n"
            "• sistem durumu (CPU, RAM, disk, pil)\n"
            "• bir uygulamayı aç ya da kapat (örnek: Chrome'u aç, hesap makinesini kapat)\n"
            "• yanlış yazılan adı düzeltirim (örnek: gople aç → google chrome mu demek istediniz?)\n"
            "• internette ara (örnek: ara: hava durumu)\n"
            "• ses seviyesini ayarla (örnek: ses seviyesini 50 yap)\n"
            "• bilgisayarı kilitle, uykuya al, kapat (onayınızla)\n"
            "• hatırla <not>, hatırlıyor musun <konu>, hakkımda ne biliyorsun\n"
            "• hafızayı durdur / hafızayı aç, bilgiyi sil, düzelt\n"
            "• normal sohbet edebilirim\n"
            "Çıkmak için çık yazın efendim."
        )
