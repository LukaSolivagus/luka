"""LUKA — yapılandırma ayarları.

Yollar, model adları, dil ve ses tercihleri burada toplanır.
Sırlar (API anahtarı vb.) asla bu dosyaya yazılmaz; `.env` dosyasından okunur.
"""
from __future__ import annotations

import os
from pathlib import Path

# --- Yollar -----------------------------------------------------------------
ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
LOGS_DIR = ROOT_DIR / "logs"
ENV_FILE = ROOT_DIR / ".env"

DATA_DIR.mkdir(parents=True, exist_ok=True)
LOGS_DIR.mkdir(parents=True, exist_ok=True)


def _load_env() -> None:
    """`.env` varsa oku. python-dotenv yoksa sessizce geç."""
    if not ENV_FILE.exists():
        return
    try:
        from dotenv import load_dotenv

        load_dotenv(ENV_FILE)
    except Exception:
        pass


_load_env()

# --- Kimlik -----------------------------------------------------------------
ASSISTANT_NAME = os.getenv("LUKA_NAME", "Luka")
WAKE_WORD = os.getenv("LUKA_WAKE_WORD", "luka")
LANGUAGE = os.getenv("LUKA_LANGUAGE", "tr")

# --- Yapay zekâ -------------------------------------------------------------
AI_ENABLED = os.getenv("LUKA_AI_ENABLED", "0") == "1"
LOCAL_AI_URL = os.getenv("LUKA_LOCAL_AI_URL", "http://localhost:11434")
LOCAL_AI_MODEL = os.getenv("LUKA_LOCAL_AI_MODEL", "llama3.2")
CLOUD_AI_API_KEY = os.getenv("LUKA_CLOUD_AI_API_KEY", "")
CLOUD_AI_MODEL = os.getenv("LUKA_CLOUD_AI_MODEL", "")
CLOUD_AI_BASE_URL = os.getenv("LUKA_CLOUD_AI_BASE_URL", "https://api.openai.com/v1")
# Yerel modeli bulut yerine tercih et (gizlilik / hız)
AI_PREFER_LOCAL = os.getenv("LUKA_AI_PREFER_LOCAL", "1") == "1"
# Sesli yanıt (TTS) aç/kapat
VOICE_ENABLED = os.getenv("LUKA_VOICE_ENABLED", "1") == "1"

# --- Hafıza -----------------------------------------------------------------
DATABASE_PATH = DATA_DIR / "luka.db"

# --- Ses --------------------------------------------------------------------
TTS_VOICE = os.getenv("LUKA_TTS_VOICE", "")
TTS_RATE = int(os.getenv("LUKA_TTS_RATE", "180"))

# --- Oturum -----------------------------------------------------------------
IDLE_TIMEOUT_SECONDS = int(os.getenv("LUKA_IDLE_TIMEOUT", "900"))  # 15 dk

# --- Günlük -----------------------------------------------------------------
LOG_LEVEL = os.getenv("LUKA_LOG_LEVEL", "INFO")
LOG_FILE = LOGS_DIR / "luka.log"
