"""LUKA — Google OAuth 2.0 bağlantı ve güvenlik katmanı (Faz 5.2).

Akış:
    1. `data/google_oauth.json` (Google Cloud'dan indirilen istemci dosyası) okunur.
    2. Tarayıcı açılır, kullanıcı Google hesabına giriş yapar ve izin verir.
    3. Dönen token `data/google_token.json` içine yazılır (izin 600).
    4. Sonraki çağrılarda token sessizce yenilenir; giriş gerekmez.

İzinler (scope) yalnız gerekeni ister:
    drive.file      → LUKA'nın oluşturduğu/erişim verdiği dosyalar
    calendar        → takvim etkinlikleri
    gmail.readonly  → e-posta okuma
    gmail.send      → e-posta gönderme (kullanıcı onayıyla)
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

from config import settings

OAUTH_FILE = settings.DATA_DIR / "google_oauth.json"
TOKEN_FILE = settings.DATA_DIR / "google_token.json"

SCOPES = [
    "https://www.googleapis.com/auth/drive.file",
    "https://www.googleapis.com/auth/calendar",
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send",
]


@dataclass
class AuthResult:
    ok: bool
    message: str
    scopes: list[str] | None = None


def client_file() -> Path:
    """İstemci dosyasının yolu (ortam değişkeniyle değiştirilebilir)."""
    env = os.getenv("LUKA_GOOGLE_OAUTH_FILE")
    return Path(env) if env else OAUTH_FILE


def has_client() -> bool:
    path = client_file()
    if not path.exists():
        return False
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return False
    return bool(data.get("installed") or data.get("web"))


def client_info() -> dict:
    path = client_file()
    data = json.loads(path.read_text(encoding="utf-8"))
    return data.get("installed") or data.get("web") or {}


def _save_token(creds) -> None:
    TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
    TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")
    try:
        os.chmod(TOKEN_FILE, 0o600)
    except Exception:
        pass


def load_credentials(interactive: bool = False):
    """Kayıtlı token'ı yükle; yoksa (ve interactive ise) tarayıcıdan izin al."""
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
    except Exception as exc:  # kütüphane yok
        raise RuntimeError(
            "Google kütüphaneleri kurulu değil efendim: "
            "pip install google-auth google-auth-oauthlib google-api-python-client"
        ) from exc

    creds = None
    if TOKEN_FILE.exists():
        try:
            creds = Credentials.from_authorized_user_info(
                json.loads(TOKEN_FILE.read_text(encoding="utf-8")), SCOPES
            )
        except Exception:
            creds = None

    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            _save_token(creds)
        except Exception:
            creds = None

    if creds and creds.valid:
        return creds

    if not interactive:
        return None

    # Sessiz mod: tarayıcı açmadan hızlı geri dön (UI/komut döngüsünü bloke etmesin)
    if os.getenv("LUKA_GOOGLE_NO_BROWSER") == "1":
        return None

    if not has_client():
        raise FileNotFoundError(
            f"Google istemci dosyası bulunamadı: {client_file()}"
        )

    flow = InstalledAppFlow.from_client_secrets_file(str(client_file()), SCOPES)
    # Masaüstü uygulaması: sabit port olmadan yerel geri dönüş
    creds = flow.run_local_server(port=0, prompt="consent",
                                  access_type="offline", open_browser=True)
    _save_token(creds)
    return creds


def connect(interactive: bool = True) -> AuthResult:
    """Google hesabına bağlan (gerekirse tarayıcıyı açar)."""
    try:
        creds = load_credentials(interactive=interactive)
    except FileNotFoundError as exc:
        return AuthResult(False, str(exc))
    except RuntimeError as exc:
        return AuthResult(False, str(exc))
    except Exception as exc:
        return AuthResult(False, f"Google bağlantısı kurulamadı efendim: {exc}")

    if not creds:
        return AuthResult(False, "Google hesabı bağlı değil efendim. "
                                 "'google bağlan' komutunu kullanın.")
    scopes = list(getattr(creds, "scopes", SCOPES) or SCOPES)
    return AuthResult(True, "Google hesabı bağlandı efendim.", scopes)


def connected() -> bool:
    try:
        return load_credentials(interactive=False) is not None
    except Exception:
        return False


def status_text() -> str:
    if not has_client():
        return ("Google bağlı değil efendim: istemci dosyası yok "
                f"({client_file()}).")
    if connected():
        return "Google hesabı bağlı efendim (Drive, Calendar, Gmail hazır)."
    return "Google istemci dosyası hazır ama hesap bağlı değil: 'google bağlan' deyin."


def disconnect() -> str:
    """Kayıtlı token'ı sil (hesabı bağlantıdan çıkar)."""
    if TOKEN_FILE.exists():
        TOKEN_FILE.unlink()
        return "Google bağlantısı kaldırıldı efendim."
    return "Google hesabı zaten bağlı değil efendim."


def service(name: str, version: str):
    """Google API servisi döndür (drive/calendar/gmail)."""
    from googleapiclient.discovery import build

    creds = load_credentials(interactive=False)
    if not creds:
        raise RuntimeError("Google hesabı bağlı değil efendim. 'google bağlan' deyin.")
    return build(name, version, credentials=creds, cache_discovery=False)
