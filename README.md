# LUKA

Kişisel yapay zekâ asistanı — ses, klavye kısayolu ve ileride fiziksel buton ile kontrol edilen,
yapay zekâdan bağımsız çalışan bir ana kontrol merkezi (LUKA Core).

> **Durum:** Faz 2 başladı — Core (AI'sız çekirdek) çalışıyor.

## Mimari (özet)

```
KULLANICI (ses · klavye kısayolu · fiziksel buton)
        │
   LUKA CORE  ── ana kontrol merkezi, modül yöneticisi
   ├── Yerel yapay zekâ      (Ollama · internetsiz)
   ├── Bulut yapay zekâ      (internet · daha güçlü modeller)
   ├── Hafıza sistemi        (SQLite · arama · kayıtlar)
   └── Araçlar ve modüller   (bilgisayar · uygulamalar · donanım)
        │
   ÇIKTI (ekranda yanıt · sesli yanıt · gerçekleştirilen işlem)
```

Temel ilke: **LUKA Core yapay zekâdan bağımsızdır.** Yapay zekâya erişilemese bile
temel komutlar, uygulama açma ve bazı sistem işlemleri çalışmaya devam eder.

## Klasör yapısı

```
Luka/                      ← proje kökü
├── main.py                Giriş noktası
├── config/                settings.py · permissions.py
├── core/                  assistant · command_handler · event_manager · session_manager · logging_setup
├── ai/                    ai_manager · local_ai · cloud_ai
├── memory/                memory_manager · database · memory_search
├── voice/                 speech_to_text · text_to_speech · wake_word
├── tools/                 application_control · system_control · web_search
├── interface/             desktop.py
├── data/                  SQLite veritabanı (çalışma zamanı)
├── logs/                  Hata ve olay kayıtları
├── tests/                 Otomatik testler
├── docs/                  Tasarım belgeleri
├── requirements.txt
└── README.md
```

## Belgeler

| Belge | Dosya |
|---|---|
| Teknik gereksinim belgesi | [docs/01-teknik-gereksinimler.md](docs/01-teknik-gereksinimler.md) |
| Sistem mimarisi şeması | [docs/02-sistem-mimarisi.md](docs/02-sistem-mimarisi.md) |
| Teknolojiler listesi | [docs/03-teknolojiler.md](docs/03-teknolojiler.md) |
| Modül görevleri | [docs/04-modul-gorevleri.md](docs/04-modul-gorevleri.md) |
| Güvenlik ve izin kuralları | [docs/05-guvenlik-ve-izinler.md](docs/05-guvenlik-ve-izinler.md) |
| Test ve hata yönetimi planı | [docs/06-test-ve-hata-yonetimi.md](docs/06-test-ve-hata-yonetimi.md) |
| 5 fazlık geliştirme takvimi | [docs/07-gelistirme-takvimi.md](docs/07-gelistirme-takvimi.md) |

## Kurulum ve çalıştırma

```powershell
.venv\Scripts\activate          # sanal ortam (Python 3.13)
pip install -r requirements.txt
python main.py                  # etkileşimli metin modu
python main.py "saat kaç"       # tek komut
python -m pytest                # testler
```

Şu an çalışan komutlar: `merhaba`, `saat kaç`, `sistem durumu`, `<uygulama> aç`,
`<uygulama> kapat`, `ara: <konu>`, `yardım`, `çık`.
Araç modülleri Faz 4'te, yapay zekâ Faz 3'te bağlanacak.


---

## Faz 5 — LUKA 1.0

- **Bilgisayar kontrolü:** dosya/klasör işlemleri, süreç ve sistem durumu, tarayıcı, uygulama yönetimi
- **Entegrasyonlar:** takvim, e-posta taslağı, görev yöneticisi, web araştırması, dosya servisi
- **Güvenlik:** kullanıcı rolleri, işlem izinleri, onay kapısı, dosya erişim sınırları, denetim kaydı, DPAPI ile şifreli anahtar kasası, hafıza yedekleme/geri yükleme
- **Otomasyon:** çok adımlı görev planı, önceliklendirme, hata durumunda güvenli durma, tekrarlayan görevler
- **Arayüz:** Sistem Durumu / Hafıza / Görevler / Ayarlar sekmeleri (model seçimi, ses ayarları)
- **Paketleme:** `app_packaging/setup.py` (PyInstaller derleme, Inno Setup kurulum, otomatik başlatma), `app_packaging/updater.py`

Ayrıntılar: [docs/09-faz5-ozellikler.md](docs/09-faz5-ozellikler.md)
