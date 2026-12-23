"""LUKA — belge okuma (Faz 5.1).

Word (.docx), Excel (.xlsx) ve PDF dosyalarından metin çıkarır.
Belge okuma yalnız okuma amaçlıdır; dosya erişim sınırından geçer.
"""
from __future__ import annotations

from pathlib import Path

from security import file_access


def _check(path: str) -> Path:
    file_access.require(path)
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Dosya bulunamadı: {p}")
    return p


def read_docx(path: str, max_chars: int = 4000) -> str:
    p = _check(path)
    import docx  # type: ignore

    doc = docx.Document(str(p))
    parts = [para.text.strip() for para in doc.paragraphs if para.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    return "\n".join(parts)[:max_chars]


def read_xlsx(path: str, max_chars: int = 4000) -> str:
    p = _check(path)
    import openpyxl  # type: ignore

    wb = openpyxl.load_workbook(str(p), read_only=True, data_only=True)
    lines: list[str] = []
    for ws in wb.worksheets:
        lines.append(f"[{ws.title}]")
        for i, row in enumerate(ws.iter_rows(values_only=True)):
            if i > 40:
                lines.append("...")
                break
            cells = [str(c) for c in row if c is not None]
            if cells:
                lines.append(" | ".join(cells))
    wb.close()
    return "\n".join(lines)[:max_chars]


def read_pdf(path: str, max_chars: int = 4000) -> str:
    """PDF metni — pypdf kuruluysa ondan, değilse pdf aracı kullanılamaz."""
    p = _check(path)
    try:
        import pypdf  # type: ignore
    except Exception:
        return "PDF okumak için pypdf kurulu değil efendim (pip install pypdf)."
    reader = pypdf.PdfReader(str(p))
    out = []
    for page in reader.pages[:10]:
        out.append(page.extract_text() or "")
    return "\n".join(out)[:max_chars]


def read_any(path: str, max_chars: int = 4000) -> tuple[bool, str]:
    """Uzantıya göre uygun okuyucuyu seçer."""
    suffix = Path(path).suffix.lower()
    try:
        if suffix == ".docx":
            return True, read_docx(path, max_chars)
        if suffix in (".xlsx", ".xlsm"):
            return True, read_xlsx(path, max_chars)
        if suffix == ".pdf":
            return True, read_pdf(path, max_chars)
        return True, Path(path).read_text(encoding="utf-8", errors="replace")[:max_chars]
    except Exception as exc:
        return False, f"Dosya okunamadı efendim: {exc}"
