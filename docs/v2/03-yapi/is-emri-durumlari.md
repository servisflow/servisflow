# İş emri durumları

> Kaynak: FigJam süreç board'u · İş Emri Durumları (node 19:1209)

İş emrinin yaşam döngüsü. Küçük, sabit bir durum seti; ayrıntılar yeni durum yerine etiketle verilir. Kod ve token karşılıkları: [envanter-ve-kapsam.md](../06-tasarim-sistemi/envanter-ve-kapsam.md#durum-değerleri-token-ve-kodda).

```mermaid
stateDiagram-v2
    state "Açık" as acik
    state "Teşhis" as teshis
    state "Onay bekliyor" as onay_bekliyor
    state "İşlemde" as islemde
    state "Parça bekliyor" as parca_bekliyor
    state "Teslime hazır" as teslime_hazir
    state "Teslim edildi" as teslim_edildi
    state "İptal (araç iade)" as iptal

    [*] --> acik : kabul sonrası
    acik --> teshis : teknisyen atandı
    acik --> islemde : periyodik bakım
    teshis --> islemde : ek iş yok
    teshis --> onay_bekliyor : ek iş bulundu
    onay_bekliyor --> islemde : müşteri yanıtladı
    onay_bekliyor --> teshis : onay isteği geri çekildi
    islemde --> onay_bekliyor : yeni ek iş
    islemde --> parca_bekliyor : parça yok
    parca_bekliyor --> islemde : parça geldi
    islemde --> teslime_hazir : işler bitti
    teslime_hazir --> teslim_edildi : fiş ve fatura
    teslim_edildi --> [*]
    acik --> iptal : müşteri vazgeçti
    teshis --> iptal : müşteri vazgeçti
    onay_bekliyor --> iptal : tümü reddedildi
    iptal --> [*]
```

## Geçişler

| Kaynak | Hedef | Koşul |
|---|---|---|
| (başlangıç) | Açık | kabul sonrası |
| Açık | Teşhis | teknisyen atandı |
| Açık | İşlemde | periyodik bakım |
| Teşhis | İşlemde | ek iş yok |
| Teşhis | Onay bekliyor | ek iş bulundu |
| Onay bekliyor | İşlemde | müşteri yanıtladı |
| Onay bekliyor | Teşhis | onay isteği geri çekildi (UC-06 7a, 2c) |
| İşlemde | Onay bekliyor | yeni ek iş |
| İşlemde | Parça bekliyor | parça yok |
| Parça bekliyor | İşlemde | parça geldi |
| İşlemde | Teslime hazır | işler bitti |
| Teslime hazır | Teslim edildi | fiş ve fatura |
| Teslim edildi | (bitiş) | — |
| Açık | İptal (araç iade) | müşteri vazgeçti |
| Teşhis | İptal (araç iade) | müşteri vazgeçti |
| Onay bekliyor | İptal (araç iade) | tümü reddedildi |
| İptal (araç iade) | (bitiş) | — |

Tablodaki her satır izin verilen bir geçiştir; tabloda olmayan geçişler yasaktır. Onay bekliyor → Teşhis geçişi board'da yoktur; UC-06'da koda eklendi (07.12.2026, [gereksinimler](../faz1/gereksinimler.md) BR-12).
