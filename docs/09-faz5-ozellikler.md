# 09 — Faz 5: LUKA 1.0 Özellikleri

## 5.1 Gelişmiş bilgisayar kontrolü
| Modül | Ne yapar | Komut örneği |
| --- | --- | --- |
| `tools/file_manager.py` | Klasör listeleme, dosya okuma/yazma, arama, klasör özeti | "Luka klasörünü listele", "README dosyasını oku", "dosya ara *.md" |
| `tools/process_manager.py` | Süreç listesi, CPU/RAM/disk/pil raporu, süreç kapatma | "sistem durumu" |
| `tools/browser_control.py` | Tarayıcıda adres/sorgu açma, sayfa başlığı ve metni | "google'da ara ..." |
| `tools/application_control.py` | Uygulama açma/kapatma (Faz 2'den genişletildi) | "Chrome'u aç" |

## 5.2 Dış servis entegrasyonları
| Servis | Dosya | Durum |
| --- | --- | --- |
| Takvim | `integrations/calendar_service.py` | Yerel takvim (`data/calendar.json`) her zaman çalışır; Google anahtarı `GOOGLE_CALENDAR_KEY` |
| E-posta | `integrations/email_service.py` | Taslak hazırlar (`data/mail_drafts.json`); gönderim yapmaz, anahtar `EMAIL_API_KEY` |
| Görev yönetimi | `automation/task_manager.py` | `data/tasks.json`; ekle/tamamla/sil/öncelik |
| Web araştırması | `integrations/research.py` | Birden çok kaynaktan başlık + özet, tekrarları atar |
| Dosya servisi | `integrations/files_service.py` | İzinli alanlarda arama + klasör özeti; bulut anahtarı `CLOUD_STORAGE_KEY` |

API anahtarları koda yazılmaz: `security/secret_store.py` (Windows DPAPI) ile
`data/secrets.dat` içinde şifreli saklanır; yoksa `.env`/ortam değişkeni okunur.

## 5.3 Güvenlik sistemi
- **Kullanıcı yetkilendirmesi:** `security/auth.py` — `owner` ve `guest` rolleri.
- **İşlem izinleri:** `config/permissions.py` — ALLOW / CONFIRM / DENY; yasak işlemler: `delete_file, format, registry_delete, payment, read_credentials`.
- **Onay kapısı:** `ApprovalGate` (`security/auth.py`) — CONFIRM seviyeli işlemler (kapatma, yeniden başlatma, silme, yazma, gönderme) kullanıcı onayı ister.
- **Dosya erişim sınırları:** `security/file_access.py` — izinli kökler: proje klasörü, `data/`, Masaüstü/Belgeler/İndirilenler (TR+EN), `LUKA_ALLOWED_ROOTS`; yasak: `C:/Windows`, `Program Files`, `ProgramData`.
- **İşlem kayıtları:** `security/audit.py` → `data/audit.log` (JSON satırları; `audit.tail()`, `audit.denied()`).
- **Hafıza yedekleme/geri yükleme:** `security/backup.py` → `data/backups/luka-YYYYMMDD-HHMMSS.db`; `backup_database()`, `list_backups()`, `restore_database()`.

## 5.4 Gelişmiş otomasyon
- `automation/planner.py`: cümleyi adımlara böler (`split_steps`), göreve çevirir (`build_task`), öncelik atar (yüksek/normal/düşük), tekrarlayan görevi algılar (`is_recurring`).
- `Executor`: adımları sırayla çalıştırır, ilk hatada güvenli şekilde durur (`stop_on_error=True`), rapor üretir.
- `automation/task_manager.py`: kalıcı görev listesi (`data/tasks.json`), öncelik ve tekrar bilgisi.

Örnek:
```
LUKA, docs klasörünü aç, dosyaları incele ve özetle
→ Görev: docs klasörünü aç, dosyaları incele ve özetle (öncelik: normal)
  • docs klasörünü aç: docs klasöründe 8 öğe var efendim.
  • dosyaları incele: 8 metin dosyası var efendim.
  • özetle: Kısa özet: ...
```

## 5.5 Gelişmiş kullanıcı arayüzü
`interface/desktop.py` — sohbet alanının altında sekmeler:
- **Sistem Durumu:** CPU/RAM/disk/pil, en çok bellek kullanan süreçler, son işlem kayıtları.
- **Hafıza:** kayıt listesi, Yenile / Yedekle / Kayıtları Temizle.
- **Görevler:** görev listesi (öncelik + durum).
- **Ayarlar:** yapay zekâ modeli seçimi (yerel Ollama modelleri + bulut modeli), sesli yanıt aç/kapa, ses seviyesi.

## 5.6 Performans ve güvenilirlik testleri
- `pytest` takımı: **100 test** (güvenlik, dosya, otomasyon, entegrasyon, hafıza, komut, araçlar).
- İnternetsiz çalışma: tüm komutlar yerel; ağ yoksa arama/araştırma boş döner, çekirdek çalışmaya devam eder.
- Hata yönetimi: her araç sonucu `ok/message` döndürür, çekirdek çökmez.

## 5.7 Paketleme ve LUKA 1.0
| İş | Komut |
| --- | --- |
| Çalıştırılabilir klasör | `python app_packaging/setup.py build` (PyInstaller gerekir) |
| Kurulum dosyası | `python app_packaging/setup.py installer` (Inno Setup `iscc`) |
| Başlangıçta otomatik çalışma | `python app_packaging/setup.py autostart` / `autostart-off` |
| Güncelleme denetimi | `app_packaging/updater.py` (`check()`, `describe()`) |
| Sürüm | `python app_packaging/setup.py version` → `Luka 1.0.0` |

Yedekleme/kurtarma: `security/backup.py` + arayüzdeki **Hafıza → Yedekle** düğmesi.


## Bulut depolama nasıl bağlanır?

`integrations/cloud_storage.py` — Google Drive, Dropbox ve OneDrive için gerçek bağlantı katmanı.

1. Sağlayıcıdan bir erişim jetonu (token) alın (Drive: OAuth 2.0 access token, Dropbox: app access token, OneDrive: Microsoft Graph token).
2. Jetonu şifreli kasaya ekleyin:
   ```
   bulut anahtarı ekle google <jeton>
   bulut anahtarı ekle dropbox <jeton>
   bulut anahtarı ekle onedrive <jeton>
   ```
3. Kontrol: `bulut depolama durumu` → hangi servis bağlı.
4. Kullanım: `buluttaki dosyalar` (listeleme), yükleme/indirme `cloud.yukle(...)`, `cloud.indir(...)` (yükleme onay ister — `cloud_storage.upload` = CONFIRM).

Jetonlar `.env` yerine DPAPI ile şifrelenmiş `data/secrets.dat` içinde tutulur.
Bağlı servis yoksa komutlar "Bağlı bir bulut servisi yok efendim" der; yerel dosya servisi çalışmayı sürdürür.
