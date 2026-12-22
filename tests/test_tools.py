from tools import application_control, system_control, web_search
from voice import wake_word


def test_uygulama_adi_cozumlenir():
    # Taranmış listeye göre tam yol dönebilir; ad her durumda doğru uygulamaya gitmeli
    assert "notepad" in application_control.resolve("notepad").lower()
    assert "calc" in application_control.resolve("hesap makinesi").lower()


def test_uygulama_eki_kirpilir():
    assert application_control.resolve("chrome'u") == "chrome.exe"


def test_bilinmeyen_uygulama_adi_aynen_doner():
    assert application_control.resolve("benim_uygulamam") == "benim_uygulamam"


def test_sistem_bilgisi_metni():
    text = system_control.info_text()
    assert text and ("CPU" in text or "okunamadı" in text)


def test_web_arama_bos_sorgu():
    assert web_search.search("") == []


def test_uyandirma_kelimesi():
    assert wake_word.contains_wake_word("Luka, saat kaç")
    assert not wake_word.contains_wake_word("saat kaç")


def test_uyandirma_kelimesi_temizlenir():
    assert wake_word.strip_wake_word("Luka, saat kaç") == "saat kaç"


def test_taranan_uygulama_acilir(monkeypatch):
    """Taranmış listeden bilinmeyen bir uygulama bulunabilmeli."""
    from tools import app_scanner

    monkeypatch.setattr(app_scanner, "ensure_scanned", lambda: {"benim uygulamam": r"C:\Program Files\Benim\benim.exe"})
    assert application_control.resolve("benim uygulamam") == r"C:\Program Files\Benim\benim.exe"


def test_iyelik_ekli_ad():
    assert "whatsapp" in application_control.resolve("whatsapp i").lower()
    assert "steam" in application_control.resolve("steam i").lower()


def test_ilk_kurulum_taramasi_yoksa_bos():
    from tools import app_scanner

    assert isinstance(app_scanner.load(), dict)


def test_ses_oturumu_yoksa_cokmez():
    from voice.voice_session import VoiceSession

    class FakeAssistant:
        def handle_input(self, text):
            return f"cevap: {text}"

    vs = VoiceSession(FakeAssistant())
    assert vs.running is False
    vs.stop()  # başlatılmadan durdurma güvenli olmalı


def test_uyandirma_kelimesi():
    from voice import wake_word

    assert wake_word.contains_wake_word("Luka, saat kaç")
    assert wake_word.strip_wake_word("Luka, saat kaç") == "saat kaç"
    assert not wake_word.contains_wake_word("merhaba")


def test_sesli_okuma_kesme():
    from voice import text_to_speech as tts

    assert tts.stop() in (True, False)


def test_konusma_normalize():
    from voice.normalizer import normalize

    assert normalize("Luka saat kaç") == "luka saat kaç"
    assert normalize("luka, hesap makinasını aç") == "luka, hesap makinesi aç"
    assert normalize("Google da hava durumu ara") == "google da hava durumu ara"


def test_gelismis_dinleme_hazir():
    from voice import listening

    assert listening.available() is True


def test_dinleme_sessizlikte_cokmez():
    from voice import listening

    # mikrofon sessizken bile çökmemeli; None ya da boş metin döner
    result = listening.listen_phrase(timeout=1.5, phrase_limit=2.0)
    assert result is None or isinstance(result, str)
