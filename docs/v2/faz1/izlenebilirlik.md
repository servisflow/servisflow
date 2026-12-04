# Faz 1 · İzlenebilirlik matrisi

> **Durum:** v0.4 · 04.12.2026 · test sütunu yerine özellik dosyası, karar tablosu ve değişmez sütunları geldi · ekip incelemesi bekliyor
>
> Zincir: kullanıcı hikâyesi → use case → fonksiyonel gereksinim → iş kuralı → kalite gereksinimi → ekran → özellik dosyası → test. Özellik dosyaları ve değişmezler [doğrulama çerçevesinde](../faz2/dogrulama-cercevesi.md), karar tabloları (KT) [gereksinimlerde](gereksinimler.md). Test düzeyindeki matrisi Faz 3'te test işaretlerinden (`@pytest.mark.req`) bir betik üretir. GitHub issue ve PR sütunları Faz 3'te doldurulacak.

## Hikâyeden teste

| Hikâye | UC | FR | BR | NFR | Ekran | Özellik dosyası | Karar tablosu ve değişmez |
|---|---|---|---|---|---|---|---|
| M1 Aracı bulmak | UC-02 | FR-03, FR-15 | BR-04, BR-05, BR-06 | NFR-11 | S2, S3 | `arac-bulma-ve-kayit` | — |
| M2 Hızlı araç kaydı | UC-02 | FR-04 | BR-04, BR-05, BR-06, BR-07 | NFR-12 | P4 | `arac-bulma-ve-kayit` | — |
| M3 Dijital kabul | UC-03 | FR-05 | BR-08, BR-15 | NFR-09, NFR-12 | S4 | `arac-kabulu` | — |
| M4 İş emri ve kalemler | UC-04 | FR-06, FR-07 | BR-01, BR-02, BR-03, BR-09, BR-12 | NFR-07, NFR-08 | S5 | `is-emri-ve-pano` | D1 |
| M5 Teknisyenin işleri | UC-05 | FR-09 | BR-12 | NFR-04, NFR-10 | S7, A2 | `teknisyen-islerim` | — |
| M6 Bulgu kaydı | UC-05 | FR-10 | BR-13 | NFR-09, NFR-10 | S8 | `teknisyen-islerim` | KT-2 |
| M7 Onay isteme | UC-06 | FR-11 | BR-10, BR-11 | NFR-05 | S5 | `ek-is-onayi` | D5 |
| M8 Kalem bazlı onay | UC-06 | FR-12, FR-13 | BR-09, BR-10, BR-11 | NFR-05, NFR-07, NFR-09 | S9 | `ek-is-onayi` | KT-1, D3, D4 |
| M9 Atölye panosu | UC-04 | FR-08 | BR-12, BR-15 | NFR-10 | S1 | `is-emri-ve-pano` | — |
| M10 Teslim ve kapanış | UC-07 | FR-14, FR-15 | BR-14, BR-16 | NFR-07, NFR-08 | S6, S3 | `teslim-ve-kapanis` | KT-3, D1, D2 |
| M11 Servis ve personel | UC-01 | FR-01, FR-02 | BR-16 | NFR-03, NFR-04, NFR-06 | P1, P11 | `giris-ve-personel` | — |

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
| FR-01 – FR-15 birlikte | `ortak-akislar` özellik dosyası (uçtan uca senaryo) |

## Kontrol

- Her Must hikâyesi (M1–M11) en az bir use case'e, bir FR'ye ve bir özellik dosyasına bağlı.
- Her FR (FR-01–15) ve her BR (BR-01–16) en az bir hikâyeye bağlı.
- Her özellik dosyası en az bir hikâyede geçiyor. Faz 3'te üretilen test matrisinde her BR en az 1 teste bağlı olmalı.
- Ekran kodları: S1–S10 [tasarım özetindeki](../04-tasarim/tasarim-ozeti.md) detaylı ekranlar; P ve A kodları [ekran envanterinden](../03-yapi/ekran-envanteri.md).

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 24.11.2026 | İlk taslak |
| v0.2 | 25.11.2026 | Test sütunu Faz 2 test planındaki TC-01 – TC-62 ile dolduruldu; tüm sistemi kapsayan gereksinimlere NFR-09, NFR-10 ve uçtan uca senaryo eklendi |
| v0.3 | 25.11.2026 | Arayüz yığını FastAPI + React oldu: NFR-01–03 satırları ön yüzü kapsayacak biçimde güncellendi; NFR-14 ve TC-63 – TC-65 eklendi |
| v0.4 | 04.12.2026 | [Doğrulama çerçevesine](../faz2/dogrulama-cercevesi.md) göre: test sütunu yerine özellik dosyası ile karar tablosu ve değişmez sütunları geldi; tüm sistemi kapsayan gereksinimler TC numarası yerine test ve araçla eşlendi; test düzeyindeki matris Faz 3'te test işaretlerinden üretilecek |
