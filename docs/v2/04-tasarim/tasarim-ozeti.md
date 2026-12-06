# Tasarım özeti

> **Durum:** v0.2 · 06.12.2026 · S11–S22 ekranları eklendi; tasarımı olmayanlar listesi güncellendi
>
> Kaynak: FigJam süreç board'u · 4. Tasarım (node 37:2835) · Figma tasarım dosyası, "Prototip ve ekranlar" sayfası

Tasarım sistemi, 12 kaba taslak, 22 detaylı ekran ve tıklanabilir prototip ayrı bir Figma Design dosyasında: https://www.figma.com/design/kZ6F2vbq4dkTqJMqDK90CM

Ekran görselleri, Aşama 4'te ServisFlow DS kütüphanesiyle yeniden kurulan v0.1 ekranlarıdır; ilk sürüm tasarım dosyasında "_Arşiv · v0 ekranlar" sayfasında duruyor.

## Tasarım sistemi

ServisFlow DS kütüphanesi (ayrı dosya), v0.1: https://www.figma.com/design/BdpNT5gP7u1E4O9a1sg0qn

- Token'lar: 40 temel renk (yayınlanmaz), 91 anlamsal renk (durum, onay ve bulgu renkleri dahil), boşluk, boyut, köşe, kenar, katman sırası, saydamlık, hareket, kırılım ve ızgara
- 12 yazı stili (Inter; mobilde gövde 16 px), 3 efekt, 3 ızgara stili
- Bileşenler (Atomic Design): 53 ikon (Lucide), 9 atom, 13 molekül, 23 organizma (12'si ürün deseni), 3 şablon; her birinin yanında belge paneli
- Durum rozetlerinin değerleri durum diyagramıyla birebir aynı
- Tema: açık. Koyu tema kapsam dışı

## Prototip akışları

- **Danışman:** Atölye panosu → Genel arama → Araç kartı / Kabul formu → İş emri (Bulgular ↔ Kalemler sekmeleri; Onay iste → bildirim) → Teslim ve kapanış (İmza al → imza penceresi)
- **Teknisyen:** İşlerim → İş detayı (sayaç) → Bulgu ekle → Kaydet; çevrimdışı durumları (S21 – S21e)
- **Müşteri:** WhatsApp linki → Onay sayfası → İmza (alt sayfa) → Durum sayfası → Teslim özeti ve fatura

Figma'da "Prototip ve ekranlar" sayfası, Sunum (Present) modunda üç akış başlangıcı.

## Kararlar ve sınırlar

- Plaka her ekranda ilk okunan bilgi; Türk plakası bileşeni, aramada boşluklu/boşluksuz yazım aynı
- Müşteri tarafında uygulama yok: giriş gerektirmeyen, WhatsApp'tan açılan mobil sayfa
- Kapanış, kontrol listesi tamamlanmadan yapılamaz
- Fotoğraflar yer tutucu; isim, plaka ve tutarlar örnek veri
- Detaylı tasarımı olmayanlar: kurulum sihirbazı (kapsam dışı), bildirim listesi (üst çubukta yalnız zil ikonu var). Yönetici panosu (S12) ve randevu takvimi (S11) artık tasarlandı.
- Kapsam: tasarımdaki her ekran yapılır ([gereksinimler](../faz1/gereksinimler.md), K9)

## Detaylı ekranlar

| | Ekran | Yüzey |
|---|---|---|
| S1 | Atölye panosu | Servis paneli |
| S2 | Genel arama (Ctrl K) | Servis paneli |
| S3 | Araç kartı | Servis paneli |
| S4 | Araç kabul formu | Servis paneli |
| S5 | İş emri detayı | Servis paneli |
| S6 | Teslim ve kapanış | Servis paneli |
| S7 | Teknisyen: İşlerim | Atölye uygulaması |
| S8 | Teknisyen: Bulgu ekle | Atölye uygulaması |
| S9 | Müşteri: Onay sayfası | Müşteri sayfası |
| S10 | Müşteri: Durum sayfası | Müşteri sayfası |
| S11 | Randevular (Gün, Hafta, Yeni randevu, Durumlar) | Servis paneli |
| S12 | Raporlar; telefonda S12m | Servis paneli |
| S13 | Fatura ve tahsilat (Fatura detayı, Tahsilat al) | Servis paneli |
| S14 | İş emirleri | Servis paneli |
| S15 | Araçlar | Servis paneli |
| S16 | Müşteriler; S16b Müşteri kartı | Servis paneli |
| S17 | Ayarlar (Servis ve fatura, Personel, Paketler ve kontrol maddeleri) | Servis paneli |
| S18 | Giriş; S18b CAPTCHA, S18c Parola değiştir | Servis paneli |
| S19 | Hızlı araç kaydı | Servis paneli |
| S20 | İş detayı (A2) | Atölye uygulaması |
| S21 | Çevrimdışı; durumları S21 – S21e | Atölye uygulaması |
| S22 | Teslim özeti ve fatura; S22b, S22c | Müşteri sayfası |

Tasarım dosyasında bunlara ek olarak ara durumlar da var: S1b ilk gün (boş pano), S5b kalemler sekmesi, S5c onay istendi, S6 imza penceresi, S9b imza alt sayfası. S11–S22'nin ekran görüntüleri depoya henüz eklenmedi; ekranlar Figma dosyasındadır.

### S1 · Atölye panosu
![S1 · Atölye panosu](ekranlar/S1.png)

### S2 · Genel arama (Ctrl K)
![S2 · Genel arama](ekranlar/S2.png)

### S3 · Araç kartı
![S3 · Araç kartı](ekranlar/S3.png)

### S4 · Araç kabul formu
![S4 · Araç kabul formu](ekranlar/S4.png)

### S5 · İş emri detayı
![S5 · İş emri detayı](ekranlar/S5.png)

### S6 · Teslim ve kapanış
![S6 · Teslim ve kapanış](ekranlar/S6.png)

### S7 · Teknisyen: İşlerim
![S7 · Teknisyen: İşlerim](ekranlar/S7.png)

### S8 · Teknisyen: Bulgu ekle
![S8 · Teknisyen: Bulgu ekle](ekranlar/S8.png)

### S9 · Müşteri: Onay sayfası
![S9 · Müşteri: Onay sayfası](ekranlar/S9.png)

### S10 · Müşteri: Durum sayfası
![S10 · Müşteri: Durum sayfası](ekranlar/S10.png)

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 24.11.2026 | Board'daki tasarım aşamasının metne aktarılması; S1–S10 ekran görüntüleri |
| v0.2 | 06.12.2026 | Figma'daki yeni ekranlar S11–S22 listelendi; prototip akışları ve tasarımı olmayanlar listesi güncellendi ([gereksinimler](../faz1/gereksinimler.md), K9) |
