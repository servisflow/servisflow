# Ek akışlar

> **Durum:** v0.2 · 06.12.2026 · kurulum akışından "WhatsApp numarasını bağla" adımı çıktı; mesaj adımları K2'ye göre yazıldı
>
> Kaynak: FigJam süreç board'u · 3. Yapı (devam) (node 21:1251)

Ana akışı tamamlayan üç akış. Ana akış için [ana-akis.md](ana-akis.md).

## Müşteri onayı: Elif, telefon

Ek iş onayının müşteri tarafı. Giriş yok, uygulama yok; WhatsApp'tan gelen link.

```mermaid
flowchart TD
    a1["WhatsApp'tan link gelir"] --> a2["Link açılır (giriş yok)"]
    a2 --> a3["Şikâyetim ve fotoğraflı bulgular"]
    a3 --> a4["Her kalem: Onayla / Şimdilik değil"]
    a4 --> a5{"Sorusu var mı?"}
    a5 -->|Evet| a6["Servisi ara ya da mesaj at"]
    a6 --> a4
    a5 -->|Hayır| a7["Özet: onaylanan toplam"]
    a7 --> a8["Ad ve imza"]
    a8 --> a9["Gönder"]
    a9 --> a10["Teşekkürler ve durum sayfası"]
```

## Randevu: Murat, masaüstü

Telefonla ya da WhatsApp'tan gelen randevu talebinin takvime girişi.

```mermaid
flowchart TD
    r1["Müşteri arar ya da WhatsApp yazar"] --> r2["Plaka ile ara"]
    r2 --> r3{"Araç kayıtlı mı?"}
    r3 -->|Evet| r4["Takvimde boş saat seç"]
    r3 -->|Hayır| r5["Hızlı araç kaydı"]
    r5 --> r4
    r4 --> r6["Talep notu"]
    r6 --> r7["Kaydet; onay mesajı metni WhatsApp'ta açılır"]
    r7 --> r8["Randevu günü: Geldi"]
    r8 --> r9["Kabul formu randevudan dolu açılır"]
```

Not: Board'da "Geldi" tırnak içinde yazılı; Mermaid sözdizimi gereği tırnaksız yazıldı. Sistem mesaj göndermez. Metni danışman WhatsApp düğmesiyle ya da "Metni kopyala" ile kendisi gönderir ([gereksinimler](../faz1/gereksinimler.md), K2). Tasarım: S11 Randevular.

## Yeni servis kaydı: Kemal, masaüstü

Kurulum sihirbazı ve yan panelde ilerleme listesi. Bu akış board taslağıdır. Figma'da ekranı olmadığı için kapsam dışıdır: ilk yönetici kurulum betiğiyle açılır (K1), servis ve fatura bilgileri Ayarlar'dadır (S17).

```mermaid
flowchart TD
    k1["Hesap oluştur (ad, telefon, e-posta)"] --> k2["Servis bilgileri (ünvan, VKN, adres)"]
    k2 --> k3["Varsayılanlar (saat ücreti, KDV, iş emri no)"]
    k3 --> k4{"e-Fatura şimdi bağlansın mı?"}
    k4 -->|Evet| k5["Personel davet et (rol)"]
    k4 -->|Hayır| k6["Sonra hatırlat (listede kalır)"]
    k6 --> k5
    k5 --> k8["İlk aracı kabul et (rehberli)"]
    k8 --> k9["Kurulum listesi tamam"]
```

"WhatsApp numarasını bağla" adımı çıktı. Uygulama WhatsApp'a bağlanmaz; mesajı danışman kendi telefonundan gönderir (K2).

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 24.11.2026 | Board'daki üç akışın metne aktarılması |
| v0.2 | 06.12.2026 | Proje sorumlusunun kararına göre ([gereksinimler](../faz1/gereksinimler.md), K2 ve K9): kurulum akışından "WhatsApp numarasını bağla" çıktı; kurulum sihirbazının kapsam dışı olduğu yazıldı; randevu akışında onay mesajı adımı K2'ye göre yazıldı |
