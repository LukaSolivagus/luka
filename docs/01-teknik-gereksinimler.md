# 01 — LUKA Teknik Gereksinim Belgesi

Sürüm: 0.2 (Faz 2 başı) · Durum: Uygulanıyor

## 1. Amaç

Kullanıcının bilgisayarında çalışan, ses ve klavye ile yönetilen, yerel ve bulut yapay zekâyı
birlikte kullanabilen, hafıza tutan ve sistem/uygulama işlemlerini güvenli biçimde yapan
kişisel bir asistan geliştirmek.

## 2. Kapsam

| Kapsam içi | Kapsam dışı (bu sürümde) |
|---|---|
| Sesli komut (uyandırma kelimesi + STT) | Mobil uygulama |
| Sesli yanıt (TTS) | Çoklu kullanıcı / sunucu dağıtımı |
| Klavye kısayolu ile tetikleme | Bulut barındırma (hosting) |
| Yerel AI (Ollama) ve bulut AI | Donanım sürücüsü geliştirme |
| SQLite hafıza ve arama | Fiziksel buton (donanım geldiğinde) |
| Uygulama açma / kapatma, sistem bilgisi | Web tarayıcı otomasyonu (Faz 3+) |

## 3. Fonksiyonel gereksinimler

| No | Gereksinim | Öncelik | Faz | Durum |
|---|---|---|---|---|
| FR-01 | Sistem, metin komutunu alıp işleyebilmeli | Zorunlu | 2 | ✅ |
| FR-02 | Bilinen komutlar AI olmadan da çalışmalı (fallback) | Zorunlu | 2 | ✅ |
| FR-03 | Komutlar modüllere yönlendirilmeli (command handler) | Zorunlu | 2 | ✅ |
| FR-04 | Olaylar (event) yayınlanıp dinlenebilmeli | Zorunlu | 2 | ✅ |
| FR-05 | Oturum (session) başlatılıp kapatılabilmeli | Zorunlu | 2 | ✅ |
| FR-06 | Yerel AI (Ollama) ile yanıt üretilebilmeli | Zorunlu | 3 | ⏳ |
| FR-07 | Yerel AI yoksa/çevrimdışıysa bulut AI'ya geçilmeli | Zorunlu | 3 | ⏳ |
| FR-08 | Bulut AI da yoksa kullanıcıya anlamlı hata dönmeli | Zorunlu | 3 | ✅ (metin) |
| FR-09 | Konuşmalar ve tercihler SQLite'a kaydedilmeli | Zorunlu | 3 | ⏳ |
| FR-10 | Hafızada anahtar kelime ile arama yapılabilmeli | Zorunlu | 3 | ⏳ |
| FR-11 | Uygulama açma/kapama komutları çalışmalı | Zorunlu | 4 | ⏳ |
| FR-12 | Sistem bilgisi (CPU, RAM, disk, pil) okunabilmeli | Zorunlu | 4 | ⏳ |
| FR-13 | Web arama aracı (izinli olduğunda) çalışmalı | İsteğe bağlı | 4 | ⏳ |
| FR-14 | Sesli komut ile uyandırma kelimesi algılanmalı | Zorunlu | 5 | ⏳ |
| FR-15 | Yanıtlar sesli okunabilmeli (TTS) | Zorunlu | 5 | ⏳ |
| FR-16 | Masaüstü arayüzü (durum, yanıt, giriş alanı) | Zorunlu | 5 | ⏳ |
| FR-17 | Tüm işlemler log'a yazılmalı | Zorunlu | 2 | ✅ |

## 4. Fonksiyonel olmayan gereksinimler

| No | Gereksinim | Ölçüt |
|---|---|---|
| NFR-01 | Çevrimdışı çalışabilme | İnternet yokken FR-01, FR-02, FR-11, FR-12 çalışır |
| NFR-02 | AI bağımsızlığı | AI modülleri kapalıyken Core çökmez |
| NFR-03 | Yanıt süresi | Bilinen komut < 500 ms; AI yanıtı modele bağlı |
| NFR-04 | Güvenlik | Tehlikeli işlemler izin dosyasından geçer (bkz. 05) |
| NFR-05 | Gözlemlenebilirlik | Her hata `logs/` altına zaman damgalı yazılır |
| NFR-06 | Genişletilebilirlik | Yeni araç eklemek yalnızca yeni modül + kayıt ile olur |
| NFR-07 | Taşınabilirlik | Windows birincil hedef; kod işletim sistemi kontrolünü soyutlar |
| NFR-08 | Gizlilik | Ses kaydı ve veriler yerelde kalır; bulut AI yalnızca kullanıcı izniyle |

## 5. Teknik kısıtlar

- Ana dil: **Python 3.13** (`.venv` içinde 3.13.14).
- Bağımlılıklar sanal ortam (`.venv`) içinde, `requirements.txt` ile yönetilir.
- Git sürüm kontrolü zorunlu; her faz sonu etiketli (tag) sürüm.
- Kod stili: PEP 8, tip ipuçları (type hints), modül başına tek sorumluluk.

## 6. Varsayımlar ve açık noktalar

1. Python sürümü **3.13.14** olarak sabitlendi (kullanıcı kararı).
2. Bulut AI sağlayıcısı henüz seçilmedi (Faz 3'te karar verilecek).
3. Fiziksel buton donanımı Faz 5 sonrası ayrı bir faz olarak ele alınacak.
4. Uyandırma kelimesi varsayılan olarak "luka".
