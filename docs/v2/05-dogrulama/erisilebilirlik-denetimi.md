# Erişilebilirlik denetimi (WCAG 2.2)

> Kaynak: FigJam süreç board'u · 5. Doğrulama (node 39:2835)

Kontrast oranları renk değerlerinden hesaplandı. Metin için en az 4,5:1 (AA), arayüz bileşenleri ve grafik öğeler için en az 3:1 (1.4.11) aranır.

## Değerlendirme anındaki durum

| Kontrol | Ölçülen | Sonuç | Aksiyon | Durum |
|---|---|---|---|---|
| Beyaz metin / yeşil "Onayla" butonu | 3,30:1 | AA başarısız (4,5:1 gerekli) | bg/success → green/700: 5,02:1 | Düzeltildi |
| Arama yer tutucusu (gri / açık gri) | 4,34:1 | AA başarısız | text/secondary'ye geçildi | Düzeltildi |
| Form alanı kenarı | 1,48:1 | 1.4.11 başarısız (3:1 gerekli) | Yeni border/input (gray/500): 4,76:1. İkincil buton ve çip kenarları hâlâ 1,48:1 | Kısmen |
| Durum rozetleri metin / zemin | 4,51–11,87:1 | AA geçer | — | Tamam |
| Sarı bulgu noktası | 2,15:1 | Grafik öğe 3:1 altında | Renk tek başına kullanılmıyor; her noktanın yanında metin var | Kabul |
| Mobil dokunma alanları | 44–48 px | 2.5.8 geçer (en az 24 px) | — | Tamam |
| Mobil gövde metni | 16 px | Okunabilir | — | Tamam |
| Renk tek bilgi kaynağı mı? | Gecikme, bulgu, durum | Gecikme yalnız renkti | "gecikti" metni eklendi | Düzeltildi |

## v0.1'deki karşılığı

| Kontrol | v0.1'de ne yapıldı | Durum |
|---|---|---|
| Form alanı kenarı | Tasarım sistemi kütüphanesinde ikincil buton ve çip kenarları da border/input (4,76:1) token'ına bağlandı. | Giderildi |
