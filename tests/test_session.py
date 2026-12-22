import time

from core.session_manager import SessionManager


def test_oturum_baslar_ve_kapanir():
    sm = SessionManager(idle_timeout=0)
    session = sm.start()
    assert sm.is_active and session.active
    sm.close()
    assert not sm.is_active


def test_hareketsizlik_sifiri_kapali():
    sm = SessionManager(idle_timeout=0)
    sm.start()
    assert sm.check_idle() is False


def test_hareketsizlik_suresi_asilinca_kapanir():
    sm = SessionManager(idle_timeout=1)
    session = sm.start()
    time.sleep(1.05)
    assert sm.check_idle() is True
    assert session.active is False


def test_komut_hareketsizligi_sifirlar():
    sm = SessionManager(idle_timeout=1)
    session = sm.start()
    time.sleep(0.6)
    session.touch()
    time.sleep(0.6)
    assert sm.check_idle() is False


def test_baglam_tutulur():
    sm = SessionManager(idle_timeout=0)
    sm.start()
    sm.set_context("son_komut", "chrome")
    assert sm.get_context("son_komut") == "chrome"
