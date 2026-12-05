# Ekran envanteri

> Kaynak: FigJam süreç board'u · 3. Yapı (devam) (node 21:1251)

Üç yüzey: servis paneli (masaüstü web), atölye uygulaması (telefon/tablet, mobil web) ve müşteri sayfası (giriş gerektirmeyen link). Her ekran [MVP hikâyelerine](../02-tanimlama/kullanici-hikayeleri.md) bağlı.

| No | Yüzey | Ekran | Rol | Cihaz | Hikâyeler | Öncelik |
|---|---|---|---|---|---|---|
| P1 | Servis paneli | Giriş | Tüm personel | Masaüstü | — | Must |
| P2 | Servis paneli | Genel arama (Ctrl+K) | Danışman | Masaüstü | M1 | Must |
| P3 | Servis paneli | Araç kartı (geçmiş, sahip, plakalar) | Danışman | Masaüstü | M1, S4 | Must |
| P4 | Servis paneli | Hızlı araç kaydı (+ ruhsat okuma) | Danışman | Masaüstü | M2, C1 | Must |
| P5 | Servis paneli | Araç kabul formu | Danışman | Masaüstü + tablet | M3 | Must |
| P6 | Servis paneli | İş emri detayı (kalemler, bulgular, onay iste) | Danışman | Masaüstü | M4, M7, C2 | Must |
| P7 | Servis paneli | Atölye panosu | Danışman, servis sahibi | Masaüstü + TV | M9 | Must |
| P8 | Servis paneli | Teslim ve kapanış (fiş, fatura, tahsilat, sonraki bakım) | Danışman | Masaüstü | M10, S2, S4 | Must |
| P9 | Servis paneli | Randevu takvimi | Danışman | Masaüstü | S3 | Should |
| P10 | Servis paneli | Yönetici panosu (günün özeti) | Servis sahibi | Telefon + masaüstü | S5 | Should |
| P11 | Servis paneli | Ayarlar (servis, personel, fiyat, şablon, muhasebeci) | Servis sahibi | Masaüstü | M11, C4 | Must |
| P12 | Servis paneli | Yeni servis kaydı (kurulum sihirbazı) | Servis sahibi | Masaüstü | M11 | Must |
| A1 | Atölye uygulaması | İşlerim | Teknisyen | Telefon / tablet | M5 | Must |
| A2 | Atölye uygulaması | İş detayı (kalemler, süre başlat/duraklat) | Teknisyen | Telefon / tablet | M5 | Must |
| A3 | Atölye uygulaması | Bulgu ekle (renk, fotoğraf, not) | Teknisyen | Telefon / tablet | M6 | Must |
| M1 | Müşteri sayfası | Durum sayfası | Araç sahibi | Telefon | S1 | Should |
| M2 | Müşteri sayfası | Onay sayfası | Araç sahibi | Telefon | M8 | Must |
| M3 | Müşteri sayfası | Teslim özeti ve fatura | Araç sahibi | Telefon | M10 | Should |

Not: Bu tablodaki M1–M3 müşteri sayfası ekran numaralarıdır; hikâye numaralarıyla (M1–M11) karıştırılmamalı.
