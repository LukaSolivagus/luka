# 04 — Modüllerin Görevleri

Her modülün **ne yaptığı ve ne yapmadığı** aşağıda tanımlıdır.
✅ = yazıldı (Faz 2) · ⏳ = planlandı.

## Giriş

| Modül | Görev | Sorumlu olduğu | Sorumlu olmadığı | Durum |
|---|---|---|---|---|
| `main.py` | Programı başlatır, ayarları yükler, Core'u ayağa kaldırır | Başlatma sırası, kapanış temizliği | İş mantığı | ✅ |
| `interface/desktop.py` | Durum, yanıt ve giriş alanı; kısayolu dinler | Görsel katman | Komut yorumlama | ⏳ Faz 5 |

## Core (çekirdek)

| Modül | Görev | Sorumlu olduğu | Sorumlu olmadığı | Durum |
|---|---|---|---|---|
| `core/assistant.py` | Orkestrasyon: girişi alır, handler/AI/hafıza/araçları çağırır | Tek karar noktası | Alt sistemlerin iç işleyişi | ✅ |
| `core/command_handler.py` | Metni niyete çevirir, doğru modüle yönlendirir | Niyet tespiti, parametre çıkarma | İşlemi fiilen yapmak | ✅ |
| `core/event_manager.py` | Olay yayınlama/abone olma | Olay veri yolu | Olayın içeriğini üretmek | ✅ |
| `core/session_manager.py` | Oturum başlat/kapat, aktif bağlam | Yaşam döngüsü | Kalıcı veri (o hafızada) | ✅ |
| `core/logging_setup.py` | Günlük dosyası ve biçimi | Kayıt yazma | İş mantığı | ✅ |

## Yapay zekâ

| Modül | Görev | Sorumlu olduğu | Sorumlu olmadığı | Durum |
|---|---|---|---|---|
| `ai/ai_manager.py` | Yerel/bulut seçimi, yedekleme (fallback), birleşik `answer()` arayüzü | Sağlayıcı seçimi | Modelin kendisi | ⏳ Faz 3 |
| `ai/local_ai.py` | Ollama'ya istek, model durumu kontrolü | Çevrimdışı çalışma | Bulut çağrıları | ⏳ Faz 3 |
| `ai/cloud_ai.py` | Bulut API çağrısı, anahtar yönetimi, kota hatası | İnternetli güçlü yanıt | Yerel model | ⏳ Faz 3 |

## Hafıza

| Modül | Görev | Sorumlu olduğu | Sorumlu olmadığı | Durum |
|---|---|---|---|---|
| `memory/memory_manager.py` | Hafıza API'si: kaydet, hatırla, unut | Hafıza politikası | SQL detayları | ⏳ Faz 3 |
| `memory/database.py` | SQLite bağlantısı, tablo oluşturma, sorgular | Veri kalıcılığı | Arama sıralaması | ⏳ Faz 3 |
| `memory/memory_search.py` | Anahtar kelime / benzerlik araması | Sıralama ve filtreleme | Kayıt yazma | ⏳ Faz 3 |

## Ses

| Modül | Görev | Sorumlu olduğu | Sorumlu olmadığı | Durum |
|---|---|---|---|---|
| `voice/wake_word.py` | "luka" uyandırma kelimesini dinler | Sürekli dinleme, tetikleme | Konuşmayı yazıya çevirme | ⏳ Faz 5 |
| `voice/speech_to_text.py` | Konuşmayı metne çevirir | STT | Niyet anlama | ⏳ Faz 5 |
| `voice/text_to_speech.py` | Yanıtı seslendirir | TTS, ses/ton ayarı | Yanıt üretme | ⏳ Faz 5 |

## Araçlar

| Modül | Görev | Sorumlu olduğu | Sorumlu olmadığı | Durum |
|---|---|---|---|---|
| `tools/application_control.py` | Uygulama açma / kapatma / listeleme | Süreç başlatma | İzin kontrolü (config'de) | ⏳ Faz 4 |
| `tools/system_control.py` | Sistem bilgisi, ses seviyesi, kilit ekranı vb. | OS komutları | Tehlikeli işlem (izinli değilse) | ⏳ Faz 4 |
| `tools/web_search.py` | Web araması, özet döndürme | Ağ isteği | Sonucu yorumlama (AI'da) | ⏳ Faz 4 |

## Yapılandırma

| Modül | Görev | Durum |
|---|---|---|
| `config/settings.py` | Yollar, model adları, dil, ses tercihleri, `.env` okuma | ✅ |
| `config/permissions.py` | Hangi aracın hangi eylem için izinli olduğu; güvenlik kapısı | ✅ |
