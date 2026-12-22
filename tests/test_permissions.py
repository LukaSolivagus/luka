import pytest

from config import permissions
from config.permissions import Level


def test_bilinmeyen_islem_reddedilir():
    assert permissions.check("bilinmeyen_arac", "bilinmeyen") is Level.DENY


def test_yasak_eylem_her_aracta_reddedilir():
    assert permissions.check("system_control", "format") is Level.DENY


def test_izinli_islem_serbest():
    assert permissions.is_allowed("application_control", "open") is True
    assert permissions.is_allowed("system_control", "info") is True


def test_onay_gerektiren_islem():
    assert permissions.needs_confirmation("application_control", "close") is True
    assert permissions.is_allowed("application_control", "close") is False


def test_require_reddedince_hata_firlatir():
    with pytest.raises(permissions.PermissionDenied):
        permissions.require("system_control", "format")


def test_require_izinliyse_seviye_doner():
    assert permissions.require("system_control", "info") is Level.ALLOW
