"""LUKA — Gmail (Faz 5.2).

E-posta okuma (son mesajlar, özet) ve kullanıcı onayıyla gönderme.
Gönderme `config.permissions` içinde CONFIRM seviyesindedir.
"""
from __future__ import annotations

import base64
from dataclasses import dataclass
from email.mime.text import MIMEText


@dataclass
class MailResult:
    ok: bool
    message: str
    data: object | None = None


def _service():
    from integrations import google_auth

    return google_auth.service("gmail", "v1")


def _headers(msg: dict) -> dict:
    return {h["name"].lower(): h["value"] for h in msg.get("payload", {}).get("headers", [])}


def _body_text(msg: dict, max_chars: int = 300) -> str:
    """Mesaj gövdesini düz metin olarak çıkar."""
    payload = msg.get("payload", {})
    data = payload.get("body", {}).get("data")
    if data:
        try:
            text = base64.urlsafe_b64decode(data + "==").decode("utf-8", "replace")
            return text[:max_chars]
        except Exception:
            return ""
    for part in payload.get("parts", []):
        if part.get("mimeType") == "text/plain" and part.get("body", {}).get("data"):
            try:
                text = base64.urlsafe_b64decode(part["body"]["data"] + "==").decode("utf-8", "replace")
                return text[:max_chars]
            except Exception:
                continue
    return ""


def list_messages(limit: int = 5, query: str = "is:unread") -> MailResult:
    """Son mesajları getir (varsayılan: okunmamış)."""
    try:
        svc = _service()
        resp = svc.users().messages().list(userId="me", q=query, maxResults=limit).execute()
        ids = [m["id"] for m in resp.get("messages", [])]
        if not ids:
            return MailResult(True, "Bu aramaya uyan e-posta yok efendim.", [])
        mails = []
        for mid in ids:
            msg = svc.users().messages().get(userId="me", id=mid, format="full").execute()
            h = _headers(msg)
            mails.append({
                "id": mid,
                "from": h.get("from", ""),
                "subject": h.get("subject", ""),
                "date": h.get("date", ""),
                "snippet": (msg.get("snippet") or "")[:200],
            })
        lines = [f"• {m['from']} — {m['subject']}" for m in mails]
        return MailResult(True, f"{len(mails)} e-posta buldum efendim:\n" + "\n".join(lines), mails)
    except Exception as exc:
        return MailResult(False, f"Gmail'e ulaşamadım efendim: {exc}")


def summarize(limit: int = 5) -> MailResult:
    """Okunmamış e-postaları kısa özetle."""
    result = list_messages(limit=limit)
    if not result.ok or not result.data:
        return result
    lines = []
    for m in result.data:
        lines.append(f"• {m['from'].split('<')[0].strip()} — {m['subject']}: {m['snippet'][:100]}")
    return MailResult(True, "Gelen e-postaların özeti:\n" + "\n".join(lines), result.data)


def send(to: str, subject: str, body: str) -> MailResult:
    """E-posta gönder (çağıran taraf onay almış olmalı)."""
    try:
        svc = _service()
        message = MIMEText(body, "plain", "utf-8")
        message["to"] = to
        message["subject"] = subject
        raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
        sent = svc.users().messages().send(userId="me", body={"raw": raw}).execute()
        return MailResult(True, f"E-posta gönderildi efendim: {to}", sent)
    except Exception as exc:
        return MailResult(False, f"E-posta gönderilemedi efendim: {exc}")
