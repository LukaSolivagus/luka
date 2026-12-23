"""LUKA — dış servis entegrasyonları (Faz 5.2).

Her servis bir `Service` alt sınıfıdır: `available()` bağlantı var mı,
`describe()` ne yapar, `test()` bağlantıyı dener. Anahtarlar
`security.secret_store` üzerinden okunur (şifreli kasa).
"""
from __future__ import annotations

from dataclasses import dataclass

from security.secret_store import secrets


@dataclass
class ServiceStatus:
    name: str
    available: bool
    configured: bool
    detail: str = ""


class Service:
    """Dış servis tabanı."""

    name: str = "service"
    secret_name: str = ""          # kasadaki anahtar adı
    env_name: str = ""             # .env'deki değişken adı

    def key(self) -> str | None:
        if self.secret_name:
            value = secrets.get(self.secret_name)
            if value:
                return value
        if self.env_name:
            from os import getenv

            return getenv(self.env_name)
        return None

    def configured(self) -> bool:
        return bool(self.key())

    def available(self) -> bool:
        return self.configured()

    def describe(self) -> str:
        return f"{self.name}"

    def test(self) -> tuple[bool, str]:
        if not self.configured():
            return False, f"{self.name} bağlı değil efendim. Anahtar tanımlı değil."
        return True, f"{self.name} yapılandırılmış."

    def status(self) -> ServiceStatus:
        ok, detail = self.test()
        return ServiceStatus(self.name, ok, self.configured(), detail)
