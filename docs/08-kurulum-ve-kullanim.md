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

## Faz 3 — Yapay zekâ katmanı

### Dosyalar
| Dosya | Görev |
|---|---|
| `ai/ai_manager.py` | Yapay zekâ yöneticisi: yönlendirici → yerel/bulut → temizleme → geçmiş |
| `ai/local_ai.py` | Ollama bağlantısı (`/api/tags`, `/api/generate`, `/api/chat`) |
| `ai/cloud_ai.py` | OpenAI uyumlu bulut istemcisi (`CLOUD_AI_API_KEY` gerekir) |
| `ai/model_router.py` | Hangi modelin kullanılacağına karar verir |
| `ai/prompts.py` | LUKA'nın sistem talimatı, sesli talimat, hata mesajları |
| `ai/response_handler.py` | Cevap temizleme, sesli okumaya kısaltma |

### Yönlendirme kuralları (`model_router.choose`)
1. Yerel yoksa → bulut (varsa), yoksa `none`
2. `LUKA_AI_PREFER_LOCAL=1` ise → yerel (varsayılan)
3. İnternet yoksa → yerel
4. Gizli içerik (şifre, kart, TC, sağlık…) → buluta gitmez, yerel
5. Karmaşık istek (uzun metin, kod/analiz/çeviri işareti) → bulut
6. Basit istek → yerel

Bulut hata verirse otomatik olarak yerele düşülür (`last_reason = "bulut başarısız → yerel"`).

### Ayarlar (.env)
```
LUKA_AI_ENABLED=1
LUKA_AI_PREFER_LOCAL=1
LUKA_VOICE_ENABLED=1
LUKA_CLOUD_AI_API_KEY=
LUKA_CLOUD_AI_MODEL=
```

### Sesli yanıt
`main.py --voice` veya `LUKA_VOICE_ENABLED=1` → her yanıt PowerShell `System.Speech` ile okunur.


## Faz 3.6-3.7 — Ses sistemi

### Kurulan paketler
`faster-whisper` (yerel STT, çevrimdışı), `SpeechRecognition`, `pyaudio`, `numpy`.

### Sesli oturum
```
.venv\Scripts\python.exe main.py --voice-session
```
* "Luka" deyin → uyanır ("Dinliyorum efendim.")
* Söylediğiniz metne çevrilir (faster-whisper `small`, Türkçe)
* Yanıt hem yazılır hem sesli okunur (PowerShell `System.Speech`)
* "kapat / uyu / oturumu bitir" → oturum kapanır
* Hareketsizlik süresi (`LUKA_IDLE_TIMEOUT`) dolunca bekleme moduna geçer
* Konuşma sırasında `voice.text_to_speech.stop()` sesi keser

### Notlar
* Whisper modeli ilk kullanımda indirilir (~460 MB, `small`); sonraki çağrılar hızlıdır.
* `voice/speech_to_text.py` WAV'ı 16 kHz float32 diziye çevirip modele verir
  (PyAV/ffmpeg sürüm uyumsuzluğundan etkilenmez).
* Mikrofon yoksa `available()` False döner, klavye kullanımı devam eder.

## Faz 4 — Hafıza ve kişisel bilgi sistemi

### Dosyalar
| Dosya | Görev |
|---|---|
| `memory/memory_types.py` | Hafıza kategorileri (kişisel, proje, olay, bilgi, kısa süreli) |
| `memory/database.py` | SQLite şeması + göç (kind, subject, source, confidence, updated_at) |
| `memory/memory_extractor.py` | Konuşmadan hatırlanabilir bilgi çıkarma (kural tabanlı) |
| `memory/memory_validator.py` | Hassas bilgi / boş bilgi denetimi, güven düzeyi |
| `memory/memory_search.py` | Klasik arama + anlamsal arama (TF-IDF kosinüs) |
| `memory/memory_retriever.py` | İlgili bilgileri getirir, AI'ya bağlam üretir |
| `memory/memory_updater.py` | Ekle / güncelle / çelişki bildir |
| `memory/memory_manager.py` | Genel yönetici + onay bekleyen bilgi (`pending`) |

### Kullanım örnekleri
```
Sen: Ayşe'nin doğum günü 3 Haziran
Luka: ... Bu bilgiyi hafızama kaydetmemi ister misiniz efendim?
Sen: evet
Luka: Kaydettim efendim: Ayşe'in doğum günü 3 Haziran

Sen: Ayşe'nin doğum günü ne zamandı
Luka: Ayşe'in doğum günü 3 Haziran efendim.

Sen: hakkımda ne biliyorsun
Sen: Ayşe hakkında kaydettiğin bilgileri göster
Sen: Ayşe'nin doğum günü bilgisini sil
Sen: hafızayı durdur / hafızayı aç
```

### Yanlış yazılan uygulama adı
```
Sen: gople aç
Luka: 'gople' adında bir uygulama bulamadım efendim. 'google chrome' mi demek istediniz?
Sen: evet
Luka: google chrome açılıyor efendim.
```
(`tools/fuzzy.py` — `difflib` benzerliği, eşik 0.6)

### Notlar
* Şifre, kart numarası, TC, API anahtarı gibi hassas bilgiler otomatik kaydedilmez.
* Anlamsal arama yerel çalışır (ek model indirmez) — internet gerekmez.
* Hafıza, yapay zekâ cevabından önce bağlam olarak verilir (`memory_retriever.context_text`).

## Tam deneme turu (QA) — bulunan ve düzeltilenler

| Sorun | Düzeltme |
|---|---|
| `hatırlıyor musun süt` → konuşma kayıtları da listeleniyordu | Arama sonucu yalnız hafıza kayıtları; mesajlar yalnız hiç sonuç yoksa |
| Hafıza listesinde aynı bilgi iki kez | Listede tekrarlar ayıklanır |
| `google'da ara: hava durumu` → sorgu `": hava durumu"` | Sorgu temizlenir; sonda/başta "ara" atılır |
| `ara: python nedir` → "Sonuç bulamadım" | DuckDuckGo boş dönünce Bing + Google HTML yedeği, ilgililik sıralaması |
| Sonuç yoksa çıkmaz sokak | "Aramayı tarayıcıda açmamı ister misiniz?" onayı → tarayıcıda açar |
| `hesap makinesini kapat` → kapatamıyordu | Mağaza uygulamaları için süreç adı eşlemesi (CalculatorApp.exe vb.) |
| `bilgisayarı kilitle` → AI'ya gidiyordu, uydurma cevap | `lock`/`sleep`/`shutdown`/`volume` niyetleri eklendi, CONFIRM onayı |
| `ses seviyesini 50 yap` → çalışmıyordu | PowerShell ses tuşu simülasyonu ile çalışır hâle geldi |
| `şu bilgiyi düzelt` → sadece soru soruyordu | Bekleyen düzeltme: sonraki cümle doğru bilgi olarak güncellenir |
| `Ayşe'nin doğum günü` → "Ayşe'in" | Türkçe ünlü uyumuna göre iyelik eki |
| `Ayşe doğum günü ne zaman` → "Mehmet'in…" cevabı | Doğrudan cevapta isim eşleşmesi şartı |
| `Türkiye'nin başkenti neresi?` → hafıza cevabı | Doğrudan cevap için kelime örtüşmesi ≥ 0.5 |
| `luka saat kac` → tanınmıyordu | Normalleştirici `kac → kaç` |
| `bu açıklamayı beğendim` → komut sayılıyordu | `is_command_like` kelime sınırına bakar |
| `yardım` eski özellikleri sayıyordu | Yardım metni güncellendi (ses, sistem eylemleri, hafıza) |
