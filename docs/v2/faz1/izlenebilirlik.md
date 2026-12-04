# Faz 1 · İzlenebilirlik matrisi

> **Durum:** v0.2 · 25.11.2026 · test sütunu Faz 2 test planıyla dolduruldu · ekip incelemesi bekliyor
>
> Zincir: kullanıcı hikâyesi → use case → fonksiyonel gereksinim → iş kuralı → kalite gereksinimi → ekran → test. Test senaryoları [test planında](../faz2/test-plani.md); GitHub issue ve PR sütunları Faz 3'te doldurulacak.

## Hikâyeden teste

| Hikâye | UC | FR | BR | NFR | Ekran | Test |
|---|---|---|---|---|---|---|
| M1 Aracı bulmak | UC-02 | FR-03, FR-15 | BR-04, BR-05, BR-06 | NFR-11 | S2, S3 | TC-10, TC-16, TC-17, TC-18, TC-19 |
| M2 Hızlı araç kaydı | UC-02 | FR-04 | BR-04, BR-05, BR-06, BR-07 | NFR-12 | P4 | TC-11 – TC-15, TC-20 |
| M3 Dijital kabul | UC-03 | FR-05 | BR-08, BR-15 | NFR-09, NFR-12 | S4 | TC-21 – TC-27 |
| M4 İş emri ve kalemler | UC-04 | FR-06, FR-07 | BR-01, BR-02, BR-03, BR-09, BR-12 | NFR-07, NFR-08 | S5 | TC-28 – TC-35, TC-38, TC-39 |
| M5 Teknisyenin işleri | UC-05 | FR-09 | BR-12 | NFR-04, NFR-10 | S7, A2 | TC-40, TC-41, TC-44 |
| M6 Bulgu kaydı | UC-05 | FR-10 | BR-13 | NFR-09, NFR-10 | S8 | TC-42, TC-43 |
| M7 Onay isteme | UC-06 | FR-11 | BR-10, BR-11 | NFR-05 | S5 | TC-45, TC-46 |
| M8 Kalem bazlı onay | UC-06 | FR-12, FR-13 | BR-09, BR-10, BR-11 | NFR-05, NFR-07, NFR-09 | S9 | TC-47 – TC-54 |
| M9 Atölye panosu | UC-04 | FR-08 | BR-12, BR-15 | NFR-10 | S1 | TC-36, TC-37 |
| M10 Teslim ve kapanış | UC-07 | FR-14, FR-15 | BR-14, BR-16 | NFR-07, NFR-08 | S6, S3 | TC-55 – TC-58 |
| M11 Servis ve personel | UC-01 | FR-01, FR-02 | BR-16 | NFR-03, NFR-04, NFR-06 | P1, P11 | TC-01 – TC-09 |

## Tüm sistemi kapsayan gereksinimler

Belirli bir hikâyeye değil, bütün koda ya da ürüne uygulanan gereksinimler:

| Gereksinim | Nerede doğrulanır |
|---|---|
| NFR-01 McCabe ≤ 10 | CI (`xenon`), Faz 4 modül bazında ölçüm |
| NFR-02 Kapsama ≥ %80 | CI (`pytest-cov`) |
| NFR-03 Kod ve bağımlılık güvenliği | CI (`bandit`, `pip-audit`), TC-03 |
| NFR-06 Genel hata mesajları | TC-59 |
| NFR-09 Kullanılabilirlik eşikleri | TC-61 (kullanılabilirlik testi) |
| NFR-10 Erişilebilirlik | TC-44, TC-54, TC-62 |
| NFR-13 Kurulum ve yayın | KK-5 yayın kapısı |
| FR-01 – FR-15 birlikte | TC-60 (uçtan uca senaryo) |

## Kontrol

- Her Must hikâyesi (M1–M11) en az bir use case'e, bir FR'ye ve bir test senaryosuna bağlı.
- Her FR (FR-01–15) ve her BR (BR-01–16) en az bir hikâyeye bağlı.
- Test planındaki 62 senaryonun her biri bu matriste geçiyor.
- Ekran kodları: S1–S10 [tasarım özetindeki](../04-tasarim/tasarim-ozeti.md) detaylı ekranlar; P ve A kodları [ekran envanterinden](../03-yapi/ekran-envanteri.md).

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 24.11.2026 | İlk taslak |
| v0.2 | 25.11.2026 | Test sütunu Faz 2 test planındaki TC-01 – TC-62 ile dolduruldu; tüm sistemi kapsayan gereksinimlere NFR-09, NFR-10 ve uçtan uca senaryo eklendi |
