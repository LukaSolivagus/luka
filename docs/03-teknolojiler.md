# 03 — Kullanılacak Teknolojiler Listesi

Her araç, ihtiyaç duyulduğu fazda kurulur.

## 1. Zorunlu temel araçlar

| Araç | Görev | Kurulum fazı | Durum (bu makine) |
|---|---|---|---|
| Visual Studio Code | Ana kod editörü | 1 | Kullanıcıda kurulu (varsayım) |
| Python | Ana programlama dili | 1 | ✅ 3.13.14 (`.venv`) |
| Git | Sürüm kontrolü | 1 | ✅ 2.56.0 kurulu |
| GitHub | Uzak depo / yedek | 1 (depo oluşturma) | Hesap bağlanınca |
| SQLite | Yerel hafıza veritabanı | 3 | Python ile birlikte gelir (`sqlite3`) |
| Ollama | Yerel yapay zekâ altyapısı | 3 | Faz 3'te kurulacak |

## 2. Python paketleri

**Kurulu (Faz 2):**

| Paket | Sürüm | Amaç |
|---|---|---|
| `python-dotenv` | 1.2.4 | API anahtarlarını `.env`'den okuma |
| `loguru` | 0.8.0 | Yapılandırılmış günlük |
| `pytest` | 9.2.0 | Otomatik testler |

**Planlanan:**

| Paket | Amaç | Faz |
|---|---|---|
| `httpx` (veya `requests`) | Ollama / bulut AI HTTP çağrıları | 3 |
| `pydantic` | Ayar ve veri doğrulama | 3 |
| `psutil` | Sistem bilgisi (CPU, RAM, disk, pil) | 4 |
| `duckduckgo-search` | Web arama | 4 |
| `pyautogui` / `keyboard` | Klavye kısayolu | 2 / 5 |
| `pyttsx3` | Sesli yanıt (TTS, çevrimdışı) | 5 |
| `SpeechRecognition` + `faster-whisper` | Konuşma → metin (STT) | 5 |
| `openwakeword` (veya `pvporcupine`) | Uyandırma kelimesi | 5 |
| `customtkinter` (veya `PySide6`) | Masaüstü arayüzü | 5 |

## 3. Dış servisler

| Servis | Amaç | Faz | Not |
|---|---|---|---|
| Ollama (yerel model) | İnternetsiz yanıt üretimi | 3 | Örn. llama3 / qwen2.5 — model seçimi Faz 3'te |
| Bulut AI sağlayıcısı | Daha güçlü yanıtlar | 3 | Sağlayıcı kararı Faz 3'te; anahtar `.env`'de tutulur |

## 4. Geliştirme kuralları

- Kod PEP 8'e uygun, modüller tip ipuçlu.
- Sırlar (API anahtarı vb.) asla koda yazılmaz → `.env` + `.gitignore`.
- Her faz sonunda `git tag faz-N` ile sürüm etiketi atılır.
