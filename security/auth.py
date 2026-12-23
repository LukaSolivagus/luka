"""LUKA — kullanıcı yetkilendirmesi ve onay kapısı (Faz 5.3).

Tek kullanıcılı bir masaüstü asistanı olsa da LUKA hangi işlemi kimin
adına yaptığını bilir: `owner` (sahip) tüm izinlere sahiptir, `guest`
yalnızca okuma yapabilir. Onay gerektiren işlemler `ApprovalGate`
üzerinden kullanıcıya sorulur ve karar `audit` kaydına yazılır.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from config import permissions
from security.audit import audit


@dataclass
class User:
    name: str = "owner"
    role: str = "owner"          # owner | guest
    authenticated: bool = True
    since: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))

    @property
    def is_owner(self) -> bool:
        return self.role == "owner"


class AuthManager:
    """Oturumdaki kullanıcı ve yetki kararları."""

    def __init__(self) -> None:
        self.current = User()

    def set_user(self, name: str, role: str = "owner") -> User:
        self.current = User(name=name, role=role, authenticated=True)
        audit.record("auth.set_user", target=f"{name}:{role}", detail="kullanıcı değişti")
        return self.current

    def logout(self) -> None:
        self.current = User(name="guest", role="guest", authenticated=False)
        audit.record("auth.logout", target="guest", detail="oturum kapandı")

    def can(self, tool: str, action: str) -> bool:
        """Kullanıcının bu işlem için izni var mı? (izin tablosu + rol)"""
        level = permissions.check(tool, action)
        if level is permissions.Level.DENY:
            return False
        if not self.current.authenticated:
            return False
        if self.current.is_owner:
            return True
        # misafir: yalnızca okuma işlemleri
        return action in ("info", "read", "search", "list")

    def check(self, tool: str, action: str) -> permissions.Level:
        """İzin seviyesini döndür; rol yetersizse DENY'ye düşür."""
        level = permissions.check(tool, action)
        if level is permissions.Level.DENY:
            audit.record(f"{tool}.{action}", tool=tool, target=action,
                         decision="deny", ok=False, detail="izin tablosu")
            return level
        if not self.can(tool, action):
            audit.record(f"{tool}.{action}", tool=tool, target=action,
                         decision="deny", ok=False, detail="kullanıcı yetkisi yok")
            return permissions.Level.DENY
        return level


@dataclass
class ApprovalRequest:
    tool: str
    action: str
    target: str = ""
    detail: str = ""

    def message(self) -> str:
        return (f"{self.target or self.action} işlemini onaylıyor musunuz efendim? "
                f"({self.tool}.{self.action})")


class ApprovalGate:
    """Onay bekleyen işlemleri tutar; 'evet/hayır' ile çözülür."""

    def __init__(self) -> None:
        self.pending: ApprovalRequest | None = None

    def request(self, tool: str, action: str, target: str = "", detail: str = "") -> ApprovalRequest:
        self.pending = ApprovalRequest(tool, action, target, detail)
        audit.record(f"{tool}.{action}", tool=tool, target=target or action,
                     decision="confirm", ok=True, detail="onay istendi")
        return self.pending

    def approve(self) -> ApprovalRequest | None:
        req = self.pending
        self.pending = None
        if req:
            audit.record(f"{req.tool}.{req.action}", tool=req.tool,
                         target=req.target or req.action, decision="allow", ok=True,
                         detail="kullanıcı onayladı")
        return req

    def reject(self) -> ApprovalRequest | None:
        req = self.pending
        self.pending = None
        if req:
            audit.record(f"{req.tool}.{req.action}", tool=req.tool,
                         target=req.target or req.action, decision="deny", ok=False,
                         detail="kullanıcı reddetti")
        return req

    def clear(self) -> None:
        self.pending = None


auth = AuthManager()
approvals = ApprovalGate()
