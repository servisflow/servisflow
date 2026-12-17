# Faz 1 · Ekip, roller ve katkılar

> **Durum:** v0.2 taslak · 06.12.2026 · kapsam genişlemesiyle gelen UC-08 – UC-14 sahipsiz eklendi · ekip incelemesi bekliyor
>
> Öğrenci numaraları bu belgede yer almaz; `teslim/` klasöründe tutulur. Ekip v1 ile aynıdır; roller ve use case sahiplikleri v1'den devam edecek biçimde önerilmiştir.

## 1. Ekip ve roller

| Üye | Ad Soyad | v1 rolü | v2 rolü | Önerilen v2 use case'i |
|---|---|---|---|---|
| Üye 1 | Ahmet Karavuş | Kimlik doğrulama ve güvenlik geliştiricisi | Aynı (öneri) | UC-01 |
| Üye 2 | Alperhan Karşı | İş analisti ve gereksinim mühendisi | Aynı (öneri) | UC-02 |
| Üye 3 | Mehmet Kenan Dilberoğlu | Scrum master ve backend geliştirici | Aynı (öneri) | UC-05 |
| Üye 4 | Ilgın Çutok | UI/UX ve dokümantasyon sorumlusu | UX süreci ve tasarım sistemi; UX ve tasarım çıktılarının QA/QC kapıları | UC-03 |
| Üye 5 | Kerem Erden | Yazılım mimarı ve DevSecOps | Aynı (öneri) | UC-04 |
| Üye 6 | Mehmet Ünsalan | Backend ve beyaz kutu test uzmanı | Aynı (öneri) | UC-06 |
| Üye 7 | Ahmet Selim Dostabakan | Ekip lideri, kalite güvence (QA) ve test lideri | Aynı (öneri) | UC-07 |

## 2. Use case sahipliği: v1'den devamlılık

Her üye, v1'de sahibi olduğu use case'in v2'deki karşılığını alır. v1'in UC-02 ve UC-03'ü v2'de tek use case'e (UC-02) düştüğü için Üye 3 yeni UC-05'i alır; istenirse Üye 2 ile Üye 3 yer değiştirebilir.

| v1 use case | v2 karşılığı | Önerilen sahip |
|---|---|---|
| UC-01 Kimlik doğrulama | UC-01 Giriş, servis ayarları ve personel | Üye 1 |
| UC-02 Müşteri kaydı ve arama | UC-02 Araç bulma, hızlı kayıt ve araç kartı | Üye 2 |
| UC-03 Araç kaydı ve plaka | UC-02'nin hızlı kayıt kısmı | — (Üye 3 → UC-05) |
| UC-04 Servis ziyareti açılışı | UC-03 Dijital araç kabulü | Üye 4 |
| UC-05 İş listesi | UC-04 İş emri, kalemler ve atölye panosu | Üye 5 |
| UC-06 İdempotent ✓ tamamlama | UC-06 Ek iş onayı (idempotent müşteri kararı) | Üye 6 |
| UC-07 Geçmiş ve dönemsel rapor | UC-07 Teslim ve kapanış; araç geçmişi UC-02'de | Üye 7 |
| — | UC-05 Teknisyen: işlerim ve bulgu kaydı (yeni) | Üye 3 |

v1'deki dönemsel brüt iş bedeli raporunun v2 karşılığı raporlar ve yönetici panosudur (UC-10). Kapsam Figma tasarımına genişleyince ([gereksinimler](gereksinimler.md), K9) bu use case kapsama girdi.

Kapsam genişlemesiyle gelen use case'lerin sahibi ekip toplantısında atanır:

| v2 use case | Önerilen sahip |
|---|---|
| UC-08 Randevu takvimi | — |
| UC-09 Tahsilat ve fatura | — |
| UC-10 Raporlar ve yönetici panosu | — |
| UC-11 Listeler ve müşteri kartı | — |
| UC-12 Hazır paketler ve kontrol maddeleri | — |
| UC-13 Müşteri durum sayfası ve teslim özeti | — |
| UC-14 Teknisyen: çevrimdışı çalışma | — |

## 3. Katkı ilkeleri

- Use case sahibi, o use case'in ilk geliştiricisi ve testlerinin sorumlusudur (v1 ilkesi).
- Katkı yalnız use case sayısıyla değil, commit, PR, kod incelemesi ve belge kayıtlarıyla izlenir. Raporda her use case için sahip, geliştiren ve inceleyen ayrı gösterilir.
- v1'de beş use case'in (UC-01–04 ve UC-06) sahibi GitHub organizasyonuna eklenmediği ya da ulaşılamadığı için bu use case'leri başka bir üye geliştirdi. v2 için öneri: Faz 3 başlamadan bütün üyeler organizasyona ve GitHub Projects panosuna eklenir; sahibi bir hafta içinde ilk PR'ını açmayan use case ekip toplantısında yeniden atanır ve raporda gerçekleşen katkı olarak yazılır.

## 4. Fazlara göre koordinasyon (öneri)

| Faz | Koordinasyon | Ana çıktılar |
|---|---|---|
| Faz 1 | Üye 2, Üye 4 | Gereksinimler, use case'ler, izlenebilirlik, ekip, süreç |
| Faz 2 | Üye 7, Üye 5 | Faz 1 incelemesi, kalite kapıları, test planı, güvenlik risk değerlendirmesi |
| Faz 3 | Üye 5 ve use case sahipleri | Mimari kararlar, kod, kod inceleme kayıtları |
| Faz 4 | Üye 6, Üye 7; kullanılabilirlik testi Üye 4; devreye alma Üye 5 | Testler, McCabe, kullanılabilirlik testi, yayın |
| Faz 5 | Üye 7, Üye 4 ve tüm ekip | Final raporu, demo, her üyenin öğrendikleri |

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 25.11.2026 | İlk taslak: v1 ekibi, v2 rol ve use case sahipliği önerisi |
| v0.2 | 06.12.2026 | Yönetici panosunun MVP dışı olduğu cümlesi kaldırıldı (K8 kalktı). UC-08 – UC-14 sahipsiz olarak listelendi. |
