from memory.database import Database
from memory.memory_manager import MemoryManager


def test_mesaj_kaydi(tmp_path):
    db = Database(tmp_path / "t.db")
    db.add_message("user", "merhaba", "greeting")
    rows = db.recent_messages()
    assert len(rows) == 1 and rows[0]["content"] == "merhaba"


def test_ani_kaydet_ve_ara(tmp_path):
    mm = MemoryManager(Database(tmp_path / "t.db"))
    mm.remember("toplantı saat 14:00")
    hits = mm.recall("toplantı")
    assert hits and "toplantı" in hits[0].content


def test_tercih_kaydet(tmp_path):
    mm = MemoryManager(Database(tmp_path / "t.db"))
    mm.set_preference("dil", "tr")
    assert mm.get_preference("dil") == "tr"


def test_forget_all_temizler(tmp_path):
    mm = MemoryManager(Database(tmp_path / "t.db"))
    mm.remember("a")
    mm.remember("b")
    mm.forget_all()
    assert mm.recall("a") == []


def test_arama_mesajlarda_da_bulur(tmp_path):
    mm = MemoryManager(Database(tmp_path / "t.db"))
    mm.log_exchange("ankara nerede", "İç Anadolu'da", "unknown")
    hits = mm.recall("ankara")
    assert any("ankara" in h.content.lower() for h in hits)
