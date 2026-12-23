"""Faz 4 — hafıza sistemi testleri."""
from memory.database import Database
from memory.memory_extractor import extract
from memory.memory_manager import MemoryManager
from memory.memory_validator import confidence_for, is_sensitive, is_valid


def _fresh():
    return MemoryManager(Database(":memory:"))


def test_bilgi_cikarilir():
    e = extract("Ahmet'in doğum günü 15 Mayıs")
    assert e is not None
    assert e.kind == "event"
    assert e.subject == "ahmet"
    assert "15 Mayıs" in e.content


def test_soru_cumlesi_bilgi_sayilmaz():
    assert extract("Ahmet'in doğum günü ne zamandı?") is None


def test_hassas_bilgi_kaydedilmez():
    assert is_sensitive("şifrem 12345") is True
    ok, _ = is_valid("şifrem 12345")
    assert ok is False


def test_kisa_bilgi_reddedilir():
    ok, _ = is_valid("ok")
    assert ok is False


def test_guven_duzeyi():
    assert confidence_for("Ahmet'in doğum günü 15 Mayıs") > 0.7
    assert confidence_for("") == 0.0


def test_kaydet_ve_hatirla():
    m = _fresh()
    mid = m.remember("Ahmet'in doğum günü 15 Mayıs", kind="event", subject="ahmet")
    assert mid > 0
    hits = m.recall("Ahmetin doğum günü ne zamandı")
    assert hits and "15 Mayıs" in hits[0].content


def test_anlamsal_arama_es_anlamli():
    m = _fresh()
    m.remember("Ahmet'in doğum günü 15 Mayıs", kind="event", subject="ahmet")
    hits = m.semantic_search("ahmet ne zaman doğdu")
    assert hits and "doğum günü" in hits[0].content


def test_kategoriye_gore_listeleme():
    m = _fresh()
    m.remember("Luka projesi Faz 4", kind="project", subject="luka")
    m.remember("toplantı 14:00", kind="event")
    assert len(m.by_kind("project")) == 1
    assert len(m.by_kind("event")) == 1


def test_guncelleme_ve_silme():
    m = _fresh()
    mid = m.remember("Ahmet'in doğum günü 15 Mayıs", kind="event", subject="ahmet")
    assert m.update(mid, "Ahmet'in doğum günü 20 Mayıs") is True
    assert "20 Mayıs" in m.all()[0]["content"]
    assert m.delete(mid) is True
    assert m.all() == []


def test_tekrar_ekleme_engellenir():
    m = _fresh()
    r1 = m.updater.add_or_update("Ahmet'in doğum günü 15 Mayıs", kind="event", subject="ahmet")
    assert r1.status == "added"
    r2 = m.updater.add_or_update("Ahmet'in doğum günü 15 Mayıs", kind="event", subject="ahmet")
    assert r2.status == "duplicate"


def test_celiskide_gunceller():
    m = _fresh()
    m.updater.add_or_update("Ahmet'in doğum günü 15 Mayıs", kind="event", subject="ahmet")
    r = m.updater.add_or_update("Ahmet'in doğum günü 20 Mayıs", kind="event", subject="ahmet")
    assert r.status in ("updated", "added")


def test_onay_akisi():
    m = _fresh()
    extracted = m.consider("Ayşe'nin doğum günü 3 Haziran")
    assert extracted is not None
    m.pending = {"content": extracted.content, "kind": extracted.kind,
                 "subject": extracted.subject, "confidence": extracted.confidence}
    result = m.confirm_pending()
    assert result is not None and result.status == "added"
    assert m.pending is None


def test_hafiza_durdurulabilir():
    m = _fresh()
    m.paused = True
    assert m.consider("Ahmet'in doğum günü 15 Mayıs") is None
    m.paused = False
    assert m.consider("Ahmet'in doğum günü 15 Mayıs") is not None


def test_ai_baglami_uretir():
    m = _fresh()
    m.remember("Ahmet'in doğum günü 15 Mayıs", kind="event", subject="ahmet")
    ctx = m.retriever.context_text("Ahmet'in doğum günü")
    assert "15 Mayıs" in ctx and "Hafızamdaki" in ctx


def test_dogrudan_cevap():
    m = _fresh()
    m.remember("Ahmet'in doğum günü 15 Mayıs", kind="event", subject="ahmet")
    ans = m.retriever.answer_direct("Ahmet'in doğum günü ne zamandı")
    assert ans and "15 Mayıs" in ans


def test_bulanik_uygulama_onerisi():
    from tools import application_control

    suggestion, score = application_control.suggest("gople")
    assert suggestion and score >= 0.6
