"""LUKA — web araştırması (Faz 5.2).

Bir konuyu birkaç kaynaktan tarar, başlıkları ve özetleri toplar,
tekrarları atar ve kısa bir araştırma özeti üretir.
"""
from __future__ import annotations

from dataclasses import dataclass

from tools import web_search


@dataclass
class Finding:
    title: str
    text: str
    url: str = ""


def research(query: str, limit: int = 5) -> list[Finding]:
    results = web_search.search(query, limit=limit * 2)
    seen: set[str] = set()
    out: list[Finding] = []
    for r in results:
        key = (r.get("title") or "").strip().lower()[:40]
        if not key or key in seen:
            continue
        seen.add(key)
        out.append(Finding(r.get("title", ""), r.get("text", ""), r.get("url", "")))
        if len(out) >= limit:
            break
    return out


def research_text(query: str, limit: int = 3) -> str:
    findings = research(query, limit)
    if not findings:
        return f"'{query}' konusunda kaynak bulamadım efendim."
    lines = []
    for f in findings:
        text = (f.text or "").strip()
        if len(text) > 180:
            text = text[:177] + "..."
        lines.append(f"• {text}")
    return f"'{query}' hakkında bulduklarım:\n" + "\n".join(lines)
