from tools import application_control, system_control, web_search
from voice import wake_word


def test_uygulama_adi_cozumlenir():
    assert application_control.resolve("notepad") == "notepad.exe"
    assert application_control.resolve("hesap makinesi") == "calc.exe"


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
