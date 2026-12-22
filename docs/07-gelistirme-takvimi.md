# 07 — Beş Fazlık Geliştirme Takvimi

Süreler öneridir; her fazın sonunda "çıktı" maddeleri tamamlanmadan sonraki faza geçilmez.

## Genel bakış

| Faz | Ad | Amaç | Öneri süre | Çıktı (bitmiş sayılma ölçütü) |
|---|---|---|---|---|
| **1** | Temel altyapı ve tasarım | Klasör düzeni, ortam, mimari, belgeler | 1 hafta | Klasör yapısı, 7 belge, Git deposu, `README.md` |
| **2** | Core (AI'sız çekirdek) | Komut işleme, oturum, olay, temel komutlar | 2 hafta | `main.py`, `core/*`, `config/*`, `.venv`, log sistemi, `pytest` iskeleti; AI olmadan "merhaba", "saat kaç", "sistem durumu" çalışıyor |
| **3** | Yapay zekâ ve hafıza | Ollama + bulut AI, SQLite hafıza ve arama | 2–3 hafta | `ai/*`, `memory/*`; yerel/bulut yedekleme, konuşma kaydı, hafızada arama |
| **4** | Araçlar | Uygulama ve sistem kontrolü, web arama | 2 hafta | `tools/*` + izin kapısı; "Chrome'u aç", "RAM durumu", "ara: …" |
| **5** | Ses ve arayüz | Uyandırma kelimesi, STT, TTS, masaüstü arayüzü | 2–3 hafta | `voice/*`, `interface/desktop.py`; sesle konuşan, ekranda yanıtlayan Luka |
| 6 (ileride) | Donanım ve cilalama | Fiziksel buton, kararlılık, paketleme | — | Ayrı plan |

**Toplam tahmin (Faz 1–5): yaklaşık 9–11 hafta**, haftada düzenli çalışma ile.

## Faz 1 — Temel altyapı ve tasarım ✅

- [x] Proje klasör yapısı (`core/`, `ai/`, `memory/`, `voice/`, `tools/`, `interface/`, `data/`, `logs/`, `tests/`, `docs/`)
- [x] `README.md`
- [x] 7 tasarım belgesi (`docs/01`–`07`)
- [x] Sanal ortam (`.venv`, Python 3.13.14)
- [x] `requirements.txt`
- [ ] Git deposu + ilk commit (onaydan sonra)

## Faz 2 — Core (AI'sız çekirdek) 🔄

- [x] `config/settings.py`, `config/permissions.py`
- [x] `core/event_manager.py` → `session_manager.py` → `command_handler.py` → `assistant.py`
- [x] `main.py` giriş noktası, `core/logging_setup.py`, `pytest` iskeleti
- [x] Terminal ile metin komutu; AI kapalıyken temel komutlar
- [x] Git etiketi: `faz-2`
- [x] `ai/*`, `memory/*`, `tools/*`, `voice/*`, `interface/desktop.py`

## Faz 3 — Yapay zekâ ve hafıza

- Ollama kurulumu, `local_ai.py`; `cloud_ai.py` ve `.env`; `ai_manager.py` yedekleme
- SQLite şeması, `database.py`, `memory_manager.py`, `memory_search.py`
- AI kapalıyken Core'un çalıştığı testler

## Faz 4 — Araçlar

- `application_control.py`, `system_control.py`, `web_search.py`
- İzin kapısının her araçla entegrasyonu ve onay akışı
- Manuel test kontrol listesi

## Faz 5 — Ses ve arayüz

- `wake_word.py`, `speech_to_text.py`, `text_to_speech.py`
- `interface/desktop.py`, klavye kısayolu
- Uçtan uca: "Luka, Chrome'u aç" → ekranda + sesli yanıt
