# 06 — Test ve Hata Yönetimi Planı

## 1. Test stratejisi

| Katman | Ne test edilir | Araç | Faz |
|---|---|---|---|
| Birim testi | Her modülün tek işlevi (niyet tespiti, izin kontrolü, DB kaydı) | `pytest` | 2'den itibaren her modülle |
| Entegrasyon | Komut → handler → araç → çıktı akışı | `pytest` + sahte (mock) araçlar | 3+ |
| AI testleri | AI modülleri kapalıyken Core'un çalışması | `pytest` (sahte AI) | 3 |
| Manuel test | Sesli komut, arayüz, gerçek uygulama açma | Kontrol listesi | 4–5 |

## 2. Test kuralları

- Her yeni modül için en az bir test dosyası: `tests/test_<modül>.py`.
- Dış servisler (Ollama, bulut AI, internet, mikrofon) testte **taklit edilir**; test internetsiz de geçmeli.
- Tehlikeli işlemler (kapatma, silme) testte asla gerçekten çalıştırılmaz; izin katmanı ve komut üretimi test edilir.
- Her faz sonunda tüm testler yeşil olmalı; kırmızı testle faz kapanmaz.
- Test komutu: `.venv\Scripts\python.exe -m pytest`

## 3. Mevcut testler (Faz 2)

| Dosya | Kapsam | Test sayısı |
|---|---|---|
| `tests/test_permissions.py` | İzin seviyeleri, yasak eylem, `require` hatası | 6 |
| `tests/test_command_handler.py` | Niyet tespiti, hedef/parametre çıkarma | 7 |
| `tests/test_assistant.py` | Yanıtlar, AI kapalıyken çalışma, oturum kapatma, olay yayını | 6 |

Son çalıştırma: **19 test geçti.**

## 4. Hata yönetimi

| Hata türü | Örnek | Davranış |
|---|---|---|
| Kullanıcı hatası | Anlaşılmayan komut | "Bunu anlayamadım…" — log'a uyarı |
| Geçici hata | İnternet yok, Ollama kapalı | Yedek yola geç (bulut → temel komutlar), kullanıcıya bilgi ver |
| İzin hatası | Yasak işlem | Reddet, sebebini söyle, log'a yaz |
| Beklenmeyen hata | Kod hatası | Yakala, kullanıcıya "bir sorun oluştu" de, ayrıntıyı log'a yaz; uygulama çökmez |

`Assistant.handle_input` içinde tüm istisnalar yakalanır; `permission.denied` ve `error` olayları yayınlanır.

## 5. Loglama

- Konum: `logs/luka.log` (loguru varsa günlük döner, 14 gün saklanır).
- Biçim: `zaman | seviye | modül | mesaj`.
- Seviyeler: DEBUG (geliştirme), INFO (komutlar), WARNING (geçici hata), ERROR (hata).
- Log'a **API anahtarı, şifre, ham ses kaydı yazılmaz**.

## 6. Hata kabul ölçütü

Bir modül, beklenen hataları yakalayıp anlamlı mesajla geri dönebiliyorsa ve testleri geçiyorsa "bitti" sayılır.
