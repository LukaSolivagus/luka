# 05 — Güvenlik ve İzin Kuralları

## 1. Temel ilkeler

1. **Varsayılan ret.** İzin listesinde açıkça yazmayan her işlem reddedilir.
2. **İzin kapısı tek yerde.** Tüm araç çağrıları `config/permissions.py` üzerinden geçer; modüller kendi izin kararını vermez.
3. **Geri alınamaz işlemler onay ister.** Silme, kapatma, para/kayıt değiştiren işlemler kullanıcı onayı olmadan çalışmaz.
4. **Sırlar koda girmez.** API anahtarları `.env`'de tutulur, `.gitignore` ile depo dışında bırakılır.
5. **Gizlilik.** Mikrofon kaydı ve hafıza verisi yalnızca bu makinede kalır; bulut AI'ya gönderim kullanıcı izniyle ve yalnızca gerekli metinle yapılır.

## 2. İzin seviyeleri

| Seviye | Anlam | Örnek | Davranış |
|---|---|---|---|
| `ALLOW` | Serbest | Sistem bilgisi okuma, uygulama açma | Doğrudan çalışır |
| `CONFIRM` | Onay gerekir | Uygulama kapatma, dosya silme, bilgisayarı kilitleme | Kullanıcıya "onaylıyor musun?" sorulur |
| `DENY` | Yasak | Format, kayıt defteri silme, ödeme, kimlik bilgisi okuma | Reddedilir, log'a yazılır |

## 3. İzin tablosu (`config/permissions.py` içinde)

| Araç | Eylem | Seviye |
|---|---|---|
| `system_control` | `info` — sistem bilgisi okuma | ALLOW |
| `system_control` | `volume` — ses seviyesi değiştirme | ALLOW |
| `system_control` | `lock` — ekran kilitleme | CONFIRM |
| `system_control` | `sleep` — uyku | CONFIRM |
| `system_control` | `shutdown` — kapatma / yeniden başlatma | CONFIRM |
| `application_control` | `open` — uygulama açma | ALLOW |
| `application_control` | `close` — uygulama kapatma | CONFIRM |
| `web_search` | `search` — arama | ALLOW |
| `ai` | `cloud` — metni buluta gönderme | CONFIRM |
| `memory` | `read` / `write` | ALLOW |
| `memory` | `clear` — tüm hafızayı silme | CONFIRM |

**Kesin yasak eylemler** (araç adından bağımsız, her zaman DENY):
`delete_file`, `format`, `registry_delete`, `payment`, `read_credentials`.

## 4. Uygulama kuralları

- Her `CONFIRM` isteği kullanıcıya ne yapılacağını açıkça söyler; zaman aşımı (örn. 15 sn) sonunda **hayır** sayılır.
- Reddedilen veya izinsiz denenen her işlem `logs/` altına yazılır (`permission.denied` olayı).
- AI'nın ürettiği komutlar da aynı izin kapısından geçer; AI "izin ver" diyemez.
- Komut satırı çağrıları parametre listesiyle yapılır (shell string birleştirme yok) — komut enjeksiyonuna karşı.

## 5. Kod karşılığı

```python
from config import permissions

permissions.check("application_control", "close")   # → Level.CONFIRM
permissions.is_allowed("application_control", "open")  # → True
permissions.require("system_control", "format")     # → PermissionDenied
```

Bu davranışlar `tests/test_permissions.py` ile test edilir.
