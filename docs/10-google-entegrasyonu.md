# 10 — Google Entegrasyonu (Drive · Calendar · Gmail)

## Mimari
```
LUKA AI  →  komut niyeti (google_drive / google_calendar / google_mail)
   │
   ▼
integrations/google_auth.py      ← OAuth 2.0, token yenileme, güvenli saklama
   ├── integrations/google_drive.py      (listele, ara, indir, yükle, sil)
   ├── integrations/google_calendar.py   (liste, bugün, ekle, sil)
   └── integrations/google_gmail.py      (listele, özet, gönder)
```

## Kurulum durumu
| Adım | Durum |
| --- | --- |
| Google Cloud projesi | ✅ `luka-integrations` |
| Drive / Calendar / Gmail API | ✅ açık |
| OAuth istemcisi (masaüstü) | ✅ `data/google_oauth.json` |
| Kütüphaneler | ✅ google-auth, google-auth-oauthlib, google-api-python-client |
| Kullanıcı girişi | ⏳ `google bağlan` → tarayıcıda onay |

## İzinler (scope)
- `drive.file` — LUKA'nın eriştiği dosyalar
- `calendar` — etkinlik okuma/yazma
- `gmail.readonly` — e-posta okuma
- `gmail.send` — e-posta gönderme (onaylı)

## Komutlar
| Komut | Ne yapar |
| --- | --- |
| `google bağlan` | Tarayıcıyı açar, hesap girişi + izin |
| `google durumu` | Bağlı mı, istemci dosyası hazır mı |
| `drive'daki dosyalar` / `drive'da ara rapor` | Drive listeleme / arama |
| `bugünkü etkinlikler` / `yarınki etkinlikler` | Takvim |
| `gelen e-postalarımı özetle` | Gmail okunmamış özeti |

## Güvenlik
- Token `data/google_token.json` (izin 600, `.gitignore`'da) — düz metin değil, OAuth jetonu.
- İstemci dosyası `data/google_oauth.json` — `.gitignore`'da, depoya gitmez.
- E-posta gönderme `config/permissions.py` içinde `integration.send` = **CONFIRM**; kullanıcı onayı olmadan gönderilmez.
- Drive silme (`google_drive.delete`) onay gerektirir.

## Test
`tests/test_faz5.py` içinde 4 Google testi (istemci tanıma, bağlı değilken anlamlı mesaj, durum metni, token yokken bağlanmama). Toplam takım: **109 test**.
