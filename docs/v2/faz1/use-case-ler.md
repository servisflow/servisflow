# Faz 1 · Use case'ler

> **Durum:** v0.2 taslak · 04.12.2026 · ekip incelemesi bekliyor
>
> Ders yönergesi kişi başına en az bir use case istiyor; 7 kişilik ekip için 7 use case tanımlandı. **Sahipler ekip tarafından atanacak;** v1 sahipliğinden devam eden öneri [ekip-ve-roller.md](ekip-ve-roller.md)'de. Gereksinim, kural ve rol tanımları için [gereksinimler.md](gereksinimler.md).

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

    Y --> U1
    D --> U2
    D --> U3
    D --> U4
    D --> U6
    D --> U7
    T --> U5
    A --> U6
    S -.-> U3
    S -.-> U4
    S -.-> U6
    S -.-> U7
```

Yönetici, danışmanın yapabildiği her şeyi de yapabilir; diyagramda okunurluk için yalnız UC-01'e bağlandı. Kesikli oklar sistemin otomatik adımlarını (zaman damgası, link üretimi, tutar hesabı, durum geçişi) gösterir.

## Özet

| UC | Ad | Hikâyeler | FR | Birincil aktör | Kalite odağı (ISO/IEC 25010) | Sahip |
|---|---|---|---|---|---|---|
| UC-01 | Giriş, servis ayarları ve personel | M11 | FR-01, FR-02 | Servis sahibi | Güvenlik | — |
| UC-02 | Araç bulma, hızlı kayıt ve araç kartı | M1, M2 | FR-03, FR-04, FR-15 | Danışman | Fonksiyonel doğruluk, performans | — |
| UC-03 | Dijital araç kabulü | M3 | FR-05 | Danışman | Bütünlük, kullanılabilirlik | — |
| UC-04 | İş emri, kalemler ve atölye panosu | M4, M9 | FR-06, FR-07, FR-08 | Danışman | Fonksiyonel doğruluk, güvenilirlik | — |
| UC-05 | Teknisyen: işlerim ve bulgu kaydı | M5, M6 | FR-09, FR-10 | Teknisyen | Kullanılabilirlik, güvenlik | — |
| UC-06 | Ek iş onayı | M7, M8 | FR-11, FR-12, FR-13 | Danışman, araç sahibi | Güvenlik, güvenilirlik, kullanılabilirlik | — |
| UC-07 | Teslim ve kapanış | M10 | FR-14, FR-15 | Danışman | Bütünlük, fonksiyonel doğruluk | — |

Test fikirleri, use case'in testlerine ve özellik haritasındaki dosyasına girdi olur ([doğrulama çerçevesi](../faz2/dogrulama-cercevesi.md), Bölüm 3.3 ve 3.6).

---

## UC-01 · Giriş, servis ayarları ve personel

| Alan | İçerik |
|---|---|
| **Aktör** | Servis sahibi (yönetici); giriş adımında tüm personel |
| **Hikâye** | M11 |
| **Ön koşul** | Kurulum betiğiyle servis kaydı ve ilk yönetici hesabı oluşturulmuş. |
| **Ana akış** | 1. Personel kullanıcı adı ve parolasını girer; sistem Argon2id özetini doğrular ve rolüne göre ilk ekranı açar (yönetici ve danışman: atölye panosu, teknisyen: işlerim). 2. Yönetici Ayarlar'da servis bilgilerini (ad, telefon, adres) ve varsayılanları (saat ücreti, KDV oranı) günceller. 3. Yönetici personel ekler: ad, kullanıcı adı, rol, geçici parola. 4. Yeni personel ilk girişte parolasını değiştirir. 5. Yönetici gerektiğinde rolü değiştirir ya da personeli pasifleştirir. |
| **Alternatif ve hata akışları** | 1a. Yanlış kullanıcı adı ya da parola: ikisi için de aynı genel mesaj. 3 ardışık hatalı denemeden sonra CAPTCHA istenir. 1b. Pasif personel giriş yapamaz; açık oturumu bir sonraki işlemde sonlanır. 3a. Kullanıcı adı zaten var: reddedilir. 5a. Son aktif yönetici pasifleştirilemez. Her adımda: rolünün yetkisi olmayan ekran ya da işlem reddedilir. |
| **Son koşul** | Personel yalnız rolüne açık ekranlara ve işlemlere erişir. |
| **Kurallar** | BR-16 · Rol ve yetki matrisi |
| **Ekranlar** | P1 Giriş, P11 Ayarlar |
| **Kalite odağı** | Güvenlik: özgünlük, gizlilik (NFR-03, NFR-04, NFR-06) |
| **Test fikirleri** | Rol × eylem matrisinin her hücresi (izinli/izinsiz); pasif kullanıcı girişi; son yöneticiyi pasifleştirme; veritabanında düz metin parola olmaması; CAPTCHA eşiği (2. ve 3. hatalı deneme); var olan ve olmayan kullanıcı adında aynı hata mesajı. |

## UC-02 · Araç bulma, hızlı kayıt ve araç kartı

| Alan | İçerik |
|---|---|
| **Aktör** | Danışman |
| **Hikâye** | M1, M2 |
| **Ön koşul** | Danışman ya da yönetici olarak oturum açık. |
| **Ana akış** | 1. Danışman arama kutusuna plaka, şasi numarasının son 6 hanesi, telefon ya da müşteri adı yazar. 2. Sistem girdiyi normalize eder; eşleşen araçları eşleşme nedeniyle listeler. 3. Danışman aracı seçer; araç kartı açılır: araç bilgisi, sahibi, geçmiş iş emirleri, ertelenen kalemler. 4. Danışman "Kabul başlat" ile UC-03'e geçer. |
| **Alternatif ve hata akışları** | 2a. Sonuç yok: sistem "Yeni araç kaydı" önerir; girdi plaka biçimindeyse plaka alanı dolu gelir. 2b. Hızlı kayıt: plaka (Türk ya da yabancı), marka, model; isteğe bağlı şasi, model yılı, renk; sahip kayıtlı müşterilerden seçilir ya da yeni müşteri (ad, telefon, tür, iletişim izni) girilir; kayıttan sonra kabul formu bu araçla açılır. 2c. Plaka ya da şasi zaten kayıtlı: kayıt reddedilir, mevcut araç kartına bağlantı gösterilir. 2d. Geçersiz Türk plakası, şasi ya da telefon: alan bazında hata. |
| **Son koşul** | Araç kayıtlı ve araç kartı açık. |
| **Kurallar** | BR-04, BR-05, BR-06, BR-07, BR-16 |
| **Ekranlar** | S2 Genel arama, P4 Hızlı araç kaydı, S3 Araç kartı |
| **Kalite odağı** | Fonksiyonel doğruluk ve veri bütünlüğü; performans (NFR-11) |
| **Test fikirleri** | Plaka yazımı denklik sınıfları ("34abc123", "34 ABC 123", "34 abc 123"); Türkçe harf dönüşümü (i/İ, ı/I); il kodu sınırları (00, 01, 81, 82); yabancı plaka; aynı plaka iki kez; şasi 16/17/18 karakter ve I/O/Q; telefon biçimleri; 10.000 araçlık veride arama süresi. |

## UC-03 · Dijital araç kabulü

| Alan | İçerik |
|---|---|
| **Aktör** | Danışman; araç sahibi (yanında, beyan verir); Sistem |
| **Hikâye** | M3 |
| **Ön koşul** | Araç kayıtlı; aracın açık iş emri yok. |
| **Ana akış** | 1. Danışman araç kartından kabulü başlatır. 2. Giriş km'sini ve müşterinin şikâyetini yazar. 3. Ön, arka, sol ve sağ fotoğraflarını, varsa hasar fotoğrafını yükler (tablette kamerayla). 4. Teslim edenin adını yazar; araç sahibi kabul beyanını onaylar. 5. Danışman kaydeder. 6. Sistem teslim zamanını atar, kabul belgesini kilitler ve iş emrini **Açık** durumunda açar (UC-04'e geçilir). |
| **Alternatif ve hata akışları** | 2a. Km aracın son km'sinden düşük: sistem uyarır ve gerekçe ister (ör. gösterge değişimi). 3a. Zorunlu açı eksik: kaydedilemez, eksik açılar gösterilir. 3b. Dosya türü ya da boyutu uygun değil: reddedilir. 1a. Aracın açık iş emri var: kabul başlatılamaz, açık iş emrine bağlantı gösterilir. 6a. Kayıttan sonra düzeltme gerekirse kabul belgesi değişmez; düzeltme iş emrine not olarak yazılır. |
| **Son koşul** | Kilitli kabul belgesi ve ona bağlı Açık iş emri. |
| **Kurallar** | BR-08, BR-15, BR-16 |
| **Ekranlar** | S4 Araç kabul formu |
| **Kalite odağı** | Bütünlük: kabul belgesinin değiştirilemezliği ve kanıt değeri; kullanılabilirlik: kabul 3 dakikanın altında (NFR-09); fotoğraf gizliliği (NFR-12) |
| **Test fikirleri** | Km sınır değerleri (0, son km − 1, son km, 2.000.000, 2.000.001); eksik açı kombinasyonları; kilitli belgeyi düzenleme denemesi; açık iş emri varken ikinci kabul; sabit saatle teslim zamanı; EXIF konum bilgisinin silinmesi. |

## UC-04 · İş emri, kalemler ve atölye panosu

| Alan | İçerik |
|---|---|
| **Aktör** | Danışman; Sistem |
| **Hikâye** | M4, M9 |
| **Ön koşul** | Kabulden açılmış iş emri var. |
| **Ana akış** | 1. Danışman iş emrini açar; söz verilen teslim zamanını girer ve teknisyen atar. Teşhis gerekiyorsa iş emri **Teşhis**'e, periyodik bakımsa ("teşhis gerekmiyor") **İşlemde**'ye geçer. 2. Danışman müşterinin kabulde istediği işleri kalem olarak ekler: işçilik (açıklama, süre, saat ücreti, KDV oranı) ya da parça (ad, miktar, birim, birim fiyat, KDV oranı); bu kalemler onaylı başlar. 3. Sistem kalem matrahını, KDV'yi ve iş emri toplamını hesaplayıp gösterir. 4. Danışman atölye panosunda kapanmamış iş emirlerini durum kolonlarında izler; kartta plaka, araç, teknisyen ve söz verilen saat yazar. 5. Danışman gerektiğinde durumu değiştirir (İşlemde ↔ Parça bekliyor, İptal); her geçiş zamanı ve yapanıyla kaydedilir. |
| **Alternatif ve hata akışları** | 2a. Birim fiyat, miktar ya da süre sınır dışında: reddedilir. 2b. Onaylı ya da ertelenmiş kalemi düzenleme veya silme: reddedilir. 5a. İzin verilmeyen geçiş (ör. Açık → Teslim edildi): reddedilir. 5b. İptal: gerekçe zorunlu; Onay bekliyor durumunda yalnız onaylı kalem yoksa. 4a. Söz verilen zaman geçti: kart ve iş emri "gecikti" metniyle gösterilir. |
| **Son koşul** | İş emrinin kalemleri ve toplamı doğru; durum geçmişi kayıtlı. |
| **Kurallar** | BR-01, BR-02, BR-03, BR-09, BR-12, BR-15, BR-16 |
| **Ekranlar** | S5 İş emri detayı, S1 Atölye panosu |
| **Kalite odağı** | Fonksiyonel doğruluk: tutar ve KDV (NFR-08); güvenilirlik: durum makinesi (NFR-07); erişilebilirlik: renk tek bilgi kaynağı değil (NFR-10) |
| **Test fikirleri** | Tutar ve yuvarlama (senaryo tutarları, 0,33 × 1.001 TL); KDV oranlarının her biri; sınır değerler (0, 1, 1.000.000, 1.000.001 TL; 0,00 / 0,01 / 1.000 / 1.000,01 miktar); durum geçiş tablosunun tüm izinli ve izinsiz geçişleri; "gecikti" sınırı (söz verilen zamandan 1 sn önce ve sonra); onaylı kalemi düzenleme. |

## UC-05 · Teknisyen: işlerim ve bulgu kaydı

| Alan | İçerik |
|---|---|
| **Aktör** | Teknisyen |
| **Hikâye** | M5, M6 |
| **Ön koşul** | Teknisyen girişli; kendisine atanmış iş emri var. |
| **Ana akış** | 1. Teknisyen telefonda ya da tablette "İşlerim"i açar; kendisine atanmış, kapanmamış iş emirleri söz verilen saate göre sıralı gelir. 2. Bir işi açar; şikâyeti ve kabul fotoğraflarını görür. 3. Bulgu ekler: renk (yeşil, sarı, kırmızı), not, fotoğraf. 4. Bulguya bağlı kalem önerir: işçilik (açıklama, tahmini süre) ya da parça (ad, miktar, birim); fiyat girmez. Kalemler **önerildi** durumunda oluşur ve danışmanın iş emrinde görünür. 5. Ek iş yoksa "Ek iş yok" ile iş emrini İşlemde'ye alır; işler bitince "İşler bitti" ile Teslime hazır'a alır. |
| **Alternatif ve hata akışları** | 3a. Sarı ya da kırmızı bulguda not veya fotoğraf eksik: kaydedilemez. 1a. Başka teknisyenin iş emri: listede görünmez, doğrudan bağlantı ya da kimlikle de açılamaz. 5a. Parça yok: İşlemde → Parça bekliyor; parça gelince geri İşlemde. 5b. Onay bekleyen kalem varken "İşler bitti" yapılamaz (iş emri Onay bekliyor'dadır). |
| **Son koşul** | Bulgular ve önerilen kalemler iş emrinde; danışman fiyatlandırıp onay isteyebilir (UC-06). |
| **Kurallar** | BR-12, BR-13 |
| **Ekranlar** | S7 Teknisyen: İşlerim, A2 İş detayı, S8 Teknisyen: Bulgu ekle |
| **Kalite odağı** | Kullanılabilirlik: mobilde bulgu kaydı 1 dakikanın altında (NFR-09, NFR-10); güvenlik: teknisyenler arası yetki ayrımı (NFR-04) |
| **Test fikirleri** | Başka teknisyenin iş emrine kimlikle erişim; renk × not × fotoğraf karar tablosu; 360 px genişlikte kullanım; teknisyenin yapabildiği ve yapamadığı geçişler; teknisyenin fiyat girme denemesi. |

## UC-06 · Ek iş onayı

| Alan | İçerik |
|---|---|
| **Aktör** | Danışman; araç sahibi; Sistem |
| **Hikâye** | M7, M8 |
| **Ön koşul** | İş emrinde **önerildi** durumunda en az bir kalem var. |
| **Ana akış** | 1. Danışman önerilen kalemlerin fiyatını girer (saat ücreti ve KDV oranı servis varsayılanından gelir). 2. "Onay iste" der; sistem iş emrinin müşteri linkini (yoksa) üretir, hazır mesaj metnini (servis adı, plaka, link) gösterir ve iş emrini **Onay bekliyor**'a alır. 3. Danışman metni kopyalayıp müşteriye WhatsApp ya da SMS ile kendisi gönderir. 4. Araç sahibi linki telefonda açar (giriş yok); şikâyetini, bulguları (renk metni ve fotoğraflarla) ve her bulguya bağlı önerilen kalemleri fiyatlarıyla görür. 5. Her kalem için "Onayla" ya da "Şimdilik değil" seçer; sayfa onaylanan toplamı gösterir. 6. Adını yazar, beyanı onaylar ve gönderir. 7. Sistem tek işlemde kalemleri onaylandı ya da ertelendi yapar ve onay kaydını (zaman, ad, kanal, onaylanan toplam) oluşturur; onaylı kalem varsa iş emrini **İşlemde**'ye alır. 8. Araç sahibi teşekkür mesajını görür; danışman sonucu iş emrinde görür. |
| **Alternatif ve hata akışları** | 2a. Fiyatı eksik kalem var: onay istenemez. 4a. Link geçersiz ya da iş emri kapanmış: yalnız genel mesaj ve servis telefonu; iş emri bilgisi gösterilmez. 5a. Karar verilmemiş kalem varken gönderilemez. 6a. Aynı sayfa ikinci kez gönderilirse (çift tıklama, geri tuşu): hiçbir şey değişmez; "Kararınız alındı" mesajı. 7a. Tüm kalemler ertelendi ve iş emrinde onaylı kalem yok: iş emri Onay bekliyor'da kalır; danışman müşteriyle konuşup yeni öneri yapar ya da İptal'e (araç iade) alır. 3a. Müşteri kararını telefonda verirse danışman kararları kalem bazında işler; onay kaydının kanalı "telefon" olur (FR-13). 2b. İş emri İşlemde iken yeni ek iş çıkarsa aynı link, yeni önerilen kalemlerle kullanılır. |
| **Son koşul** | Her önerilen kalemin kararı kayıtlı; onaylanan tutar anlık kopya olarak saklı. |
| **Kurallar** | BR-09, BR-10, BR-11, BR-12 |
| **Ekranlar** | S5 İş emri detayı (onay iste), S9 Müşteri: Onay sayfası |
| **Kalite odağı** | Güvenlik: tahmin edilemez link ve en az kişisel veri (NFR-05, NFR-12); güvenilirlik: tek işlem ve idempotent gönderim (NFR-07); kullanılabilirlik: müşteri yardımsız karar verir (NFR-09) |
| **Test fikirleri** | Rastgele, geçersiz ve kapanmış anahtarın aynı genel mesajı alması; çift gönderim; onaydan sonra fiyat değiştirme denemesi; karar kombinasyonları ve sonuç durumu (karar tablosu); telefonla kayıt; aynı linkte ikinci onay isteği; kullanılabilirlik testi görev 3. |

## UC-07 · Teslim ve kapanış

| Alan | İçerik |
|---|---|
| **Aktör** | Danışman; araç sahibi (teslim alan); Sistem |
| **Hikâye** | M10 |
| **Ön koşul** | İş emri **Teslime hazır** durumunda. |
| **Ana akış** | 1. Danışman kapanış ekranını açar; sistem kontrol listesini gösterir: önerilen kalem kalmadı, durum Teslime hazır, çıkış km, teslim alanın adı ve beyanı. 2. Danışman çıkış km'sini girer. 3. Teslim alan adını yazar ve beyanı onaylar. 4. Danışman iş emrini kapatır. 5. Sistem servis fişini onaylı kalemlerden üretir (yapılan işler, matrah, KDV, toplam, giriş ve çıkış km, teslim zamanı), iş emrini **Teslim edildi**'ye alır, iş emrini ve fişi kilitler, müşteri linkini kapatır. 6. Servis fişi ekranda görünür ve tarayıcıdan yazdırılabilir. |
| **Alternatif ve hata akışları** | 1a. Kontrol listesinde eksik madde var: kapatma yapılamaz, eksik madde gösterilir. 2a. Çıkış km < giriş km: reddedilir. 5a. Kapanıştan sonra kalem ya da fiş düzenleme: reddedilir. 5b. Ertelenen kalemler fişe girmez; araç kartında "ertelenen işler" arasında görünür. |
| **Son koşul** | Kilitli servis fişi; araç geçmişinde kapanmış iş emri; müşteri linki geçersiz. |
| **Kurallar** | BR-03, BR-11, BR-14, BR-15, BR-16 |
| **Ekranlar** | S6 Teslim ve kapanış, S3 Araç kartı |
| **Kalite odağı** | Bütünlük: kapanış sonrası değiştirilemezlik; fonksiyonel doğruluk: fiş toplamı onaylı kalemlerin toplamına eşit (NFR-08); güvenilirlik: kapanış tek işlem (NFR-07) |
| **Test fikirleri** | Kontrol listesi karar tablosu; çıkış km sınır değerleri (giriş km − 1, giriş km); kapanış sonrası düzenleme; fiş toplamı = onaylı kalemler; ertelenen kalemin fişe girmemesi; kapanıştan sonra müşteri linkinin genel mesaj vermesi. |

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 24.11.2026 | İlk taslak: 7 use case, diyagram, özet tablo |
| v0.2 | 04.12.2026 | Test fikirlerinin nereye dönüşeceği doğrulama çerçevesine göre güncellendi (TC listesi kaldırıldı) |
