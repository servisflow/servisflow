# Site haritası

> Kaynak: FigJam süreç board'u · 3. Yapı (devam) (node 21:1251)

Yüzeyler ve ekranlar arasındaki ana geçişler. Ekran ayrıntıları için [ekran envanterine](ekran-envanteri.md) bakın.

```mermaid
flowchart TD
    SP["Servis paneli"]
    SP --> P1["Giriş"]
    SP --> P7["Atölye panosu (ana sayfa)"]
    SP --> P2["Genel arama"]
    SP --> P3["Araç kartı"]
    SP --> P4["Hızlı araç kaydı"]
    SP --> P5["Araç kabul formu"]
    SP --> P6["İş emri detayı"]
    SP --> P8["Teslim ve kapanış"]
    SP --> P9["Randevu takvimi"]
    SP --> P10["Yönetici panosu"]
    SP --> P11["Ayarlar"]

    AU["Atölye uygulaması"]
    AU --> A1["İşlerim"]
    AU --> A2["İş detayı"]
    AU --> A3["Bulgu ekle"]

    MS["Müşteri sayfası"]
    MS --> M1["Durum sayfası"]
    MS --> M2["Onay sayfası"]
    MS --> M3["Teslim özeti ve fatura"]
```
