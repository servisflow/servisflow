# Site haritası

> **Durum:** v0.2 · 06.12.2026 · Figma'daki yeni ekranlar eklendi; kurulum sihirbazı çıktı
>
> Kaynak: FigJam süreç board'u · 3. Yapı (devam) (node 21:1251) · Figma tasarım dosyası, "Prototip ve ekranlar" sayfası

Yüzeyler ve ekranlar arasındaki ana geçişler. Ekran ayrıntıları için [ekran envanterine](ekran-envanteri.md) bakın. Köşeli parantezdeki kod Figma ekranıdır.

```mermaid
flowchart TD
    SP["Servis paneli"]
    SP --> P1["Giriş [S18, S18b]"]
    P1 --> P17["Parola değiştir [S18c]"]
    SP --> P7["Atölye panosu, ana sayfa [S1]"]
    P7 --> P7t["TV modu [S1]"]
    SP --> P2["Genel arama [S2]"]
    SP --> P3["Araç kartı [S3]"]
    SP --> P4["Hızlı araç kaydı [S19]"]
    SP --> P5["Araç kabul formu [S4]"]
    SP --> P6["İş emri detayı [S5]"]
    SP --> P8["Teslim ve kapanış [S6]"]
    SP --> P13["Fatura ve tahsilat [S13]"]
    SP --> P9["Randevular [S11]"]
    P9 --> P5
    SP --> P10["Raporlar [S12, S12m]"]
    SP --> P14["İş emirleri [S14]"]
    SP --> P15["Araçlar [S15]"]
    SP --> P16["Müşteriler [S16]"]
    P16 --> P16b["Müşteri kartı [S16b]"]
    SP --> P11["Ayarlar [S17]"]
    SP --> P18["Bildirim listesi, tasarım bekliyor"]

    AU["Atölye uygulaması"]
    AU --> A1["İşlerim [S7]"]
    AU --> A2["İş detayı [S20]"]
    AU --> A3["Bulgu ekle [S8]"]
    AU --> A4["Çevrimdışı durumları [S21 – S21e]"]

    MS["Müşteri sayfası"]
    MS --> M1["Durum sayfası [S10]"]
    MS --> M2["Onay sayfası ve imza [S9, S9b]"]
    MS --> M3["Teslim özeti ve fatura [S22, S22b, S22c]"]
```

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 24.11.2026 | Board'daki site haritasının metne aktarılması |
| v0.2 | 06.12.2026 | Figma'daki yeni ekranlar eklendi: parola değiştir, TV modu, fatura ve tahsilat, listeler, müşteri kartı, bildirim listesi, çevrimdışı durumları. Ekranlara Figma kodları yazıldı. Kurulum sihirbazı yoktu; haritada da yok ([gereksinimler](../faz1/gereksinimler.md), K9). |
