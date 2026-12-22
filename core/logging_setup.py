"""LUKA — günlük (log) kurulumu.

Biçim: zaman | seviye | modül | mesaj
Dosya: logs/luka-YYYY-MM-DD.log  (loguru varsa günlük döner, yoksa stdlib)
Sırlar (API anahtarı, şifre, ham ses kaydı) log'a yazılmaz.
"""
from __future__ import annotations

import logging
from pathlib import Path


def setup_logging(logs_dir: Path, level: str = "INFO") -> logging.Logger:
    logs_dir.mkdir(parents=True, exist_ok=True)
    log_file = logs_dir / "luka.log"

    try:
        from loguru import logger as loguru_logger

        loguru_logger.remove()
        loguru_logger.add(
            log_file,
            level=level,
            format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {name} | {message}",
            encoding="utf-8",
            rotation="1 day",
            retention="14 days",
        )
        loguru_logger.add(
            lambda msg: print(msg, end=""),
            level="WARNING",
            format="{time:HH:mm:ss} | {level} | {message}\n",
        )
        return loguru_logger  # type: ignore[return-value]
    except Exception:
        pass

    logging.basicConfig(
        filename=log_file,
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        encoding="utf-8",
    )
    return logging.getLogger("luka")
