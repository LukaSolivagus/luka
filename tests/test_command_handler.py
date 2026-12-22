from core.command_handler import CommandHandler, detect_intent


def test_selamlama():
    assert detect_intent("Merhaba").intent == "greeting"


def test_saat():
    assert detect_intent("saat kaç").intent == "time"


def test_uygulama_acma_hedefi():
    cmd = detect_intent("Chrome'u aç")
    assert cmd.intent == "open_app"
    assert cmd.args["target"] == "chrome'u"


def test_uygulama_acma_onekli():
    cmd = detect_intent("aç notepad")
    assert cmd.intent == "open_app"
    assert cmd.args["target"] == "notepad"


def test_web_arama():
    cmd = detect_intent("ara: hava durumu")
    assert cmd.intent == "web_search"
    assert cmd.args["query"] == "hava durumu"


def test_anlasilmayan():
    assert detect_intent("bugün bana bir şiir yaz").intent == "unknown"


def test_handler_kaynagi_isaretler():
    cmd = CommandHandler().handle("merhaba", source="voice")
    assert cmd.source == "voice"
    assert cmd.intent == "greeting"
