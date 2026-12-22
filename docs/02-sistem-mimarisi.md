# 02 — Sistem Mimarisi Şeması

## 1. Katmanlı görünüm

```
┌──────────────────────────────────────────────────────────────────────────┐
│                              KULLANICI                                   │
│        Ses (mikrofon)   ·   Klavye kısayolu   ·   (ileride) fiziksel buton│
└───────────────────────────────────┬──────────────────────────────────────┘
                                    │ giriş
┌───────────────────────────────────▼──────────────────────────────────────┐
│                           GİRİŞ KATMANI                                  │
│  interface/desktop.py   ·   voice/wake_word.py   ·   voice/speech_to_text │
│  → ham girişi metne çevirir, Core'a iletir                               │
└───────────────────────────────────┬──────────────────────────────────────┘
                                    │ Command(text, source)
┌───────────────────────────────────▼──────────────────────────────────────┐
│                         LUKA CORE (çekirdek)                             │
│                                                                          │
│   core/session_manager.py ── oturum yaşam döngüsü, bağlam                │
│   core/command_handler.py ── niyet tespiti + yönlendirme                 │
│   core/event_manager.py   ── olay veri yolu (yayın/abone)                │
│   core/assistant.py       ── modül orkestrasyonu, tek karar noktası      │
└───┬───────────────┬───────────────────┬───────────────────┬──────────────┘
    │               │                   │                   │
    ▼               ▼                   ▼                   ▼
┌─────────┐   ┌───────────┐      ┌────────────┐     ┌──────────────────┐
│  AI     │   │  HAFIZA   │      │  ARAÇLAR   │     │  ÇIKTI KATMANI   │
│         │   │           │      │            │     │                  │
│ ai_mgr  │   │ memory_mgr│      │ app_ctrl   │     │ interface/desktop│
│ local_ai│   │ database  │      │ sys_ctrl   │     │ voice/text_to_   │
│ cloud_ai│   │ mem_search│      │ web_search │     │       speech     │
└────┬────┘   └─────┬─────┘      └─────┬──────┘     └────────┬─────────┘
     │              │                  │                     │
     ▼              ▼                  ▼                     ▼
┌─────────┐   ┌───────────┐      ┌────────────┐     ┌──────────────────┐
│ Ollama  │   │  SQLite   │      │ İşletim    │     │ Ekran + Hoparlör │
│ (yerel) │   │ data/*.db │      │ sistemi    │     │                  │
│ Bulut   │   │           │      │ / internet │     │                  │
└─────────┘   └───────────┘      └────────────┘     └──────────────────┘

           ┌──────────────────────────────────────────────┐
           │  config/ : settings.py  ·  permissions.py    │  ← her katman okur
           │  logs/   : hata & olay kayıtları             │
           └──────────────────────────────────────────────┘
```

## 2. Akış (bir komutun yolculuğu)

```
Kullanıcı: "Chrome'u aç"
   │
   ├─1─► Giriş katmanı (ses → metin  veya  klavye → metin)
   ├─2─► CommandHandler: niyet = open_app, hedef = "chrome"
   ├─3─► PermissionManager: izinli mi? (config/permissions.py)
   │        ├─ hayır → "Bu işlem izinli değil" → ÇIKTI
   │        └─ evet  → devam
   ├─4─► tools/application_control.acikla("chrome")
   ├─5─► EventManager: "command.executed" olayı yayınlanır
   ├─6─► MemoryManager: kayıt (ne, ne zaman)
   └─7─► Çıktı: ekranda yanıt + (Faz 5) sesli yanıt
```

AI gerektiren komutlarda 3. adım yerine `ai/ai_manager.answer(prompt)` çağrılır:

```
ai_manager.answer(prompt)
   ├─ local_ai hazır mı?  ── evet → Ollama yanıtı
   ├─ değilse cloud_ai     ── evet → bulut yanıtı
   └─ hiçbiri yoksa        ──► "AI şu anda kullanılamıyor" + temel komut modu
```

## 3. Tasarım ilkeleri

1. **Core, AI'dan bağımsızdır.** AI modülleri opsiyonel eklentidir; hata verirlerse Core çalışmaya devam eder.
2. **Tek karar noktası.** Modüller birbirini doğrudan çağırmaz; `assistant.py` ve `event_manager.py` üzerinden konuşur.
3. **Arayüz değiştirilebilir.** `interface/desktop.py` bugün masaüstü; yarın sesli veya web arayüzü eklenebilir, Core değişmez.
4. **İzin önce gelir.** Her araç çağrısı `permissions.py` kontrolünden geçer.
5. **Her şey loglanır.** Olaylar ve hatalar `logs/` altına yazılır.
