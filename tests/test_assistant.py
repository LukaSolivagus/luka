from core.assistant import Assistant
from core.event_manager import EventManager


def test_merhaba_yaniti():
    reply = Assistant().handle_input("merhaba")
    assert "Luka" in reply


def test_saat_yaniti():
    reply = Assistant().handle_input("saat kaç")
    assert ":" in reply


def test_ai_kapaliyken_anlasilmayan_komut_cokmez():
    # AI kapalıyken (ai=None) anlaşılmayan istek çökmeden anlamlı mesaj dönmeli
    reply = Assistant().handle_input("bana bir hikâye anlat")
    lowered = reply.lower()
    assert "anlayamadım" in lowered or "bağlı değil" in lowered or "kullanılamıyor" in lowered


def test_cikis_oturumu_kapatir():
    assistant = Assistant()
    assistant.handle_input("merhaba")
    assistant.handle_input("çık")
    assert assistant.sessions.is_active is False


def test_olaylar_yayinlanir():
    events = EventManager()
    seen = []
    events.subscribe("command.executed", lambda data: seen.append(data))
    Assistant(events=events).handle_input("merhaba")
    assert seen and seen[0]["intent"] == "greeting"


def test_hedefsiz_acma_uyarir():
    reply = Assistant().handle_input("aç")
    assert "Hangi uygulamayı" in reply
