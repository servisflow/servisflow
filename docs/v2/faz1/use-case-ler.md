# Faz 1 · Use case'ler

> **Durum:** v0.6 taslak · 07.12.2026 · UC-06: onay isteğini geri çekme (7a, 2c), eski sayfanın kararı (5b), "Linki göster" (2d), boş imza (6b) · ekip incelemesi bekliyor
>
> Ders yönergesi kişi başına en az bir use case istiyor; 7 kişilik ekip için önce 7 use case tanımlandı. Kapsam Figma tasarımına genişleyince (K9) 7 use case daha eklendi. **Sahipler ekip tarafından atanacak;** v1 sahipliğinden devam eden öneri [ekip-ve-roller.md](ekip-ve-roller.md)'de. Gereksinim, kural ve rol tanımları için [gereksinimler.md](gereksinimler.md).

## Aktörler ve use case diyagramı

```mermaid
flowchart LR
    Y["Servis sahibi (yönetici)"]
    D["Servis danışmanı"]
    T["Teknisyen"]
    A["Araç sahibi"]
    S["Sistem"]

    U1(["UC-01 Giriş, servis ayarları ve personel"])
    U2(["UC-02 Araç bulma, hızlı kayıt ve araç kartı"])
    U3(["UC-03 Dijital araç kabulü"])
    U4(["UC-04 İş emri, kalemler ve atölye panosu"])
    U5(["UC-05 Teknisyen: işlerim ve bulgu kaydı"])
    U6(["UC-06 Ek iş onayı"])
    U7(["UC-07 Teslim ve kapanış"])
    U8(["UC-08 Randevu takvimi"])
    U9(["UC-09 Tahsilat ve fatura"])
    U10(["UC-10 Raporlar ve yönetici panosu"])
    U11(["UC-11 Listeler ve müşteri kartı"])
    U12(["UC-12 Hazır paketler ve kontrol maddeleri"])
    U13(["UC-13 Müşteri durum sayfası ve teslim özeti"])
    U14(["UC-14 Teknisyen: çevrimdışı çalışma"])

    Y --> U1
    Y --> U10
    Y --> U12
    D --> U2
    D --> U3
    D --> U4
    D --> U6
    D --> U7
    D --> U8
    D --> U9
    D --> U11
    T --> U5
    T --> U14
    A --> U6
    A --> U13
    S -.-> U3
    S -.-> U4
    S -.-> U6
    S -.-> U7
    S -.-> U9
    S -.-> U14
```

Yönetici, danışmanın yapabildiği her şeyi de yapabilir; diyagramda okunurluk için yalnız UC-01, UC-10 ve UC-12'ye bağlandı. Kesikli oklar sistemin otomatik adımlarını (zaman damgası, link üretimi, tutar hesabı, durum geçişi) gösterir.

## Özet

| UC | Ad | Hikâyeler | FR | Birincil aktör | Kalite odağı (ISO/IEC 25010) | Sahip |
|---|---|---|---|---|---|---|
| UC-01 | Giriş, servis ayarları ve personel | M11 | FR-01, FR-02 | Servis sahibi | Güvenlik | — |
| UC-02 | Araç bulma, hızlı kayıt ve araç kartı | M1, M2 | FR-03, FR-04, FR-15, FR-26 | Danışman | Fonksiyonel doğruluk, performans | — |
| UC-03 | Dijital araç kabulü | M3 | FR-05, FR-19 | Danışman | Bütünlük, kullanılabilirlik | — |
| UC-04 | İş emri, kalemler ve atölye panosu | M4, M9 | FR-06, FR-07, FR-08, FR-24, FR-25, FR-31 | Danışman | Fonksiyonel doğruluk, güvenilirlik | — |
| UC-05 | Teknisyen: işlerim ve bulgu kaydı | M5, M6 | FR-09, FR-10, FR-27 | Teknisyen | Kullanılabilirlik, güvenlik | — |
| UC-06 | Ek iş onayı | M7, M8 | FR-11, FR-12, FR-13, FR-19 | Danışman, araç sahibi | Güvenlik, güvenilirlik, kullanılabilirlik | — |
| UC-07 | Teslim ve kapanış | M10, S4 | FR-14, FR-15, FR-19, FR-32 | Danışman | Bütünlük, fonksiyonel doğruluk | — |
| UC-08 | Randevu takvimi | S3 | FR-16 | Danışman | Fonksiyonel doğruluk, kullanılabilirlik | — |
| UC-09 | Tahsilat ve fatura | M10, S2 | FR-17, FR-18 | Danışman, servis sahibi | Fonksiyonel doğruluk, bütünlük, gizlilik | — |
| UC-10 | Raporlar ve yönetici panosu | S5 | FR-20 | Servis sahibi | Fonksiyonel doğruluk | — |
| UC-11 | Listeler ve müşteri kartı | M1 | FR-21, FR-22 | Danışman | Kullanılabilirlik, gizlilik | — |
| UC-12 | Hazır paketler ve kontrol maddeleri | M4, M6 | FR-23 | Servis sahibi | Fonksiyonel doğruluk | — |
| UC-13 | Müşteri durum sayfası ve teslim özeti | S1 | FR-29, FR-30 | Araç sahibi | Güvenlik, kullanılabilirlik | — |
| UC-14 | Teknisyen: çevrimdışı çalışma | M5, M6 | FR-28 | Teknisyen | Güvenilirlik | — |

M ile başlayan hikâyeler Must, S ile başlayanlar Should'dur ([kullanıcı hikâyeleri](../02-tanimlama/kullanici-hikayeleri.md)). Ekran kodları S1–S22 [tasarım özetindedir](../04-tasarim/tasarim-ozeti.md).

Test fikirleri, use case'in testlerine ve özellik haritasındaki dosyasına girdi olur ([doğrulama çerçevesi](../faz2/dogrulama-cercevesi.md), Bölüm 3.3 ve 3.6).

---

## UC-01 · Giriş, servis ayarları ve personel

| Alan | İçerik |
|---|---|
| **Aktör** | Servis sahibi (yönetici); giriş adımında tüm personel |
| **Hikâye** | M11 |
| **Ön koşul** | Kurulum betiğiyle servis kaydı ve ilk yönetici hesabı oluşturulmuş. |
| **Ana akış** | 1. Personel kullanıcı adı ve parolasını girer; sistem Argon2id özetini doğrular ve rolüne göre ilk ekranı açar (yönetici ve danışman: atölye panosu, teknisyen: işlerim). 2. Yönetici Ayarlar'da servis bilgilerini (ad, telefon, il ve ilçe, adres), fatura bilgilerini (unvan, VKN, vergi dairesi, fatura seri öneki) ve varsayılanları (saat ücreti, KDV oranı, teslim sözü) günceller; sistem sıradaki iş emri numarasını ve ayarları son kaydedeni gösterir. 3. Yönetici personel ekler: ad, kullanıcı adı, rol, teknisyende uzmanlık, geçici parola. 4. Yeni personel ilk girişte parolasını değiştirir. 5. Yönetici gerektiğinde rolü ve uzmanlığı değiştirir, personeli pasifleştirir ya da yeniden etkinleştirir; listede durum ve son giriş görünür. |
| **Alternatif ve hata akışları** | 1a. Yanlış kullanıcı adı ya da parola: ikisi için de aynı genel mesaj. 3 ardışık hatalı denemeden sonra CAPTCHA istenir. 1b. Pasif personel giriş yapamaz; açık oturumu bir sonraki işlemde sonlanır. 3a. Kullanıcı adı zaten var: reddedilir. 5a. Son aktif yönetici pasifleştirilemez. 2a. VKN 10 hane değilse ya da denetim basamağı tutmuyorsa reddedilir (BR-20). 2b. Seri öneki 3 karakter (A–Z, 0–9) değilse reddedilir (BR-29). Her adımda: rolünün yetkisi olmayan ekran ya da işlem reddedilir. |
| **Son koşul** | Personel yalnız rolüne açık ekranlara ve işlemlere erişir. |
| **Kurallar** | BR-16, BR-20, BR-28, BR-29 · Rol ve yetki matrisi |
| **Ekranlar** | S18 Giriş, S18b CAPTCHA, S18c Parola değiştir, S17 Ayarlar (Servis ve fatura, Personel) |
| **Kalite odağı** | Güvenlik: özgünlük, gizlilik (NFR-03, NFR-04, NFR-06) |
| **Test fikirleri** | Rol × eylem matrisinin her hücresi (izinli/izinsiz); pasif kullanıcı girişi; son yöneticiyi pasifleştirme; veritabanında düz metin parola olmaması; CAPTCHA eşiği (2. ve 3. hatalı deneme); var olan ve olmayan kullanıcı adında aynı hata mesajı. |

## UC-02 · Araç bulma, hızlı kayıt ve araç kartı

| Alan | İçerik |
|---|---|
| **Aktör** | Danışman |
| **Hikâye** | M1, M2 |
| **Ön koşul** | Danışman ya da yönetici olarak oturum açık. |
| **Ana akış** | 1. Danışman arama kutusuna plaka, şasi numarasının son 6 hanesi, telefon ya da müşteri adı yazar. 2. Sistem girdiyi normalize eder; eşleşen araçları eşleşme nedeniyle listeler. 3. Danışman aracı seçer; araç kartı açılır: araç bilgisi, sahibi, sonraki bakım, ertelenen kalemler ve servis geçmişi, plaka geçmişi, sahiplik geçmişi ve km geçmişi sekmeleri. 4. Danışman "Kabul başlat" ile UC-03'e geçer. |
| **Alternatif ve hata akışları** | 2a. Sonuç yok: sistem "Yeni araç kaydı" önerir; girdi plaka biçimindeyse plaka alanı dolu gelir. 2b. Hızlı kayıt: plaka (Türk ya da yabancı), marka, model; isteğe bağlı şasi, model yılı, renk; sahip kayıtlı müşterilerden seçilir ya da yeni müşteri (ad, telefon, tür, iletişim izni) girilir; kayıttan sonra kabul formu bu araçla açılır. 2c. Plaka ya da şasi zaten kayıtlı: kayıt reddedilir, mevcut araç kartına bağlantı gösterilir. 2d. Geçersiz Türk plakası, şasi ya da telefon: alan bazında hata. 3a. Plaka ya da sahip değişti: danışman araç kartında yeni değeri girer; eski değer başlangıç ve bitiş tarihiyle geçmiş sekmesinde kalır. 3b. "Yeni teklife ekle": ertelenen kalem aracın açık iş emrine önerildi kalem olarak kopyalanır; açık iş emri yoksa düğme kapalıdır. |
| **Son koşul** | Araç kayıtlı ve araç kartı açık. |
| **Kurallar** | BR-04, BR-05, BR-06, BR-07, BR-09, BR-16, BR-26 |
| **Ekranlar** | S2 Genel arama, S19 Hızlı araç kaydı, S3 Araç kartı |
| **Kalite odağı** | Fonksiyonel doğruluk ve veri bütünlüğü; performans (NFR-11) |
| **Test fikirleri** | Plaka yazımı denklik sınıfları ("34abc123", "34 ABC 123", "34 abc 123"); Türkçe harf dönüşümü (i/İ, ı/I); il kodu sınırları (00, 01, 81, 82); yabancı plaka; aynı plaka iki kez; şasi 16/17/18 karakter ve I/O/Q; telefon biçimleri; 10.000 araçlık veride arama süresi. |

## UC-03 · Dijital araç kabulü

| Alan | İçerik |
|---|---|
| **Aktör** | Danışman; araç sahibi (yanında, beyan verir); Sistem |
| **Hikâye** | M3 |
| **Ön koşul** | Araç kayıtlı; aracın açık iş emri yok. |
| **Ana akış** | 1. Danışman araç kartından ya da randevudan ("Geldi · Kabul başlat", UC-08) kabulü başlatır. 2. Giriş km'sini ve müşterinin şikâyetini yazar; hazır şikâyet çiplerinden seçebilir. 3. Altı açı fotoğrafını (ön, arka, sol, sağ, gösterge, iç mekân), varsa hasar fotoğrafını yükler (tablette kamerayla). 4. Teslim edeni seçer: araç sahibi ya da başka biri (adı yazılır). Müşterinin kampanya iznini (İYS) işaretler. 5. Teslim eden adını yazar, kabul beyanını onaylar ve imzasını çizer. 6. Danışman kaydeder. 7. Sistem teslim zamanını atar, kabul belgesini kilitler ve iş emrini **Açık** durumunda açar (UC-04'e geçilir). Randevu varsa kabul ona bağlanır. |
| **Alternatif ve hata akışları** | 2a. Km aracın son km'sinden düşük: sistem uyarır ve gerekçe ister (ör. gösterge değişimi). 3a. Zorunlu açı eksik: kaydedilemez, eksik açılar gösterilir. 3b. Dosya türü ya da boyutu uygun değil: reddedilir. 5a. İmza alanı boş: kaydedilemez. 1a. Aracın açık iş emri var: kabul başlatılamaz, açık iş emrine bağlantı gösterilir. 6b. "Taslak kaydet": form kilitlenmeden saklanır, iş emri açılmaz; danışman taslağı sonra sürdürür ya da siler. 7a. Kayıttan sonra düzeltme gerekirse kabul belgesi değişmez; düzeltme iş emrine not olarak yazılır. |
| **Son koşul** | Kilitli ve imzalı kabul belgesi ve ona bağlı Açık iş emri. |
| **Kurallar** | BR-07, BR-08, BR-15, BR-16, BR-19, BR-22 |
| **Ekranlar** | S4 Araç kabul formu |
| **Kalite odağı** | Bütünlük: kabul belgesinin değiştirilemezliği ve kanıt değeri; kullanılabilirlik: kabul 3 dakikanın altında (NFR-09); fotoğraf gizliliği (NFR-12) |
| **Test fikirleri** | Km sınır değerleri (0, son km − 1, son km, 2.000.000, 2.000.001); altı açıdan her birinin eksik olduğu durum; imzasız kayıt; kilitli belgeyi ve imzayı düzenleme denemesi; açık iş emri varken ikinci kabul; taslağın iş emri açmaması; randevu bağı; "başka biri" seçilip ad boş; sabit saatle teslim zamanı; EXIF konum bilgisinin silinmesi. |

## UC-04 · İş emri, kalemler ve atölye panosu

| Alan | İçerik |
|---|---|
| **Aktör** | Danışman; Sistem |
| **Hikâye** | M4, M9 |
| **Ön koşul** | Kabulden açılmış iş emri var. |
| **Ana akış** | 1. Danışman iş emrini açar; söz verilen teslim zamanını girer ve teknisyen atar. Teşhis gerekiyorsa iş emri **Teşhis**'e, periyodik bakımsa ("teşhis gerekmiyor") **İşlemde**'ye geçer. 2. Danışman müşterinin kabulde istediği işleri kalem olarak ekler: işçilik (açıklama, süre, saat ücreti, KDV oranı) ya da parça (ad, miktar, birim, birim fiyat, KDV oranı). Hazır paket de seçebilir; paket ayrı kalemlere açılır (BR-25). Bu kalemler onaylı başlar. 3. Sistem kalem matrahını, KDV'yi ve iş emri toplamını hesaplayıp gösterir. İş emri ekranında durum adımları, sekmeler ve özet kartı (toplam, bakiye, ödeme durumu) vardır. 4. Danışman atölye panosunda kapanmamış iş emirlerini durum kolonlarında izler; kartta plaka, araç, teknisyen, söz verilen saat, onaylı toplam, ödeme durumu ve linkin son açılma zamanı yazar. Panoyu plaka, teknisyen ve "bugün" ya da "bu hafta" ile süzer; TV modunu açar. 5. Danışman gerektiğinde durumu değiştirir (İşlemde ↔ Parça bekliyor, İptal); her geçiş zamanı ve yapanıyla kaydedilir. 6. Üst çubuktaki zil bildirim listesini açar: müşteri kararı geldi, müşteri linki açıldı, randevudaki araç geldi. |
| **Alternatif ve hata akışları** | 2a. Birim fiyat, miktar ya da süre sınır dışında: reddedilir. 2b. Onaylı ya da ertelenmiş kalemi düzenleme veya silme: reddedilir. 2c. Paket Açık'tan sonra eklenir: kalemleri önerildi başlar ve müşteri onayı ister (BR-09). 5a. İzin verilmeyen geçiş (ör. Açık → Teslim edildi): reddedilir. 5b. İptal: gerekçe zorunlu; Onay bekliyor durumunda yalnız onaylı kalem yoksa. 4a. Söz verilen zaman geçti: kart ve iş emri "gecikti" metniyle gösterilir. 4b. TV modu: salt okunur, tutar yok, kendiliğinden yenilenir. 3a. Müşteri linki açtı ama karar gelmedi: "Müşteri linki açtı" bildirimi ve "Hatırlatma gönder" görünür; hatırlatma metni K2'ye göre WhatsApp düğmesiyle ya da "Metni kopyala" ile verilir. |
| **Son koşul** | İş emrinin kalemleri ve toplamı doğru; durum geçmişi kayıtlı. |
| **Kurallar** | BR-01, BR-02, BR-03, BR-09, BR-11, BR-12, BR-15, BR-16, BR-25 · KT-4 (ödeme durumu gösterimi) |
| **Ekranlar** | S5 İş emri detayı, S1 Atölye panosu (TV modu dahil), üst çubuk bildirim listesi (tasarım bekliyor) |
| **Kalite odağı** | Fonksiyonel doğruluk: tutar ve KDV (NFR-08); güvenilirlik: durum makinesi (NFR-07); erişilebilirlik: renk tek bilgi kaynağı değil (NFR-10) |
| **Test fikirleri** | Tutar ve yuvarlama (senaryo tutarları, 0,33 × 1.001 TL); KDV oranlarının her biri; sınır değerler (0, 1, 1.000.000, 1.000.001 TL; 0,00 / 0,01 / 1.000 / 1.000,01 miktar); durum geçiş tablosunun tüm izinli ve izinsiz geçişleri; "gecikti" sınırı (söz verilen zamandan 1 sn önce ve sonra); onaylı kalemi düzenleme; paketin Açık'ta ve Teşhis'te eklenmesi; pano süzgeçleri; TV modunda tutar ve düğme olmaması; bildirim olayları. |

## UC-05 · Teknisyen: işlerim ve bulgu kaydı

| Alan | İçerik |
|---|---|
| **Aktör** | Teknisyen |
| **Hikâye** | M5, M6 |
| **Ön koşul** | Teknisyen girişli; kendisine atanmış iş emri var. |
| **Ana akış** | 1. Teknisyen telefonda ya da tablette "İşlerim"i açar; kendisine atanmış, kapanmamış iş emirleri söz verilen saate göre sıralı gelir. "Bugün" ya da "Tümü" seçer; her işte ilerleme yazar. 2. Bir işi açar (S20); şikâyeti, kabul fotoğraflarını ve onaylı kalemleri fiyatsız görür. İş sayacını başlatır ve duraklatır (BR-24). Biten onaylı kalemi "yapıldı" işaretler. 3. Bulgu ekler: kontrol maddesi, renk (yeşil, sarı, kırmızı), not (hazır notlardan da seçebilir), fotoğraf. 4. Bulguya bağlı kalem önerir: işçilik (açıklama, tahmini süre) ya da parça (ad, miktar, birim); fiyat girmez. Kalemler **önerildi** durumunda oluşur ve danışmanın iş emrinde görünür. 5. Ek iş yoksa "Ek iş yok" ile iş emrini İşlemde'ye alır; işler bitince "İşler bitti" ile Teslime hazır'a alır. |
| **Alternatif ve hata akışları** | 3a. Sarı ya da kırmızı bulguda not veya fotoğraf eksik: kaydedilemez. 1a. Başka teknisyenin iş emri: listede görünmez, doğrudan bağlantı ya da kimlikle de açılamaz. 5a. Parça yok: İşlemde → Parça bekliyor; parça gelince geri İşlemde. 5b. Onay bekleyen kalem varken "İşler bitti" yapılamaz (iş emri Onay bekliyor'dadır). 2a. Başka bir işte sayaç başlatılır: çalışan sayaç duraklar. 2b. Bağlantı yok: UC-14. |
| **Son koşul** | Bulgular ve önerilen kalemler iş emrinde; danışman fiyatlandırıp onay isteyebilir (UC-06). |
| **Kurallar** | BR-12, BR-13, BR-24 |
| **Ekranlar** | S7 Teknisyen: İşlerim, S20 İş detayı (A2), S8 Teknisyen: Bulgu ekle |
| **Kalite odağı** | Kullanılabilirlik: mobilde bulgu kaydı 1 dakikanın altında (NFR-09, NFR-10); güvenlik: teknisyenler arası yetki ayrımı (NFR-04) |
| **Test fikirleri** | Başka teknisyenin iş emrine kimlikle erişim; renk × not × fotoğraf karar tablosu; 360 px genişlikte kullanım; teknisyenin yapabildiği ve yapamadığı geçişler; teknisyenin fiyat girme denemesi; iki işte sayaç; ilerleme oranı; teknisyen yanıtlarında fiyat alanı olmaması. |

## UC-06 · Ek iş onayı

| Alan | İçerik |
|---|---|
| **Aktör** | Danışman; araç sahibi; Sistem |
| **Hikâye** | M7, M8 |
| **Ön koşul** | İş emrinde **önerildi** durumunda en az bir kalem var. |
| **Ana akış** | 1. Danışman önerilen kalemlerin fiyatını girer (saat ücreti ve KDV oranı servis varsayılanından gelir). 2. "Onay iste" der; sistem iş emrinin müşteri linkini (yoksa) üretir, hazır mesaj metnini (servis adı, plaka, link) gösterir ve iş emrini **Onay bekliyor**'a alır. 3. Danışman "WhatsApp'ta aç" ile WhatsApp'ı bu metinle açar ve kendisi gönderir; "Metni kopyala" ile SMS'e de yapıştırabilir (K2). 4. Araç sahibi linki telefonda açar (giriş yok); sistem açılma zamanını kaydeder. Araç sahibi şikâyetini, bulguları (renk metni ve fotoğraflarla) ve her bulguya bağlı önerilen kalemleri fiyatlarıyla görür. 5. Her kalem için "Onayla" ya da "Şimdilik değil" seçer; sayfa onaylanan toplamı gösterir. 6. Adını yazar, beyanı onaylar, imza alt sayfasında (S9b) imzasını çizer ve gönderir. 7. Sistem tek işlemde kalemleri onaylandı ya da ertelendi yapar ve onay kaydını (zaman, ad, kanal, onaylanan toplam, imza) oluşturur; onaylı kalem varsa iş emrini **İşlemde**'ye alır. 8. Araç sahibi teşekkür mesajını görür; danışman sonucu iş emrinde görür. |
| **Alternatif ve hata akışları** | 2a. Fiyatı eksik kalem var ya da önerilen kalem yok: onay istenemez. 4a. Link geçersiz ya da iş emri kapanmış: yalnız genel mesaj ve servis telefonu; iş emri bilgisi gösterilmez. 5a. Karar verilmemiş kalem varken gönderilemez. 6b. İmza alanı boş ya da imza yalnız bir dokunuş: gönderilemez; "İmza alanı boş. İmzanızı çizin." mesajı. 6a. Aynı sayfa ikinci kez gönderilirse (çift tıklama, geri tuşu): hiçbir şey değişmez; "Kararınız alındı" mesajı. 7a. Tüm kalemler ertelendi ve iş emrinde onaylı kalem yok: iş emri Onay bekliyor'da kalır. Danışman müşteriyle konuşur. Danışman "Durumu değiştir"de "Onay isteğini geri çek (Teşhis'e dön)" der ve iş emri Teşhis'e döner (BR-12). Önerilen ve ertelenen kalemler olduğu gibi kalır; teknisyen bulgu ve öneri ekler, danışman yeni öneri yapar. Yeni "Onay iste" aynı linki kullanır ve 2a denetiminden yeniden geçer. Danışman iş emrini İptal'e (araç iade) de alabilir. 3a. Müşteri kararını telefonda verirse danışman kararları kalem bazında işler; onay kaydının kanalı "telefon" olur ve imza alınmaz (FR-13). 4b. Link açıldı, karar gelmedi: danışman UC-04'teki "Hatırlatma gönder"i kullanır. 2b. İş emri İşlemde iken yeni ek iş çıkarsa aynı link, yeni önerilen kalemlerle kullanılır. 2c. Müşteri karar vermeden istek düzeltilecek (ör. yanlış fiyat): danışman onay isteğini 7a'daki gibi geri çeker. Linkteki karar eylemleri kapanır; bu sırada gönderilen karar "Bu iş emri şu anda onay beklemiyor." mesajını alır. 2d. Önerilecek kalem yok, iş emri açık ve müşteri linki var: danışman "Linki göster" ile aynı linki ve hazır mesajı yeniden alır; durum değişmez. Sunucunun link anahtarı değişince eski linkler geçersizleşir; danışman yeni linki "Linki göster" ya da "Onay iste" ile alır. 5b. Sayfa açıldıktan sonra teklif değişti (istek geri çekilip yeniden istendi ya da 2b'de yeni kalem eklendi): karar kaydedilmez. Sayfa "Sayfadaki kalemler değişti. Sayfayı yenileyip yeniden karar verin." der. Telefonla karar penceresinde de aynı kural geçerlidir. |
| **Son koşul** | Her önerilen kalemin kararı kayıtlı; onaylanan tutar anlık kopya olarak saklı. |
| **Kurallar** | BR-09, BR-10, BR-11, BR-12, BR-22 |
| **Ekranlar** | S5 İş emri detayı (onay iste), S9 Müşteri: Onay sayfası, S9b İmza alt sayfası |
| **Kalite odağı** | Güvenlik: tahmin edilemez link ve en az kişisel veri (NFR-05, NFR-12); güvenilirlik: tek işlem ve idempotent gönderim (NFR-07); kullanılabilirlik: müşteri yardımsız karar verir (NFR-09) |
| **Test fikirleri** | Rastgele, geçersiz ve kapanmış anahtarın aynı genel mesajı alması; çift gönderim; onaydan sonra fiyat değiştirme denemesi; karar kombinasyonları ve sonuç durumu (karar tablosu); telefonla kayıt; aynı linkte ikinci onay isteği; kullanılabilirlik testi görev 3. |

## UC-07 · Teslim ve kapanış

| Alan | İçerik |
|---|---|
| **Aktör** | Danışman; araç sahibi (teslim alan); Sistem |
| **Hikâye** | M10, S4 |
| **Ön koşul** | İş emri **Teslime hazır** durumunda. |
| **Ana akış** | 1. Danışman kapanış ekranını açar; sistem kontrol listesini gösterir: önerilen kalem kalmadı, durum Teslime hazır, çıkış km, teslim alanın adı, beyanı ve imzası. 2. Danışman çıkış km'sini ve isteğe bağlı sonraki bakım km'sini ve tarihini girer (BR-26). 3. Teslim alan adını yazar, beyanı onaylar ve imza penceresinde imzasını çizer. 4. Danışman iş emrini kapatır. 5. Sistem servis fişini onaylı kalemlerden üretir (yapılan işler, matrah, KDV, toplam, giriş ve çıkış km, sonraki bakım, teslim zamanı), iş emrini **Teslim edildi**'ye alır, iş emrini ve fişi kilitler, linkteki onay eylemlerini kapatır. 6. Servis fişi ekranda görünür ve tarayıcıdan yazdırılabilir. 7. Danışman tahsilata ve faturaya geçer (UC-09). |
| **Alternatif ve hata akışları** | 1a. Kontrol listesinde eksik madde var: kapatma yapılamaz, eksik madde gösterilir. 2a. Çıkış km < giriş km: reddedilir. 2b. Sonraki bakım km'si çıkış km'sinden büyük değil ya da tarihi teslim gününden sonra değil: reddedilir. 3a. İmza alanı boş: kapatma yapılamaz. 5a. Kapanıştan sonra kalem ya da fiş düzenleme: reddedilir. 5b. Ertelenen kalemler fişe girmez; araç kartında "ertelenen işler" arasında görünür. 5c. Açık bakiye kapanışı engellemez (BR-14). |
| **Son koşul** | Kilitli ve imzalı servis fişi; araç geçmişinde kapanmış iş emri; linkte yalnız teslim özeti ve fatura, 30 gün (UC-13). |
| **Kurallar** | BR-03, BR-11, BR-14, BR-15, BR-16, BR-22, BR-26 |
| **Ekranlar** | S6 Teslim ve kapanış (imza penceresi dahil), S3 Araç kartı |
| **Kalite odağı** | Bütünlük: kapanış sonrası değiştirilemezlik; fonksiyonel doğruluk: fiş toplamı onaylı kalemlerin toplamına eşit (NFR-08); güvenilirlik: kapanış tek işlem (NFR-07) |
| **Test fikirleri** | Kontrol listesi karar tablosu (imza satırı dahil); çıkış km sınır değerleri (giriş km − 1, giriş km); sonraki bakım km sınırı (çıkış km, çıkış km + 1); kapanış sonrası düzenleme; fiş toplamı = onaylı kalemler; ertelenen kalemin fişe girmemesi; kapanıştan sonra linkte onay eylemlerinin reddedilmesi. |

## UC-08 · Randevu takvimi

| Alan | İçerik |
|---|---|
| **Aktör** | Danışman; Sistem |
| **Hikâye** | S3 |
| **Ön koşul** | Danışman ya da yönetici olarak oturum açık. |
| **Ana akış** | 1. Danışman Randevular ekranını açar; takvim gün ya da hafta görünümünde, 30 dakikalık dilimlerle gelir. 2. "Yeni randevu" ile aracı plakayla bulur, boş ya da dolu bir dilim seçer ve talep notunu yazar. 3. Sistem randevuyu Bekleniyor durumunda kaydeder ve müşteriye gidecek hazır metni gösterir; danışman K2'ye göre gönderir. 4. Randevu günü araç gelince danışman "Geldi · Kabul başlat" der. 5. Sistem randevuyu Geldi yapar ve kabul formunu randevuya bağlı açar (UC-03). |
| **Alternatif ve hata akışları** | 2a. Araç kayıtlı değil: hızlı araç kaydına geçilir (UC-02), sonra randevuya dönülür. 2b. Başlangıç :00 ya da :30 değil ya da geçmişte: reddedilir. 4a. Başlangıç saati geçti, araç gelmedi: randevu "Gecikti" metniyle görünür. 4b. Danışman "Gelmedi" der: yalnız başlangıçtan sonra. 4c. Aracın açık iş emri var: kabul başlatılamaz (UC-03 1a). 2c. Başlamamış randevu değiştirilir ya da silinir. |
| **Son koşul** | Randevu takvimde; araç geldiyse kabul belgesine bağlı. |
| **Kurallar** | BR-15, BR-16, BR-19 |
| **Ekranlar** | S11 Randevular (Gün, Hafta, Yeni randevu, Durumlar) |
| **Kalite odağı** | Fonksiyonel doğruluk: dilim ve saat dilimi hesabı; kullanılabilirlik: doluluk bir bakışta görünür |
| **Test fikirleri** | :00, :15, :30 başlangıç; gün sınırında (23:30) randevu; İstanbul saatiyle UTC dönüşümü; "Gecikti" sınırı (başlangıçtan 1 sn önce ve sonra); başlangıçtan önce "Gelmedi" denemesi; bir randevunun ikinci kez kabule bağlanması. |

## UC-09 · Tahsilat ve fatura

| Alan | İçerik |
|---|---|
| **Aktör** | Danışman; servis sahibi (ters kayıt); Sistem; entegratör bağdaştırıcısı (test modu) |
| **Hikâye** | M10, S2 |
| **Ön koşul** | İş emrinde onaylı kalem var. Fatura için iş emri **Teslim edildi** durumunda ve servisin fatura bilgileri girilmiş. |
| **Ana akış** | 1. Danışman "Tahsilat al" der (S13 Tahsilat al ya da S6). Sistem onaylı toplamı, net tahsilatı ve bakiyeyi gösterir. 2. Danışman yöntemi (nakit, kart, havale, çek/senet), tutarı ve çek/senette vade tarihini girer. 3. Sistem tahsilatı kaydeder; bakiyeyi ve ödeme durumunu (KT-4) günceller. 4. Danışman "Fatura oluştur" der. Sistem alıcının TCKN'sini ya da VKN'sini (ve vergi dairesini) ister; kayıtlıysa maskeli gösterir. 5. Sistem bağdaştırıcıya alıcının kayıtlı kullanıcı olup olmadığını sorar ve türü seçer: e-Fatura ya da e-Arşiv. 6. Sistem faturayı servis fişinin onaylı kalemlerinden Taslak olarak üretir: UBL-TR belgesi, PDF, fatura numarası, ETTN. 7. Danışman "Gönder" der; bağdaştırıcı test modunda gönderir ve fatura Gönderildi (test) olur. 8. Fatura PDF'i S13 Fatura detayında ve müşteri linkinde (UC-13) görünür. |
| **Alternatif ve hata akışları** | 2a. Tutar bakiyeyi aşıyor ya da 0: reddedilir. 2b. Çek/senette vade tarihi yok: reddedilir. 3a. Yanlış tahsilat: yönetici gerekçeyle ters kayıt yapar; bakiye geri artar (BR-18). 3b. Aynı tahsilata ikinci ters kayıt: reddedilir. 4a. TCKN ya da VKN geçersiz: alan hatası (BR-20). 4b. Servisin fatura bilgisi eksik: fatura oluşturulamaz, Ayarlar'a bağlantı gösterilir. 6a. İş emrinin faturası zaten var: ikinci fatura oluşturulamaz. 7a. Bağdaştırıcı hata döndü: fatura Hata olur ve hatanın metni görünür; danışman düzeltip yeniden gönderir. 7b. Gönderilmiş faturayı değiştirme: reddedilir. |
| **Son koşul** | Tahsilatlar ve ters kayıtlar silinmez kayıtlı; bakiye doğru; iş emrinin en çok bir faturası var. |
| **Kurallar** | BR-01, BR-16, BR-17, BR-18, BR-20, BR-21 · KT-4 |
| **Ekranlar** | S13 Fatura ve tahsilat (Fatura detayı, Tahsilat al), S6 Teslim ve kapanış |
| **Kalite odağı** | Fonksiyonel doğruluk: bakiye ve fatura toplamı (NFR-08, NFR-16); bütünlük: silinmeyen tahsilat ve değişmeyen fatura (NFR-07); gizlilik: TCKN ve VKN (NFR-17) |
| **Test fikirleri** | KT-4'ün dört sütunu; bakiyenin 1 kuruş altı, eşiti ve 1 kuruş üstü; ters kayıt ve ikinci ters kayıt; danışmanın ters kayıt denemesi; TCKN ve VKN denetim basamağı (geçerli, son hane yanlış, 10 ve 12 hane); kayıtlı ve kayıtsız alıcı; UBL-TR şema doğrulaması; fatura toplamı = fiş toplamı; test modunda dış adrese bağlantı olmaması; maskeleme. |

## UC-10 · Raporlar ve yönetici panosu

| Alan | İçerik |
|---|---|
| **Aktör** | Servis sahibi |
| **Hikâye** | S5 |
| **Ön koşul** | Yönetici olarak oturum açık. |
| **Ana akış** | 1. Yönetici Raporlar ekranını masaüstünde (S12) ya da telefonda (S12m) açar. 2. Tarih aralığını seçer (bugün, bu hafta, bu ay ya da iki tarih). 3. Sistem şunları gösterir: ciro, açık ve geciken iş emri sayısı, ortalama teslim süresi, ek iş onay oranı, teknisyen başına açık iş ve kayıtlı çalışma süresi, açık bakiye (BR-27). 4. Yönetici bir sayıya dokununca o sayının iş emirleri listesi açılır (UC-11). |
| **Alternatif ve hata akışları** | 2a. Aralıkta teslim edilmiş iş emri yok: ciro 0,00 TL ve boş durum metni. 3a. Karar verilmiş kalem yok: onay oranı "—" yazar; 0 yazmaz. 1a. Danışman ya da teknisyen: ekran açılmaz. |
| **Son koşul** | Sayılar kayıtlı veriden hesaplandı; hiçbir sayı saklanmadı. |
| **Kurallar** | BR-03, BR-15, BR-27 |
| **Ekranlar** | S12 Raporlar, S12m Raporlar (telefon) |
| **Kalite odağı** | Fonksiyonel doğruluk: tanımların tek yerde hesaplanması (NFR-08); erişilebilirlik: grafik değerleri metin olarak da var (NFR-10) |
| **Test fikirleri** | Senaryo verisiyle ciro 4.680,00 TL; teslim gününün İstanbul ve UTC günü farklıyken ciro günü; ertelenen ve önerildi kalemin ciroya girmemesi; iptal edilen iş emri; sıfıra bölme (karar yok); rol denetimi; 360 px. |

## UC-11 · Listeler ve müşteri kartı

| Alan | İçerik |
|---|---|
| **Aktör** | Danışman |
| **Hikâye** | M1 |
| **Ön koşul** | Danışman ya da yönetici olarak oturum açık. |
| **Ana akış** | 1. Danışman yan menüden İş emirleri (S14), Araçlar (S15) ya da Müşteriler (S16) listesini açar. 2. Listede arar, süzer ve sayfa değiştirir. İş emri listesi durum, tarih aralığı ve ödeme durumuyla süzülür. 3. Satıra tıklayınca detay açılır: iş emri (S5), araç kartı (S3) ya da müşteri kartı (S16b). 4. Müşteri kartında müşteri bilgisi, TCKN ya da VKN (maskeli), araçları, iş emirleri, toplam bakiye, iletişim ve kampanya izni görünür. Danışman müşteri bilgisini ve izinleri günceller. |
| **Alternatif ve hata akışları** | 2a. Sonuç yok: boş durum metni. 4a. İzin geri alınır: yeni değer ve zamanı kaydedilir; eski izin zamanı geçmişte kalır. 4b. Telefon geçersiz: alan hatası (BR-06). |
| **Son koşul** | Danışman aradığı kaydı açtı; değişen izinler zamanıyla kayıtlı. |
| **Kurallar** | BR-06, BR-07, BR-17, BR-20 |
| **Ekranlar** | S14 İş emirleri, S15 Araçlar, S16 Müşteriler, S16b Müşteri kartı |
| **Kalite odağı** | Kullanılabilirlik: büyük listede arama ve sayfalama; gizlilik: maskeleme (NFR-17) |
| **Test fikirleri** | Sayfa sınırları (ilk, son, boş); süzgeç birleşimleri; teslim edilmiş ve iptal edilmiş iş emirlerinin listede olması; müşteri bakiyesi = iş emri bakiyelerinin toplamı; maskeleme; teknisyenin listeleri açamaması. |

## UC-12 · Hazır paketler ve kontrol maddeleri

| Alan | İçerik |
|---|---|
| **Aktör** | Servis sahibi; kullanımda danışman ve teknisyen |
| **Hikâye** | M4, M6 |
| **Ön koşul** | Yönetici olarak oturum açık. |
| **Ana akış** | 1. Yönetici Ayarlar'da "Paketler ve kontrol maddeleri" sekmesini açar (S17). 2. Paket ekler: ad ve kalem listesi (her kalem işçilik ya da parça; açıklama, süre ya da miktar ve birim, fiyat, KDV oranı). 3. Kontrol maddesi ekler (ör. "Ön balata") ve maddenin hazır notlarını yazar. 4. Danışman iş emrinde paketi seçer (UC-04). Teknisyen bulgu eklerken kontrol maddesini ve hazır notu seçer (UC-05). |
| **Alternatif ve hata akışları** | 2a. Paket kaleminin fiyatı ya da miktarı sınır dışında: reddedilir (BR-02). 2b. Paket değiştirilir ya da pasifleştirilir: daha önce eklenmiş kalemler değişmez (BR-25). 3a. Kontrol maddesi pasifleştirilir: eski bulgular maddenin adını korur; yeni bulguda seçilemez. 1a. Danışman ya da teknisyen: ayar ekranı açılmaz. |
| **Son koşul** | Paketler ve kontrol maddeleri tanımlı; iş emirlerindeki kalemler etkilenmedi. |
| **Kurallar** | BR-02, BR-03, BR-09, BR-25 |
| **Ekranlar** | S17 Ayarlar (Paketler ve kontrol maddeleri), S5 İş emri detayı, S8 Bulgu ekle |
| **Kalite odağı** | Fonksiyonel doğruluk: paketin ayrı kalemlere açılması ve onay kuralı |
| **Test fikirleri** | Açık ve Teşhis'te paket ekleme; paket değişince eski kalemler; pasif paketin seçilememesi; teknisyen yanıtında paket fiyatının olmaması; rol denetimi. |

## UC-13 · Müşteri durum sayfası ve teslim özeti

| Alan | İçerik |
|---|---|
| **Aktör** | Araç sahibi; Sistem |
| **Hikâye** | S1 |
| **Ön koşul** | İş emrinin müşteri linki var. Link UC-06'da onay isteyince ya da danışmanın "Durum linki" eylemiyle üretilir (FR-29). |
| **Ana akış** | 1. Araç sahibi linki açar; sistem açılma zamanını kaydeder. 2. İş emri teslim edilmemişse durum sayfası (S10) gelir: durum adımları, söz verilen teslim zamanı, servis adı ve telefonu. Onay bekleyen kalem varsa sayfa onay bölümüne (UC-06) yönlendirir. 3. İş emri teslim edildiyse teslim özeti (S22) gelir: yapılan işler, toplam, ödeme durumu, sonraki bakım. 4. Fatura varsa araç sahibi PDF'i açar ya da indirir (S22b, S22c). |
| **Alternatif ve hata akışları** | 1a. Link geçersiz, iş emri iptal edilmiş ya da teslimden 30 gün geçmiş: yalnız genel mesaj ve servis telefonu (BR-11). 3a. Teslimden sonra karar gönderimi: reddedilir; onay düğmeleri yoktur. 4a. Fatura henüz yok: "Faturanız hazırlanıyor" metni. |
| **Son koşul** | Araç sahibi durumu, özeti ya da faturayı gördü; açılma zamanı kayıtlı. |
| **Kurallar** | BR-11, BR-20, BR-26 |
| **Ekranlar** | S10 Müşteri: Durum sayfası, S22 Teslim özeti ve fatura, S22b, S22c |
| **Kalite odağı** | Güvenlik: link anahtarı ve süre sınırı (NFR-05); gizlilik: müşteri telefonu yok, TCKN maskeli (NFR-17); kullanılabilirlik: 360 px (NFR-10) |
| **Test fikirleri** | Teslimden 29 gün 23 saat ve 30 gün 1 saniye sonra; iptal edilen iş emri; geçersiz anahtar; teslimden sonra karar gönderimi; sayfada müşteri telefonu olmaması; fatura PDF'inin yalnız kendi linkinden açılması. |

## UC-14 · Teknisyen: çevrimdışı çalışma

| Alan | İçerik |
|---|---|
| **Aktör** | Teknisyen; Sistem (sunucu) |
| **Hikâye** | M5, M6 |
| **Ön koşul** | Teknisyen girişli; iş listesi bağlantı varken telefona alınmış. |
| **Ana akış** | 1. Bağlantı kesilir; ekranda çevrimdışı göstergesi çıkar (S21). 2. Teknisyen bulgu ve fotoğraf ekler, iş sayacını başlatır ya da duraklatır, onaylı kalemi "yapıldı" işaretler. Telefon her işlemi benzersiz bir anahtarla kuyruğa alır. 3. Bekleyen öğe sayısı göstergede görünür. 4. Bağlantı gelince telefon kuyruğu sırayla gönderir. 5. Sunucu her öğeyi KT-5'e göre işler; kaydedilen öğe kuyruktan çıkar. |
| **Alternatif ve hata akışları** | 2a. Durum geçişi düğmesi çevrimdışıyken kapalıdır; "Bağlantı gerekiyor" yazar. 4a. Gönderim yarıda kesilir: öğe kuyrukta kalır ve yeniden gönderilir; sunucu kaydedilmiş anahtarı ikinci kez işlemez. 5a. Sunucu öğeyi reddeder (iş başka teknisyende ya da iş emri başka durumda): öğe nedeniyle telefonda kalır (S21 durumları). Teknisyen "Danışmanı ara" (servis telefonunu arar), "Yeniden dene" ya da "Telefondan sil" seçer. "Yeniden dene" iş listesini yeniler, öğeye güncel atama kimliğini yazar ve öğeyi kuyruğun sonuna alır; sunucu öğeyi yeniden değerlendirir (KT-5). 5c. İş başka teknisyene geçer ya da iptal edilir: sunucu çalışan sayacı kendisi duraklatır (BR-24). 5b. "Telefondan sil": onay penceresi çıkar; onaylanmazsa öğe kalır. 1a. Uygulama kapanıp açılır: kuyruk durur. |
| **Son koşul** | Her öğe ya sunucuda bir kez kayıtlı ya da nedeniyle telefonda; kendiliğinden silinen öğe yok. |
| **Kurallar** | BR-12, BR-13, BR-15, BR-23, BR-24 · KT-5 |
| **Ekranlar** | S21 – S21e Çevrimdışı, S7, S8, S20 |
| **Kalite odağı** | Güvenilirlik: veri kaybı yok ve tek etki (NFR-15); güvenlik: sunucu son karar verici (NFR-04) |
| **Test fikirleri** | KT-5'in beş sütunu; aynı öğenin iki kez gönderimi; gönderim sırasında bağlantı kesilmesi; iş başka teknisyene atanınca red; iş emri Teslim edildi olunca red; tarayıcı yeniden açılınca kuyruk; "Telefondan sil" onayı; biçimsel model (ADR-019). |

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 24.11.2026 | İlk taslak: 7 use case, diyagram, özet tablo |
| v0.2 | 04.12.2026 | Test fikirlerinin nereye dönüşeceği doğrulama çerçevesine göre güncellendi (TC listesi kaldırıldı) |
| v0.3 | 06.12.2026 | Kapsam Figma tasarımına genişledi ([gereksinimler](gereksinimler.md), K9). UC-01 – UC-07 genişledi: fatura bilgileri, araç kartı sekmeleri ve plaka ile sahip değişikliği, kabulde altı açı, imza, taslak ve randevu bağı, paketler, pano süzgeçleri ve TV modu, bildirimler, iş sayacı, link açılma zamanı, sonraki bakım. Ekran kodları tasarım özetindeki S kodlarına geçti. UC-08 – UC-14 eklendi. |
| v0.4 | 06.12.2026 | UC-14, çevrimdışı modelin bulgularına göre güncellendi ([gereksinimler](gereksinimler.md) v0.7): sunucu yalnız kaydedilmiş anahtarı ikinci kez işlemez; "Yeniden dene" güncel atama kimliğiyle kuyruğun sonuna alır; sunucu çalışan sayacı duraklatır |
| v0.5 | 07.12.2026 | UC-01, K9 kararıyla Figma öğelerine genişledi: il ve ilçe, teslim sözü varsayılanı, sıradaki iş emri numarası, son kaydeden, uzmanlık, son giriş ve yeniden etkinleştirme; 2b akışı ve BR-28, BR-29 eklendi |
| v0.6 | 07.12.2026 | UC-06, koddaki değişikliklerle: 7a'da danışman onay isteğini geri çeker ve iş emri Teşhis'e döner (önceki metinde danışman yeni öneri yapamıyordu). 2a önerilen kalem yokken de reddeder. 2c (isteği karar gelmeden geri çekme), 2d ("Linki göster") ve 5b (eski sayfanın kararı kaydedilmez) eklendi; 6b tek dokunuşu da boş imza sayar |
