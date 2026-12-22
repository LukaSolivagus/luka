from core.command_handler import CommandHandler, detect_intent


def test_selamlama():
    assert detect_intent("Merhaba").intent == "greeting"


def test_saat():
    assert detect_intent("saat kaç").intent == "time"


def test_uygulama_acma_hedefi():
    cmd = detect_intent("Chrome'u aç")
    assert cmd.intent == "open_app"
    assert cmd.args["target"] == "chrome"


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


def test_tarih_sorusu():
    assert detect_intent("Tarih ne?").intent == "date"


def test_oturum_bitirme():
    assert detect_intent("Oturumu bitir").intent == "exit"
    assert detect_intent("LUKA'yı kapat").intent == "exit"


def test_google_da_ara():
    assert detect_intent("Google'da ara").intent == "web_search"
    assert detect_intent("Google'da hava durumu ara").args["query"] == "hava durumu"


def test_hesap_makinesi_hedefi():
    assert detect_intent("Hesap makinesini aç").intent == "open_app"


def test_simdi_oneki_atilir():
    assert detect_intent("şimdi VS Code'u aç").args["target"] == "vs code"
