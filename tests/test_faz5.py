"""Faz 5 — güvenlik, dosya, otomasyon, entegrasyon testleri."""
from pathlib import Path

import pytest

from automation.planner import Executor, build_task, is_recurring, split_steps
from automation.task_manager import TaskManager
from security import backup, file_access
from security.audit import AuditLog
from security.auth import ApprovalGate, AuthManager
from security.secret_store import SecretStore
from tools import file_manager, process_manager


# --- güvenlik ---------------------------------------------------------------
def test_audit_kayit_ve_okuma(tmp_path):
    log = AuditLog(tmp_path / "audit.log")
    log.record("command.time", tool="core", target="saat kaç")
    log.record("system_control.shutdown", tool="system_control", decision="deny", ok=False)
    entries = log.tail(10)
    assert len(entries) == 2
    assert entries[0]["action"] == "command.time"
    assert log.denied()[0]["decision"] == "deny"


def test_audit_dosya_yoksa_bellekten(tmp_path):
    log = AuditLog(tmp_path / "yok.log")
    log.record("x")
    (tmp_path / "yok.log").unlink()
    assert log.tail(5)[0]["action"] == "x"


def test_secret_store_sifreler_ve_cozer(tmp_path):
    store = SecretStore(tmp_path / "secrets.dat")
    assert store.set("demo", "sk-test-123456")
    assert store.get("demo") == "sk-test-123456"
    assert "sk-test-123456" not in (tmp_path / "secrets.dat").read_text(encoding="utf-8")
    assert store.masked("demo").startswith("sk-t")
    assert store.delete("demo") is True
    assert store.get("demo") is None


def test_dosya_erisim_siniri():
    assert file_access.is_allowed(Path.home() / "Documents") is True
    assert file_access.is_allowed("C:/Windows/System32") is False
    assert file_access.is_allowed("C:/Program Files/x") is False
    with pytest.raises(file_access.AccessDenied):
        file_access.require("C:/Windows/System32")


def test_yetki_rol_kontrolu():
    auth = AuthManager()
    assert auth.can("application_control", "open") is True
    auth.set_user("guest", "guest")
    assert auth.can("application_control", "open") is False
    assert auth.can("system_control", "info") is True


def test_onay_kapisi():
    gate = ApprovalGate()
    req = gate.request("system_control", "shutdown", "bilgisayar")
    assert "onaylıyor musunuz" in req.message()
    assert gate.approve() is req
    assert gate.pending is None


def test_yedekleme_ve_geri_yukleme(tmp_path):
    src = tmp_path / "luka.db"
    src.write_text("veri", encoding="utf-8")
    info = backup.backup_database(src)
    assert info is not None and info.path.exists()
    assert backup.restore_database(info.path, tmp_path / "geri.db") is True
    assert (tmp_path / "geri.db").read_text(encoding="utf-8") == "veri"


# --- dosya işlemleri --------------------------------------------------------
def test_dosya_yaz_oku_listele(tmp_path, monkeypatch):
    monkeypatch.setenv("LUKA_ALLOWED_ROOTS", str(tmp_path))
    target = tmp_path / "notlar" / "a.txt"
    assert file_manager.write_text(str(target), "merhaba").ok
    read = file_manager.read_text(str(target))
    assert read.ok and read.message == "merhaba"
    listed = file_manager.list_dir(str(tmp_path / "notlar"))
    assert listed.ok and "a.txt" in listed.data
    found = file_manager.search_files(str(tmp_path), "*.txt")
    assert found.ok and found.data


def test_dosya_izinsiz_alan_reddedilir():
    result = file_manager.list_dir("C:/Windows/System32")
    assert result.ok is False and "erişim iznim yok" in result.message.lower()


def test_klasor_ozeti(tmp_path, monkeypatch):
    monkeypatch.setenv("LUKA_ALLOWED_ROOTS", str(tmp_path))
    (tmp_path / "x.md").write_text("# başlık", encoding="utf-8")
    result = file_manager.folder_summary(str(tmp_path))
    assert result.ok and result.data


def test_surec_raporu():
    snap = process_manager.snapshot(top=3)
    assert "CPU" in process_manager.report(snap)
    assert snap.processes >= 0


# --- otomasyon --------------------------------------------------------------
def test_gorev_adimlara_bolunur():
    task = build_task("araştırma dosyamı aç, içindeki notları incele ve bana özetle")
    assert len(task.steps) == 3
    assert [s.action for s in task.steps] == ["open", "read", "summarize"]


def test_oncelik_algilanir():
    assert build_task("acil rapor hazırla").priority == "yüksek"
    assert build_task("müsait olunca notları düzenle").priority == "düşük"


def test_hata_durumunda_guvenli_durma():
    task = build_task("bir şey yap ve sonra başka şey")
    calls = []

    def fail(step):
        calls.append(step.name)
        return False, "olmadı"

    executor = Executor({"open": fail, "read": fail})
    done = executor.run(task)
    assert done.status == "hata"
    assert done.report


def test_tekrarlayan_gorev():
    assert is_recurring("her gün saat 9'da rapor hazırla") is True
    assert is_recurring("bugün rapor hazırla") is False


def test_gorev_yoneticisi(tmp_path):
    tm = TaskManager(tmp_path / "tasks.json")
    item = tm.add("rapor hazırla", "yüksek", "her gün")
    assert item.id == 1
    assert "rapor hazırla" in tm.report()
    assert tm.complete(1) is True
    assert tm.pending() == []
    assert tm.remove(1) is True


# --- entegrasyonlar ---------------------------------------------------------
def test_takvim_etkinlik(tmp_path):
    from integrations.calendar_service import CalendarService

    cal = CalendarService(tmp_path / "cal.json")
    cal.add("Toplantı", "2030-01-01T10:00")
    assert cal.report(3650).find("Toplantı") != -1
    assert cal.status().available is True


def test_eposta_taslagi():
    from integrations.email_service import EmailService

    mail = EmailService()
    draft = mail.draft("a@b.com", "Konu", "Merhaba")
    assert draft.to == "a@b.com"
    assert "a@b.com" in mail.drafts_report()


def test_dosya_servisi_arama():
    from integrations.files_service import FilesService

    fs = FilesService()
    assert fs.test()[0] is True
    assert isinstance(fs.find("*.py", limit=3), list)


# --- bulut depolama ---------------------------------------------------------
def test_bulut_durumu_baglantiyi_gosterir():
    from integrations.cloud_storage import CloudStorage

    cloud = CloudStorage()
    text = cloud.status()
    assert "Google Drive" in text and "Dropbox" in text and "OneDrive" in text


def test_bulut_anahtari_kasaya_yazilir(tmp_path):
    from integrations.cloud_storage import CloudStorage

    cloud = CloudStorage()
    ok, msg = cloud.set_key("dropbox", "tok-123")
    assert ok and "DROPBOX_KEY" in msg
    ok2, msg2 = cloud.set_key("bilinmeyen", "x")
    assert ok2 is False and "dropbox" in msg2.lower()
    from security.secret_store import secrets

    secrets.delete("DROPBOX_KEY")


def test_bulut_baglanmadan_listeleme_mesaj_dondurur():
    from integrations.cloud_storage import CloudStorage

    cloud = CloudStorage()
    result = cloud.listele()
    assert result.ok is False
    assert "bulut servisi yok" in result.message.lower()


# --- belge okuma ------------------------------------------------------------
def test_docx_okunur(tmp_path, monkeypatch):
    monkeypatch.setenv("LUKA_ALLOWED_ROOTS", str(tmp_path))
    import docx  # type: ignore

    doc = docx.Document()
    doc.add_paragraph("Luka raporu")
    target = tmp_path / "rapor.docx"
    doc.save(str(target))
    from tools.document_reader import read_any

    ok, text = read_any(str(target))
    assert ok and "Luka raporu" in text


def test_xlsx_okunur(tmp_path, monkeypatch):
    monkeypatch.setenv("LUKA_ALLOWED_ROOTS", str(tmp_path))
    import openpyxl  # type: ignore

    wb = openpyxl.Workbook()
    ws = wb.active
    ws["A1"] = "Satış"
    ws["B1"] = 100
    target = tmp_path / "tablo.xlsx"
    wb.save(str(target))
    from tools.document_reader import read_any

    ok, text = read_any(str(target))
    assert ok and "Satış" in text and "100" in text


# --- Google entegrasyonu ----------------------------------------------------
def test_google_istemci_dosyasi_taniniyor():
    from integrations import google_auth

    assert google_auth.has_client() is True
    assert len(google_auth.client_info().get("client_id", "")) > 20


def test_google_baglanti_yoksa_anlamli_mesaj():
    from integrations import google_calendar, google_drive, google_gmail

    assert google_drive.list_files(3).ok is False
    assert "bağlı değil" in google_drive.list_files(3).message.lower()
    assert "bağlı değil" in google_calendar.today().message.lower()
    assert "bağlı değil" in google_gmail.summarize(2).message.lower()


def test_google_durum_metni():
    from integrations import google_auth

    text = google_auth.status_text()
    assert "Google" in text


def test_google_token_dosyasi_yoksa_baglanmiyor(monkeypatch, tmp_path):
    from integrations import google_auth

    monkeypatch.setattr(google_auth, "TOKEN_FILE", tmp_path / "token.json")
    monkeypatch.setenv("LUKA_GOOGLE_NO_BROWSER", "1")
    assert google_auth.connected() is False
