# Biçimsel doğrulama: iş emri ve ek iş onayı

> **Durum:** v0.1 · 05.12.2026 · tasarım düzeyinde model; UC-04 ve UC-06 kodlanınca koda bağlanır
>
> Bu klasör, iş emri durumlarının ve ek iş onayının TLA+ modelini tutar ([doğrulama çerçevesi](../../faz2/dogrulama-cercevesi.md#37-biçimsel-doğrulama-hedefi), Bölüm 3.7). TLC model denetleyicisi her olay sırasını dener ve D1 – D5 kurallarını denetler. Statechart bu modelden pstack'in `/statechart` becerisiyle üretilir.

## Kapsam

- 1 iş emri, 1 ek iş kalemi ve aynı kaleme karar verebilen 2 kanal: müşteri linki ve danışmanın telefonla girdiği karar.
- Modelde fiyat, fotoğraf ve kişi bilgisi yok.
- Kaynaklar: BR-09 – BR-14, KT-1, ADR-010, ADR-013, [iş emri durumları](../../03-yapi/is-emri-durumlari.md).

## Dosyalar

| Dosya | İçerik |
|---|---|
| `IsEmri.tla` | Model ve D1 – D5 kuralları |
| `tasarim.cfg` | ADR-013'teki tasarım: tek koşullu güncelleme (`Atomic = TRUE`) |
| `saf-yontem.cfg` | Saf yöntem: önce oku, sonra yaz (`Atomic = FALSE`). Denetimin hatayı yakaladığını gösterir. |
| `view.mjs` | Statechart etiketleri: danışmanın ve araç sahibinin gördüğü durumlar ve eylemler |

## Sonuç (05.12.2026)

| Yapılandırma | Denetlenen | Sonuç |
|---|---|---|
| `tasarim.cfg` | 48 durum, 89 adım | D1 – D5 tutar; kilitlenme yok |
| `saf-yontem.cfg` | 69 durum, 112 adım | D3 ve D4 kalır; D1, D2, D5 tutar |

**D4 kalır.** En kısa yol 7 adımdır:

0. Açık
1. danışman teknisyen atar: Teşhis
2. teknisyen ek iş önerir: Teşhis
3. danışman onay ister: Onay bekliyor: karar bekleniyor
4. karar seçiliyor: Onay bekliyor: karar bekleniyor
5. karar seçiliyor: Onay bekliyor: karar bekleniyor
6. araç sahibi linkte Onayla der: Onay bekliyor: kalem onaylandı
7. danışman telefondaki kararı girer: Onayla: Onay bekliyor: kalem onaylandı

**D3 kalır.** En kısa yol 7 adımdır:

0. Açık
1. danışman teknisyen atar: Teşhis
2. teknisyen ek iş önerir: Teşhis
3. danışman onay ister: Onay bekliyor: karar bekleniyor
4. karar seçiliyor: Onay bekliyor: karar bekleniyor
5. karar seçiliyor: Onay bekliyor: karar bekleniyor
6. danışman telefondaki kararı girer: Onayla: Onay bekliyor: kalem onaylandı
7. araç sahibi linkte Şimdilik değil der: Onay bekliyor: kalem şimdilik değil

## Statechart (tasarım)

Bu çizim modelden üretildi. Elle düzenleme; model değişince yeniden üret.

```mermaid
stateDiagram-v2
  state "Legend" as legend {
    lg0: Kabul ve teşhis
    lg1: Müşteri onayı
    lg2: Atölye
    lg3: Kapandı
  }
  class lg0 blue
  class lg1 orange
  class lg2 teal
  class lg3 tan
  s0: Açık
  s1: İptal
  s2: Teşhis
  s3: İşlemde
  s4: Parça bekliyor
  s5: Teslime hazır
  s6: Teslim edildi
  s7: Onay bekliyor: karar bekleniyor
  s8: Onay bekliyor: kalem onaylandı
  s9: Onay bekliyor: kalem şimdilik değil
  [*] --> s0
  s0 --> s1: müşteri vazgeçer
  s0 --> s2: danışman teknisyen atar
  s0 --> s3: danışman: teşhis gerekmiyor
  s2 --> s1: müşteri vazgeçer
  s2 --> s3: teknisyen: ek iş yok
  s3 --> s4: parça yok
  s3 --> s5: teknisyen: işler bitti
  s4 --> s3: parça geldi
  s5 --> s6: danışman kapatır [önerilen kalem yok]
  s2 --> s7: danışman onay ister
  s3 --> s7: danışman onay ister
  s7 --> s1: danışman iptal eder [onaylı kalem yok]
  s7 --> s8: danışman telefondaki kararı girer: Onayla or araç sahibi linkte Onayla der
  s7 --> s9: danışman telefondaki kararı girer: Şimdilik değil or araç sahibi linkte Şimdilik değil der
  s8 --> s3: kalemler yanıtlandı [en az 1 onay]
  s9 --> s1: danışman iptal eder [onaylı kalem yok]
  class s0 blue
  class s1 tan
  class s2 blue
  class s3 teal
  class s4 teal
  class s5 teal
  class s6 tan
  class s7 orange
  class s8 orange
  class s9 orange
  classDef blue fill:#dbeafe,stroke:#1d4ed8,color:#111
  classDef orange fill:#ffedd5,stroke:#c2410c,color:#111
  classDef teal fill:#ccfbf1,stroke:#0f766e,color:#111
  classDef tan fill:#f5f0e6,stroke:#8a6d3b,color:#111
```

## Yeniden çalıştırma

Gerekenler: Node.js 22.18 ya da üstü, Java ve TLC (`tla2tools.jar` v1.7.4). Bu klasörde, yeni bir çıktı klasörüyle çalıştır:

```bash
TLA2TOOLS=<tla2tools.jar yolu> JAVA=<java yolu> node --disable-warning=ExperimentalWarning <pstack>/skills/statechart/scripts/statechart.ts IsEmri.tla --config tasarim.cfg --view view.mjs --out <yeni klasör>
```

Çıktı klasörünü commit etme.

## Koda bağlama

UC-04 ve UC-06 kodlanınca `/pstack:create-formal-verification-skill` modeli koddaki fonksiyonlara bağlar. Her hata yolu gerçek kodda test olarak yeniden üretilir.

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 05.12.2026 | İlk sürüm: tasarım düzeyinde model, 2 yapılandırma, statechart görünümü, sonuçlar |
