# Ekran envanteri

> **Durum:** v0.2 · 06.12.2026 · Figma ekran kodları (S1–S22) eklendi; yeni ekranlar listelendi
>
> Kaynak: FigJam süreç board'u · 3. Yapı (devam) (node 21:1251) · Figma tasarım dosyası, "Prototip ve ekranlar" sayfası

Üç yüzey: servis paneli (masaüstü web), atölye uygulaması (telefon/tablet, mobil web) ve müşteri sayfası (giriş gerektirmeyen link). Her ekran [MVP hikâyelerine](../02-tanimlama/kullanici-hikayeleri.md) bağlı.

"Tasarım" sütunu Figma'daki detaylı ekranın kodudur ([tasarım özeti](../04-tasarim/tasarim-ozeti.md)). Kodu olan her ekran tasarlandı ve kapsamdadır ([gereksinimler](../faz1/gereksinimler.md), K9). Öncelik sütunu board'daki önceliktir.

| No | Yüzey | Ekran | Rol | Cihaz | Hikâyeler | Öncelik | Tasarım |
|---|---|---|---|---|---|---|---|
| P1 | Servis paneli | Giriş, CAPTCHA | Tüm personel | Masaüstü | — | Must | S18, S18b |
| P2 | Servis paneli | Genel arama (Ctrl+K) | Danışman | Masaüstü | M1 | Must | S2 |
| P3 | Servis paneli | Araç kartı (geçmiş, sahip, plakalar, km, sonraki bakım) | Danışman | Masaüstü | M1, S4, C3 | Must | S3 |
| P4 | Servis paneli | Hızlı araç kaydı | Danışman | Masaüstü | M2 | Must | S19 |
| P5 | Servis paneli | Araç kabul formu | Danışman | Masaüstü + tablet | M3 | Must | S4 |
| P6 | Servis paneli | İş emri detayı (adımlar, sekmeler, kalemler, paketler, bulgular, onay iste) | Danışman | Masaüstü | M4, M7 | Must | S5 |
| P7 | Servis paneli | Atölye panosu (süzgeç, TV modu) | Danışman, servis sahibi | Masaüstü + TV | M9 | Must | S1 |
| P8 | Servis paneli | Teslim ve kapanış (fiş, imza, sonraki bakım) | Danışman | Masaüstü | M10, S4 | Must | S6 |
| P9 | Servis paneli | Randevu takvimi (gün, hafta, yeni randevu) | Danışman | Masaüstü | S3 | Should | S11 |
| P10 | Servis paneli | Raporlar ve yönetici panosu | Servis sahibi | Telefon + masaüstü | S5 | Should | S12, S12m |
| P11 | Servis paneli | Ayarlar (servis ve fatura, personel, paketler ve kontrol maddeleri) | Servis sahibi | Masaüstü | M11 | Must | S17 |
| P12 | Servis paneli | Yeni servis kaydı (kurulum sihirbazı) | Servis sahibi | Masaüstü | M11 | Must | Yok: kapsam dışı (K1) |
| P13 | Servis paneli | Fatura ve tahsilat (fatura detayı, tahsilat al) | Danışman | Masaüstü | M10, S2 | Must | S13 |
| P14 | Servis paneli | İş emirleri listesi | Danışman | Masaüstü | M1 | — | S14 |
| P15 | Servis paneli | Araçlar listesi | Danışman | Masaüstü | M1 | — | S15 |
| P16 | Servis paneli | Müşteriler listesi ve müşteri kartı | Danışman | Masaüstü | M1, S2 | — | S16, S16b |
| P17 | Servis paneli | Parola değiştir | Tüm personel | Masaüstü + telefon | M11 | — | S18c |
| P18 | Servis paneli | Bildirim listesi (üst çubuktaki zil) | Danışman, servis sahibi | Masaüstü | M7, S3 | — | Yalnız ikon; tasarım bekliyor |
| A1 | Atölye uygulaması | İşlerim (bugün / tümü, ilerleme) | Teknisyen | Telefon / tablet | M5 | Must | S7 |
| A2 | Atölye uygulaması | İş detayı (kalemler, süre başlat/duraklat) | Teknisyen | Telefon / tablet | M5 | Must | S20 |
| A3 | Atölye uygulaması | Bulgu ekle (kontrol maddesi, renk, fotoğraf, not) | Teknisyen | Telefon / tablet | M6 | Must | S8 |
| A4 | Atölye uygulaması | Çevrimdışı durumları (gösterge, bekleyen ve reddedilen öğeler) | Teknisyen | Telefon / tablet | M5, M6 | — | S21 – S21e |
| M1 | Müşteri sayfası | Durum sayfası | Araç sahibi | Telefon | S1 | Should | S10 |
| M2 | Müşteri sayfası | Onay sayfası ve imza | Araç sahibi | Telefon | M8 | Must | S9, S9b |
| M3 | Müşteri sayfası | Teslim özeti ve fatura | Araç sahibi | Telefon | M10, S1 | Should | S22, S22b, S22c |

Not: Bu tablodaki M1–M3 müşteri sayfası ekran numaralarıdır; hikâye numaralarıyla (M1–M11) karıştırılmamalı. Hikâyeler sütunundaki S1–S5 Should hikâyeleridir; Tasarım sütunundaki S kodları ekrandır. P13–P18 ve A4 board'da yoktu; Figma'daki yeni ekranlardan eklendi.

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 24.11.2026 | Board'daki 18 ekranın metne aktarılması |
| v0.2 | 06.12.2026 | Tasarım sütunu eklendi (S1–S22). Figma'daki yeni ekranlar P13–P18 ve A4 olarak eklendi. Kurulum sihirbazının Figma ekranı yok; kapsam dışı (K9). Ruhsat okuma (C1), sigorta dosyası (C2) ve muhasebeci ayarı (C4) kapsam dışı olduğu için P4, P6 ve P11 satırlarından çıktı. |
