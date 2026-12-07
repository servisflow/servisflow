# Veri modeli (ERD)

> **Durum:** v0.2 · 06.12.2026 · Revizyon 3: kapsam genişlemesi (randevu dilimi, tahsilatın ters kaydı, fatura durumu, imza, iş sayacı, çevrimdışı öğe, paket, kontrol maddesi)
>
> Kaynak: FigJam süreç board'u · 3. Yapı: veri modeli (24 tablo, 44 ilişki), Revizyon 1 (node 13:1110) ve Revizyon 2 (node 32:2353) notları. Revizyon 3 board'da yok; [gereksinimlerin](../faz1/gereksinimler.md) v0.6'sından yazıldı.

Kavramsal veri modeli. Alan tipleri kavramsaldır (`string`, `int`, `decimal`, `date`, `datetime`, `bool`); fiziksel şema uygulama sırasında bunlardan türetilir. Kiracı (tenant) anahtarı `servisId`'dir. Diyagramda varlık adları ASCII yazıldı; Türkçe adları aşağıdaki alan tablolarının başlığında.

## Diyagram

```mermaid
erDiagram
    Servis ||--o{ Arac : "kayıtlı araç"
    Servis ||--o{ Kisi_Sirket : "müşterisi"
    Servis ||--o{ Personel : "çalışanı"
    Arac_Tipi ||--o{ Arac : "tipi"
    Arac_Tipi ||--o{ Bakim_Plani : "bakım aralığı"
    Arac_Tipi ||--o{ Parca_Uyumluluk : "uyumluluk"
    Parca ||--o{ Parca_Uyumluluk : "uyumluluk"
    Arac ||--o{ Plaka_Kaydi : "plaka geçmişi"
    Arac ||--o{ Kilometre_Okumasi : "km geçmişi"
    Arac ||--o{ Sahiplik : "sahiplik geçmişi"
    Kisi_Sirket ||--o{ Sahiplik : "sahip olur"
    Arac ||--o{ Randevu : "randevu"
    Kisi_Sirket ||--o{ Randevu : "alır"
    Randevu |o--o| Arac_Kabul_Belgesi : "gerçekleşirse"
    Arac ||--o{ Arac_Kabul_Belgesi : "servise gelir"
    Kisi_Sirket ||--o{ Arac_Kabul_Belgesi : "teslim eder"
    Personel ||--o{ Arac_Kabul_Belgesi : "teslim alır"
    Arac_Kabul_Belgesi ||--o| Is_Emri : "açar"
    Arac_Kabul_Belgesi ||--o{ Fotograf : "fotoğraf"
    Personel ||--o{ Is_Emri : "danışman"
    Kisi_Sirket ||--o{ Is_Emri : "öder"
    Is_Emri ||--o| Kilometre_Okumasi : "giriş km"
    Is_Emri ||--o{ Bulgu : "tespit"
    Personel ||--o{ Bulgu : "tespit eder"
    Bulgu ||--o{ Fotograf : "fotoğraf"
    Is_Emri ||--o{ Iscilik_Kalemi : "içerir"
    Is_Emri ||--o{ Parca_Kalemi : "içerir"
    Bulgu |o--o{ Iscilik_Kalemi : "önerir"
    Bulgu |o--o{ Parca_Kalemi : "önerir"
    Personel ||--o{ Iscilik_Kalemi : "yapar"
    Parca ||--o{ Parca_Kalemi : "kullanılır"
    Kisi_Sirket ||--o{ Iscilik_Kalemi : "öder"
    Kisi_Sirket ||--o{ Parca_Kalemi : "öder"
    Is_Emri ||--o{ Musteri_Onayi : "ek iş onayı"
    Kisi_Sirket ||--o{ Musteri_Onayi : "verir"
    Musteri_Onayi |o--o{ Iscilik_Kalemi : "kapsar"
    Musteri_Onayi |o--o{ Parca_Kalemi : "kapsar"
    Is_Emri ||--o{ Musteri_Linki : "müşteri linki"
    Is_Emri ||--o{ Bildirim : "bildirim"
    Is_Emri ||--o| Servis_Fisi : "kapanışta"
    Is_Emri ||--o{ Fatura : "faturalanır"
    Kisi_Sirket ||--o{ Fatura : "alıcı"
    Is_Emri ||--o{ Tahsilat : "tahsilat"
    Kisi_Sirket ||--o{ Tahsilat : "ödeme yapar"
    Tahsilat |o--o| Tahsilat : "ters kaydı"
    Arac_Kabul_Belgesi ||--o| Imza : "teslim edenin imzası"
    Musteri_Onayi ||--o| Imza : "araç sahibinin imzası"
    Servis_Fisi ||--o| Imza : "teslim alanın imzası"
    Is_Emri ||--o{ Zaman_Kaydi : "iş sayacı"
    Personel ||--o{ Zaman_Kaydi : "çalışır"
    Hazir_Paket ||--o{ Paket_Kalemi : "içerir"
    Kontrol_Maddesi |o--o{ Bulgu : "konusu"
    Personel ||--o{ Cevrimdisi_Oge : "telefondan gönderir"

    Servis {
        string id PK "kiracı (tenant)"
        string ad
        string vergiNo "VKN"
        string adres
        string telefon
    }
    Personel {
        string id PK "Teknisyen tablosunun yerine"
        string servisId FK
        string ad
        string rol "danışman / teknisyen / yönetici"
        string eposta "giriş için"
        string uzmanlik "teknisyense"
    }
    Arac_Tipi {
        string id PK "iç kimlik"
        string tecdocKtype "TecDoc"
        string vcdbId "VCdb"
        string marka
        string model
        string motorKodu
        int uretimBaslangic "yıl"
        int uretimBitis "yıl"
    }
    Arac {
        string id PK
        string vin "unique (servisId, vin)"
        string servisId FK "kiracı (tenant)"
        string aracTipiId FK
        date ilkTescil "schema.org"
        int modelYili
        string yakitTipi "schema.org"
        string renk
    }
    Bakim_Plani {
        string id PK "TecRMI"
        string aracTipiId FK
        int kmAraligi
        int ayAraligi
    }
    Parca {
        string id PK "TecDoc"
        string oemNo
        string ureticiNo "eşdeğerin kendi no'su"
        string marka
        string urunGrubu
        string tur "orijinal / eşdeğer"
    }
    Parca_Uyumluluk {
        string aracTipiId PK, FK "TecDoc eşleşmesi"
        string parcaId PK, FK
    }
    Plaka_Kaydi {
        string id PK
        string plaka
        string aracId FK
        date baslangic
        date bitis
    }
    Kilometre_Okumasi {
        string id PK
        string aracId FK
        string isEmriId FK "nullable, servis girişi"
        int km "mileageFromOdometer"
        datetime okumaZamani
        string kaynak "servis / müşteri / OBD"
    }
    Sahiplik {
        string id PK
        string aracId FK
        string kisiId FK
        date baslangic
        date bitis
    }
    Kisi_Sirket {
        string id PK
        string servisId FK "kiracı (tenant)"
        string tur "kişi / şirket"
        string ad
        string vkn "şirketse"
        string tckn "bireyse; yalnız fatura için"
        string vergiDairesi
        string telefon
        bool iletisimIzni "KVKK"
        bool kampanyaIzni "İYS"
        datetime izinZamani
    }
    Randevu {
        string id PK
        string aracId FK
        string kisiId FK
        datetime zaman "başlangıç; 30 dk dilim, süre alanı yok"
        string talep
        string durum "bekleniyor / geldi / gelmedi; gecikti saklanmaz"
    }
    Arac_Kabul_Belgesi {
        string id PK "Yönetmelik md. 11-1"
        string aracId FK
        string plaka "anlık kopya"
        int girisKm "anlık kopya"
        string randevuId FK "nullable, unique"
        string teslimEdenId FK
        string teslimAlanId FK
        string sikayet "müşterinin anlattığı"
        datetime teslimZamani
        string teslimEdenTuru "araç sahibi / başka biri"
        string durum "taslak / kilitli"
        string imzaId FK "imzadan sonra kilitli"
    }
    Is_Emri {
        string id PK "STAR RepairOrder"
        string kabulId FK
        string danismanId FK
        string odeyenId FK "varsayılan ödeyen"
        string durum "enum, bkz. durum diyagramı"
        datetime acilisZamani
        datetime sozVerilenZaman "teslim sözü"
        datetime kapanisZamani
    }
    Bulgu {
        string id PK
        string isEmriId FK
        string teknisyenId FK
        string dtcKodu "OBD-II"
        string aciklama "ustanın tespiti"
        string renk "yeşil / sarı / kırmızı"
        string kontrolMaddesiId FK "nullable"
    }
    Iscilik_Kalemi {
        string id PK
        string isEmriId FK
        string teknisyenId FK
        string bulguId FK "öneri hangi bulgudan"
        string islemKodu "TecRMI iş kodu"
        string aciklama
        decimal standartSure
        decimal gercekSure
        string onayId FK "ek işse"
        decimal saatUcreti
        decimal tutar "standartSure x saatUcreti"
        string odeyenId FK "müşteri / sigorta / garanti / iç"
        string onayDurumu "önerildi / onaylandı / ertelendi / reddedildi"
        datetime yapildiZamani "teknisyen işaretler"
    }
    Parca_Kalemi {
        string id PK
        string isEmriId FK
        string parcaId FK
        string bulguId FK "öneri hangi bulgudan"
        decimal miktar
        string birim "adet / litre"
        decimal kdvOrani
        decimal birimFiyat
        string onayId FK "ek işse"
        string odeyenId FK "müşteri / sigorta / garanti / iç"
        string onayDurumu "önerildi / onaylandı / ertelendi / reddedildi"
    }
    Musteri_Onayi {
        string id PK
        string isEmriId FK
        string onaylayanId FK
        decimal tutar "onaylanan toplam, anlık kopya"
        datetime zaman
        string kanal "link / telefon / yüz yüze"
        string imzaId FK "link kanalında"
        string ipAdresi "kanıt"
    }
    Musteri_Linki {
        string id PK
        string isEmriId FK
        string token "unique, tahmin edilemez"
        datetime olusturma
        datetime gecerlilik "teslimden 30 gün sonra kapanır"
        datetime ilkAcilma
        datetime sonAcilma
    }
    Bildirim {
        string id PK
        string isEmriId FK "nullable"
        string randevuId FK "nullable"
        string olay "karar geldi / link açıldı / randevu geldi"
        datetime zaman
        bool okundu "kanal yok; uygulama içi"
    }
    Fotograf {
        string id PK
        string kabulId FK "nullable"
        string bulguId FK "nullable"
        string url
        string aci "ön / arka / sol / sağ / gösterge / iç / hasar"
    }
    Servis_Fisi {
        string id PK "Yönetmelik md. 11-2"
        string isEmriId FK
        string yapilanIslem "kalemlerden üretilir"
        datetime teslimZamani
        int cikisKm
        int sonrakiBakimKm "gösterim için; hatırlatma yok"
        date sonrakiBakimTarihi "gösterim için; hatırlatma yok"
        string imzaId FK
    }
    Fatura {
        string id PK "UBL-TR"
        string isEmriId FK
        string aliciId FK
        string faturaNo "GİB seri-sıra"
        string tur "e-Fatura / e-Arşiv"
        datetime tarih
        string ettn "UUID"
        decimal matrah
        decimal kdv
        decimal toplam
        string durum "taslak / gönderildi (test) / hata"
        string ublXml "UBL-TR belgesi"
        string pdf
    }
    Tahsilat {
        string id PK
        string isEmriId FK
        string kisiId FK "ödeyen"
        decimal tutar
        string yontem "nakit / kart / havale / çek-senet"
        date vadeTarihi "çek-senette"
        string tersKayitId FK "nullable; düzelttiği tahsilat"
        string gerekce "ters kayıtta"
        datetime zaman
    }
    Imza {
        string id PK
        string adSoyad "imzalayan"
        string png "meta verisiz"
        datetime zaman
    }
    Zaman_Kaydi {
        string id PK
        string isEmriId FK
        string teknisyenId FK
        datetime baslangic
        datetime bitis "nullable; çalışıyorsa boş"
    }
    Hazir_Paket {
        string id PK
        string ad
        bool aktif
    }
    Paket_Kalemi {
        string id PK
        string paketId FK
        string tur "işçilik / parça"
        string aciklama
        decimal miktar "ya da süre"
        decimal birimFiyat
        decimal kdvOrani
    }
    Kontrol_Maddesi {
        string id PK
        string ad
        string hazirNotlar "liste"
        bool aktif
    }
    Cevrimdisi_Oge {
        string anahtar PK "telefonun ürettiği UUID"
        string teknisyenId FK
        string tur "bulgu / sayaç / yapıldı"
        datetime istemciZamani
        datetime alinmaZamani
        string sonuc "kaydedildi / reddedildi"
    }
```

## Varlık adları

| Diyagramda | Board'da | Grup |
|---|---|---|
| `Servis` | Servis | Kiracı ve kişiler |
| `Personel` | Personel | Kiracı ve kişiler |
| `Kisi_Sirket` | Kişi / Şirket | Kiracı ve kişiler |
| `Arac_Tipi` | Araç Tipi | Araç |
| `Arac` | Araç | Araç |
| `Plaka_Kaydi` | Plaka Kaydı | Araç |
| `Sahiplik` | Sahiplik | Araç |
| `Kilometre_Okumasi` | Kilometre Okuması | Araç |
| `Bakim_Plani` | Bakım Planı | Araç |
| `Parca` | Parça | Parça |
| `Parca_Uyumluluk` | Parça Uyumluluk | Parça |
| `Randevu` | Randevu | Kabul |
| `Arac_Kabul_Belgesi` | Araç Kabul Belgesi | Kabul |
| `Fotograf` | Fotoğraf | Kabul ve bulgu |
| `Is_Emri` | İş Emri | İş emri |
| `Bulgu` | Arıza Tespiti (tablo başlığı: "Bulgu (arıza tespiti)") | İş emri |
| `Iscilik_Kalemi` | İşçilik Kalemi | İş emri |
| `Parca_Kalemi` | Parça Kalemi | İş emri |
| `Musteri_Onayi` | Müşteri Onayı | Onay |
| `Musteri_Linki` | Müşteri Linki | Onay |
| `Bildirim` | Bildirim | Onay |
| `Servis_Fisi` | Servis Fişi | Kapanış |
| `Fatura` | Fatura | Kapanış |
| `Tahsilat` | Tahsilat | Kapanış |
| `Imza` | İmza (Revizyon 3) | Kabul, onay ve kapanış |
| `Zaman_Kaydi` | Zaman Kaydı (Revizyon 3) | İş emri |
| `Hazir_Paket`, `Paket_Kalemi` | Hazır Paket, Paket Kalemi (Revizyon 3) | Ayarlar |
| `Kontrol_Maddesi` | Kontrol Maddesi (Revizyon 3) | Ayarlar |
| `Cevrimdisi_Oge` | Çevrimdışı Öğe (Revizyon 3) | Senkronizasyon |

Alanların açıklamaları diyagramdaki tırnaklı notlardır (board'daki dördüncü sütun). Plaka Kaydı, Sahiplik ve Randevu tablolarında board'da açıklama sütunu yok.

## Revizyonlar

### Revizyon 1 (inceleme sonrası)

- Eksik FK: Kabul.aracVin, Kabul.randevuId, Onay.isEmriId, ParcaKalemi.onayId, KmOkumasi.isEmriId
- Yeni tablolar: Servis (kiracı), Personel (Teknisyen yerine), Parça Uyumluluk (N:M ara tablo)
- Plaka Kaydı ve Sahiplik: id PK
- İşçilik Kalemi: islemKodu, aciklama, saatUcreti, tutar
- Kardinalite: Kabul → İş Emri 0..1, İş Emri → İşçilik 0..*
- servisId yalnız kök tablolarda (Araç, Kişi/Şirket, Personel); fiziksel DB'de tüm tablolara eklenecek
- Açık: çok kiracılı yapıda VIN tek başına PK olamaz, sıradaki revizyonda id + (servisId, vin) unique

### Revizyon 2 (MVP hikâyeleri ve rakip analizi sonrası)

- Araç: ayrı id PK; vin artık (servisId, vin) unique. Tüm aracVin FK'ları aracId oldu.
- Kalemlerde odeyenId (müşteri / sigorta / garanti / iç) ve onayDurumu (önerildi / onaylandı / ertelendi / reddedildi). İş Emri → Fatura 0..*.
- Arıza Tespiti → Bulgu: renk (yeşil / sarı / kırmızı), teknisyen, fotoğraflar; kalemler bulguya bağlanıyor.
- Yeni tablolar: Tahsilat, Fotoğraf, Müşteri Linki, Bildirim.
- Anlık kopyalar: Kabul (plaka, girisKm), Onay (tutar). Servis Fişi kalemlerden üretiliyor.
- Kişi: tckn, vkn, vergiDairesi, iletisimIzni. Randevu: kisiId, durum. İş Emri: danışman ve zamanlar.
- Fatura: alıcı, GİB no, tür, tarih, matrah, KDV. Servis Fişi: çıkış km, sonraki bakım km ve tarihi.
- Araç Tipi: TecDoc ve VCdb ayrı kolon, üretim yılları; modelYili Araç'a taşındı. Parça: üretici no, orijinal / eşdeğer.
- Ertelendi: Bakım Planı maddeleri, sigorta/hasar dosyası (Could).

### Revizyon 3 (kapsam genişlemesi, 06.12.2026)

Proje sorumlusunun kararıyla Figma tasarımındaki her ekran kapsama girdi ([gereksinimler](../faz1/gereksinimler.md), K9). Model şu noktalarda değişti:

- **Randevu:** `zaman` başlangıçtır ve 30 dakikalık bir dilimi kaplar. Süre alanı eklenmedi; dilim sabittir (BR-19). Saklanan durumlar Bekleniyor, Geldi, Gelmedi. "Gecikti" saatten hesaplanır ve saklanmaz. Kabul belgesindeki `randevuId` tekil kaldı: bir randevu en çok bir kabule bağlanır.
- **Tahsilat:** silinmez ve değişmez. Yanlış kayıt ters kayıtla düzelir: `tersKayitId` ilk kayda bağlanır, tutar ilk kaydınkine eşittir, gerekçe zorunludur (BR-18). Bir tahsilatın en çok bir ters kaydı olur. Çek/senette `vadeTarihi` zorunludur. Bakiye saklanmaz; onaylı kalemlerden ve tahsilatlardan hesaplanır.
- **Fatura:** `durum` (Taslak, Gönderildi (test), Hata), UBL-TR belgesi ve PDF eklendi. İş Emri → Fatura ilişkisi 0..* yerine 0..1 kullanılır (BR-21); diyagramdaki kardinalite board'dan geldiği için korundu. Alıcının TCKN'si ya da VKN'si yalnız fatura için tutulur (BR-20).
- **İmza:** ayrı varlık oldu. Kabul belgesi, link kanalındaki müşteri onayı ve servis fişi birer imzaya bağlanır. `imzaUrl` alanlarının yerini `imzaId` aldı. İmza kaydedildikten sonra değişmez (BR-22).
- **Zaman Kaydı:** iş sayacının her başlat-duraklat aralığı bir kayıttır (BR-24). İşçilik kalemindeki `gercekSure` alanının yerine kullanılır.
- **Çevrimdışı Öğe:** sunucu, telefondan gelen her öğenin anahtarını ve sonucunu saklar. Aynı anahtar ikinci kez gelirse yeni etki oluşmaz (BR-23, KT-5). Telefondaki kuyruk bu modelin dışındadır; tarayıcıda durur.
- **Hazır Paket ve Kontrol Maddesi:** servis ayarıdır. Paket iş emrine eklenince kalemleri kopyalanır; paketle iş emri kalemi arasında bağ kalmaz (BR-25). Bulgu bir kontrol maddesine bağlanabilir.
- **Bildirim:** kanal ve şablon alanları çıktı. Bildirim uygulama içi bir olaydır; sistem mesaj göndermez (K2).
- **Müşteri Linki:** geçerlilik teslimden 30 gün sonra biter; ilk ve son açılma zamanı eklendi (BR-11).
- **Kişi / Şirket:** kampanya izni (İYS) ve izin zamanı eklendi. Fotoğraf açılarına gösterge ve iç mekân eklendi (BR-08).

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 24.11.2026 | Board'daki veri modelinin ve Revizyon 1 ile 2'nin metne aktarılması |
| v0.2 | 06.12.2026 | Revizyon 3: randevu dilimi, tahsilatın ters kaydı, fatura durumu, imza, zaman kaydı, çevrimdışı öğe, hazır paket, kontrol maddesi, bildirimin uygulama içi olması, link açılma zamanları, kampanya izni, altı fotoğraf açısı |
