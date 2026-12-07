# Faz 1 · İzlenebilirlik matrisi

> **Durum:** v0.5 · 06.12.2026 · kapsam genişlemesi: Should hikâyeleri, UC-08 – UC-14, FR-16 – FR-32, BR-17 – BR-27 eklendi · ekip incelemesi bekliyor
>
> Zincir: kullanıcı hikâyesi → use case → fonksiyonel gereksinim → iş kuralı → kalite gereksinimi → ekran → özellik dosyası → test. Özellik dosyaları ve değişmezler [doğrulama çerçevesinde](../faz2/dogrulama-cercevesi.md), karar tabloları (KT) [gereksinimlerde](gereksinimler.md). Test düzeyindeki matrisi Faz 3'te test işaretlerinden (`@pytest.mark.req`) bir betik üretir. GitHub issue ve PR sütunları Faz 3'te doldurulacak.

## Hikâyeden teste

| Hikâye | UC | FR | BR | NFR | Ekran | Özellik dosyası | Karar tablosu ve değişmez |
|---|---|---|---|---|---|---|---|
| M1 Aracı bulmak | UC-02, UC-11 | FR-03, FR-15, FR-21, FR-22, FR-26 | BR-04, BR-05, BR-06, BR-26 | NFR-11, NFR-17 | S2, S3, S14, S15, S16, S16b | `arac-bulma-ve-kayit` | — |
| M2 Hızlı araç kaydı | UC-02 | FR-04 | BR-04, BR-05, BR-06, BR-07 | NFR-12 | S19 | `arac-bulma-ve-kayit` | — |
| M3 Dijital kabul | UC-03 | FR-05, FR-19 | BR-07, BR-08, BR-15, BR-22 | NFR-09, NFR-12 | S4 | `arac-kabulu` | — |
| M4 İş emri ve kalemler | UC-04, UC-12 | FR-06, FR-07, FR-23, FR-25 | BR-01, BR-02, BR-03, BR-09, BR-12, BR-25 | NFR-07, NFR-08 | S5, S17 | `is-emri-ve-pano` | D1 |
| M5 Teknisyenin işleri | UC-05, UC-14 | FR-09, FR-27, FR-28 | BR-12, BR-23, BR-24 | NFR-04, NFR-10, NFR-15 | S7, S20, S21–S21e | `teknisyen-islerim` | KT-5 |
| M6 Bulgu kaydı | UC-05, UC-14 | FR-10, FR-23, FR-28 | BR-13, BR-23 | NFR-09, NFR-10, NFR-15 | S8, S21–S21e | `teknisyen-islerim` | KT-2, KT-5 |
| M7 Onay isteme | UC-06 | FR-11, FR-25 | BR-10, BR-11 | NFR-05 | S5 | `ek-is-onayi` | D5 |
| M8 Kalem bazlı onay | UC-06 | FR-12, FR-13, FR-19 | BR-09, BR-10, BR-11, BR-22 | NFR-05, NFR-07, NFR-09 | S9, S9b | `ek-is-onayi` | KT-1, D3, D4 |
| M9 Atölye panosu | UC-04 | FR-08, FR-24, FR-31 | BR-12, BR-15 | NFR-10 | S1 | `is-emri-ve-pano` | — |
| M10 Teslim ve kapanış | UC-07, UC-09 | FR-14, FR-15, FR-18, FR-19 | BR-14, BR-16, BR-20, BR-21, BR-22 | NFR-07, NFR-08, NFR-16, NFR-17 | S6, S3, S13 | `teslim-ve-kapanis` | KT-3, D1, D2 |
| M11 Servis ve personel | UC-01 | FR-01, FR-02 | BR-16, BR-20 | NFR-03, NFR-04, NFR-06 | S17, S18, S18b, S18c | `giris-ve-personel` | — |
| S1 Durum sayfası | UC-13 | FR-29, FR-30 | BR-11, BR-26 | NFR-05, NFR-10, NFR-17 | S10, S22, S22b, S22c | — | — |
| S2 Tahsilat ve bakiye | UC-09 | FR-17 | BR-01, BR-17, BR-18 | NFR-07, NFR-08 | S13, S6 | — | KT-4 |
| S3 Randevu takvimi | UC-08 | FR-16 | BR-15, BR-19 | NFR-10 | S11 | — | — |
| S4 Sonraki bakım | UC-07 | FR-32 | BR-26 | — | S6, S3, S10 | `teslim-ve-kapanis` | — |
| S5 Yönetici panosu | UC-10 | FR-20 | BR-27 | NFR-08, NFR-10 | S12, S12m | — | — |

"—" olan özellik dosyası, use case kodlanınca çalışan uygulamadan yazılır ([doğrulama çerçevesi](../faz2/dogrulama-cercevesi.md), Bölüm 3.6).

## Tüm sistemi kapsayan gereksinimler

Belirli bir hikâyeye değil, bütün koda ya da ürüne uygulanan gereksinimler:

| Gereksinim | Nerede doğrulanır |
|---|---|
| NFR-01 McCabe ≤ 10 | CI (`xenon`, ESLint `complexity`), Faz 4 modül bazında ölçüm |
| NFR-02 Kapsama (arka uç ≥ %80, ön yüz ≥ %70) | CI (`pytest-cov`, Vitest) |
| NFR-03 Kod ve bağımlılık güvenliği | CI (`bandit`, `pip-audit`, `npm audit`); parola özetini denetleyen test |
| NFR-06 Genel hata mesajları | API testi: hata yanıtının şeması sabit |
| NFR-09 Kullanılabilirlik eşikleri | Kullanılabilirlik testi |
| NFR-10 Erişilebilirlik | axe-core ve sürücüde 360 px denetimi; gerçek telefonda deneme |
| NFR-13 Kurulum ve yayın | KK-5 yayın kapısı |
| NFR-14 Oturum, CSRF ve XSS | Çerez ve CSRF testleri; ESLint `react/no-danger`; XSS girdisiyle sürücü denetimi |
| NFR-15 Çevrimdışı kuyruk | Sürücüyle çevrimdışı senaryo; tekrar gönderim testi; TLA+ modeli (ADR-019) |
| NFR-16 Fatura doğruluğu ve test modu | UBL-TR şema doğrulama testi; bağdaştırıcı birim testi |
| NFR-17 TCKN ve VKN gizliliği | Şema testi, API yanıt testi, günlük taraması |
| FR-01 – FR-32 birlikte | `ortak-akislar` özellik dosyası (uçtan uca senaryo) |

## Kontrol

- Her Must hikâyesi (M1–M11) en az bir use case'e, bir FR'ye ve bir özellik dosyasına bağlı. Her Should hikâyesi (S1–S5) en az bir use case'e ve bir FR'ye bağlı.
- Her FR (FR-01–32) ve her BR (BR-01–27) en az bir hikâyeye bağlı.
- Her özellik dosyası en az bir hikâyede geçiyor. Faz 3'te üretilen test matrisinde her BR en az 1 teste bağlı olmalı.
- Ekran kodları: S1–S22 [tasarım özetindeki](../04-tasarim/tasarim-ozeti.md) detaylı ekranlar. Hikâye sütunundaki S1–S5 Should hikâyeleridir; ekran sütunundaki S kodları ekrandır.

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 24.11.2026 | İlk taslak |
| v0.2 | 25.11.2026 | Test sütunu Faz 2 test planındaki TC-01 – TC-62 ile dolduruldu; tüm sistemi kapsayan gereksinimlere NFR-09, NFR-10 ve uçtan uca senaryo eklendi |
| v0.3 | 25.11.2026 | Arayüz yığını FastAPI + React oldu: NFR-01–03 satırları ön yüzü kapsayacak biçimde güncellendi; NFR-14 ve TC-63 – TC-65 eklendi |
| v0.4 | 04.12.2026 | [Doğrulama çerçevesine](../faz2/dogrulama-cercevesi.md) göre: test sütunu yerine özellik dosyası ile karar tablosu ve değişmez sütunları geldi; tüm sistemi kapsayan gereksinimler TC numarası yerine test ve araçla eşlendi; test düzeyindeki matris Faz 3'te test işaretlerinden üretilecek |
| v0.5 | 06.12.2026 | Kapsam genişlemesi ([gereksinimler](gereksinimler.md), K9): Should hikâyeleri S1–S5 satır olarak eklendi; Must satırlarına UC-09 – UC-14, FR-16 – FR-32, BR-17 – BR-27, NFR-15 – NFR-17, KT-4, KT-5 ve yeni ekran kodları işlendi; P ve A ekran kodları tasarım özetindeki S kodlarına geçti |
