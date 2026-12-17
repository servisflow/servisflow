# Bilişsel gözden geçirme (persona görevleri)

> Kaynak: FigJam süreç board'u · 5. Doğrulama (node 39:2835)

Her [persona](../02-tanimlama/personalar.md) için tipik bir görev, prototip üzerinde adım adım yürütüldü. "Bulgu N" atıfları [sezgisel değerlendirme](sezgisel-degerlendirme.md) tablosundaki numaralardır.

| Persona | Görev | Yol | Takılma noktası | Sonuç |
|---|---|---|---|---|
| Murat (danışman) | Randevusuz gelen 34 ABC 123'ü kabul et | S1 → Ctrl K (S2) → Yeni kabul (S4) → Kabul et (S5) | Arama sonucunda satıra mı butona mı basılacağı; iki yol da çalışıyor | Başarılı |
| Murat (danışman) | Bulguları müşteriye onaya gönder | S5 → Onay iste | Gönderim sonrası geri bildirim zayıf (bulgu 1) | Başarılı, iyileştirilmeli |
| Hasan (usta) | Golf'teki ön balata bulgusunu kaydet | S7 → kart → S8 → Kaydet | Yeni öneri ekleme eylemi yok (bulgu 12) | Kısmen başarılı |
| Elif (araç sahibi) | Ön balatayı onayla, arkayı ertele | S9 → Onayla / Şimdilik değil → Onayla ve imzala → S10 | İmza adımı yok; kararsız öneri durumu belirsiz (bulgu 5, 13) | Başarılı, eksik adım var |
| Elif (araç sahibi) | Aracın ne zaman hazır olacağını öğren | S10 (link açılınca) | — | Başarılı |
| Kemal (servis sahibi) | Günün alacaklarını gör | W7 (yalnız taslak) | Detaylı tasarım yok | Test edilemez |
