# Faz 1 · İzlenebilirlik matrisi

> **Durum:** v0.1 taslak · 24.11.2026 · ekip incelemesi bekliyor
>
> Zincir: kullanıcı hikâyesi → use case → fonksiyonel gereksinim → iş kuralı → kalite gereksinimi → ekran → test. Test sütunu Faz 2'de test planıyla, GitHub issue ve PR sütunları Faz 3'te doldurulacak.

## Hikâyeden teste

| Hikâye | UC | FR | BR | NFR | Ekran | Test (Faz 2) |
|---|---|---|---|---|---|---|
| M1 Aracı bulmak | UC-02 | FR-03, FR-15 | BR-04, BR-05, BR-06 | NFR-11 | S2, S3 | — |
| M2 Hızlı araç kaydı | UC-02 | FR-04 | BR-04, BR-05, BR-06, BR-07 | NFR-12 | P4 | — |
| M3 Dijital kabul | UC-03 | FR-05 | BR-08, BR-15 | NFR-09, NFR-12 | S4 | — |
| M4 İş emri ve kalemler | UC-04 | FR-06, FR-07 | BR-01, BR-02, BR-03, BR-09, BR-12 | NFR-07, NFR-08 | S5 | — |
| M5 Teknisyenin işleri | UC-05 | FR-09 | BR-12 | NFR-04, NFR-10 | S7, A2 | — |
| M6 Bulgu kaydı | UC-05 | FR-10 | BR-13 | NFR-09, NFR-10 | S8 | — |
| M7 Onay isteme | UC-06 | FR-11 | BR-10, BR-11 | NFR-05 | S5 | — |
| M8 Kalem bazlı onay | UC-06 | FR-12, FR-13 | BR-09, BR-10, BR-11 | NFR-05, NFR-07, NFR-09 | S9 | — |
| M9 Atölye panosu | UC-04 | FR-08 | BR-12, BR-15 | NFR-10 | S1 | — |
| M10 Teslim ve kapanış | UC-07 | FR-14, FR-15 | BR-14, BR-16 | NFR-07, NFR-08 | S6, S3 | — |
| M11 Servis ve personel | UC-01 | FR-01, FR-02 | BR-16 | NFR-03, NFR-04, NFR-06 | P1, P11 | — |

## Tüm sistemi kapsayan gereksinimler

Belirli bir hikâyeye değil, bütün koda uygulanan gereksinimler:

| NFR | Nerede doğrulanır |
|---|---|
| NFR-01 McCabe ≤ 10 | CI (`xenon`), Faz 4 modül bazında ölçüm |
| NFR-02 Kapsama ≥ %80 | CI (`pytest-cov`) |
| NFR-03 Bağımlılık ve kod güvenliği | CI (`bandit`, `pip-audit`) |
| NFR-06 Genel hata mesajları | Hata senaryosu testi, Streamlit ayarı |
| NFR-13 Kurulum ve yayın | Faz 4 devreye alma kaydı |

## Kontrol

- Her Must hikâyesi (M1–M11) en az bir use case'e ve bir FR'ye bağlı.
- Her FR (FR-01–15) en az bir hikâyeye bağlı.
- Her BR (BR-01–16) en az bir hikâyeye bağlı.
- Ekran kodları: S1–S10 [tasarım özetindeki](../04-tasarim/tasarim-ozeti.md) detaylı ekranlar; P ve A kodları [ekran envanterinden](../03-yapi/ekran-envanteri.md).

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 24.11.2026 | İlk taslak |
