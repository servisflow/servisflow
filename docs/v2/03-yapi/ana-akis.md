# Ana akış: araç kabulden teslime

> Kaynak: FigJam süreç board'u · Ana Akış: Araç Kabulden Teslime (node 19:1210)

Üç kulvar: müşteri, servis danışmanı ve teknisyen.

```mermaid
flowchart LR
    subgraph M["Müşteri"]
        m1["Randevu alır (opsiyonel)"] --> m2["Aracı getirir"]
        m3["Ek işleri onaylar / reddeder"]
        m4["Aracı teslim alır, öder"]
    end
    subgraph D["Servis danışmanı"]
        d1["Plaka ile ara"] --> d2{"Araç kayıtlı mı?"}
        d2 -->|Hayır| d3["Hızlı araç kaydı"]
        d3 --> d4["Araç kabul formu"]
        d2 -->|Evet| d4
        d4 -->|Kabul belgesi| d5["İş emri aç"]
        d6["Onay iste (SMS linki)"]
        d7["Servis fişi ve fatura"]
    end
    subgraph T["Teknisyen"]
        t1["Arıza tespiti"] --> t2{"Ek iş gerekli mi?"}
        t2 -->|Hayır| t3["İşçilik ve parça"]
        t3 --> t4["İşi hazır işaretle"]
    end
    m2 --> d1
    d5 --> t1
    t2 -->|Evet| d6
    d6 --> m3
    m3 -->|Onaylananlar| t3
    t4 --> d7
    d7 --> m4
```
