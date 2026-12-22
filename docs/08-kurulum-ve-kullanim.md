# 08 — Kurulum ve Kullanım Kılavuzu

## Kurulum

```powershell
cd "C:\Users\ENSAR BEKÇİ\Desktop\Luka"
.venv\Scripts\activate
pip install -r requirements.txt
```

`.venv` Python **3.13.14** ile kuruldu. Paketler: python-dotenv, loguru, pytest, httpx, psutil.

## Çalıştırma

| Komut | Ne yapar |
|---|---|
| `python main.py` | Etkileşimli metin modu (Sen: … / Luka: …) |
| `python main.py "saat kaç"` | Tek komut çalıştırır |
| `python main.py --ai "..."` | Yapay zekâ açık (Ollama yerel model) |
| `python main.py --voice` | Yanıtları sesli okur |
| `python main.py --gui` | Masaüstü penceresi (tkinter) |
| `python -m pytest` | Testler (35 test) |

## Komutlar

| Ne yazarsın | Niyet | Ne olur |
|---|---|---|
| `merhaba` | greeting | Selamlama |
| `saat kaç` | time | Saati söyler |
| `sistem durumu` / `ram` | system_info | CPU, RAM, disk, pil |
| `not defteri aç` / `Chrome'u aç` | open_app | Uygulamayı açar (izin: ALLOW) |
| `not defteri kapat` | close_app | Uygulamayı kapatır (izin: CONFIRM) |
| `çalışan uygulamalar` | list_apps | Çalışan süreç listesi |
| `ara: hava durumu` | web_search | DuckDuckGo özeti |
| `hatırla toplantı 14:00` | remember | Hafızaya kaydeder |
| `hatırlıyor musun toplantı` | memory_search | Hafızada arar |
| `yardım` | help | Komut listesi |
| `çık` | exit | Oturumu kapatır |
| diğer her şey | unknown | Yapay zekâ (açıksa) |

`Luka, saat kaç` gibi baştaki uyandırma kelimesi otomatik atılır.

## Yapay zekâ (Faz 3)

- **Yerel:** Ollama (`http://localhost:11434`). Bu makinede kurulu modeller: `llama3.2:latest`, `llama3:latest`, `qwen3.5:4b`.
  Luka sırayla dener; `llama3.2` ~1.5 sn'de yanıt verirken `qwen3.5:4b` bu makinede 30+ sn'de boş dönüyor.
- **Bulut:** OpenAI uyumlu API. `.env` içine `LUKA_CLOUD_AI_API_KEY` ve `LUKA_CLOUD_AI_MODEL` yazılır; izin seviyesi CONFIRM.
- Hiçbiri yoksa: "Yapay zekâ şu anda kullanılamıyor…" — Core çalışmaya devam eder.

## Ses (Faz 5)

- **TTS:** Windows `System.Speech` (PowerShell) ile çalışır — ek paket gerekmez. `--voice` ile açılır.
- **STT / uyandırma:** `SpeechRecognition` + `faster-whisper` / `openwakeword` kurulu değilse `available()` False döner, hata vermez.

## Gizlilik ve izin

Bkz. `docs/05-guvenlik-ve-izinler.md`. Varsayılan ret; CONFIRM işlemleri onay ister.

## Sistem taraması (ilk kurulum)

LUKA ilk açılışta bilgisayardaki uygulamaları tarar ve `data/apps.json` dosyasına yazar
(`tools/app_scanner.py`). Taranan kaynaklar:

1. Başlat Menüsü kısayolları (kullanıcı + tüm kullanıcılar)
2. Kayıt defteri "Programlar ve Özellikler" anahtarları
3. `Program Files`, `Program Files (x86)`, `%LOCALAPPDATA%\Programs` altındaki `.exe` dosyaları
4. `PATH` üzerindeki `.exe/.cmd/.bat` dosyaları

Bu sayede `steam aç`, `whatsapp i aç`, `visual studio code aç` gibi komutlar çalışır.
Mağaza (UWP) uygulamaları `shell:AppsFolder` üzerinden açılır.

Elle yeniden tarama:

```powershell
.venv\Scripts\python.exe -c "from tools.app_scanner import scan; print(len(scan()))"
```
