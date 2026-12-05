# Faz 2 · Test planı

> **Durum:** v0.1 taslak · 25.11.2026 · ekip incelemesi bekliyor
>
> Plan, v1'deki gibi ISO/IEC/IEEE 29119-3'ün test planı başlıkları sadeleştirilerek yazıldı. Gereksinim kodları [gereksinimler.md](../faz1/gereksinimler.md)'den, use case'ler [use-case-ler.md](../faz1/use-case-ler.md)'den. Test sonuçları henüz yok; bunlar planlanan senaryolardır.

## 1. Kapsam

| Test edilecek | Test edilmeyecek (gerekçe) |
|---|---|
| BR-01 – BR-16 iş kuralları | Streamlit'in kendi bileşenleri (üçüncü taraf) |
| FR-01 – FR-15 ve UC-01 – UC-07 akışları | WhatsApp ve SMS gönderimi (sistem dışı, K2) |
| NFR-01 – NFR-13 ölçümleri | Yük testi (tek servis, birkaç eşzamanlı kullanıcı) |
| Güvenlik önlemleri ([risk değerlendirmesi](guvenlik-risk.md)) | Sızma testi (ders kapsamı dışında; güvenlik senaryoları ve statik taramayla sınırlı) |
| Kullanılabilirlik ve erişilebilirlik (NFR-09, NFR-10) | Geniş tarayıcı uyumluluğu (masaüstünde güncel Chrome; mobilde 360 px öykünme ve en az bir gerçek telefon) |

## 2. Test seviyeleri

| Seviye | Neyi sınar | Nasıl | Ne zaman |
|---|---|---|---|
| **Birim** | `services` fonksiyonları: doğrulama, normalizasyon, tutar ve KDV, durum geçişleri, yetki denetimi | pytest; sabit saat (`FixedClock`) ve bellekte temiz SQLite | Faz 3, kodla aynı PR'da |
| **Entegrasyon** | `services` ve `repository` birlikte: tekillik kısıtları, koşullu güncellemeler, onay işlemi, dosya saklama | pytest; bellekte SQLite, geçici klasörde fotoğraflar | Faz 3–4 |
| **Sistem** | Uçtan uca akışlar ve ekranlar | Streamlit `AppTest` ile otomatik ve elle senaryo yürütme | Faz 4 |
| **Kabul** | Gerçek kullanıcıya yakın kişilerin görevleri yardımsız tamamlaması | [Kullanılabilirlik testi planı](../05-dogrulama/kullanilabilirlik-testi-plani.md) (5 katılımcı, 5 görev) | Faz 4 |

## 3. Test teknikleri

| Teknik | Uygulandığı yer |
|---|---|
| **Denklik sınıfları** | Plaka, şasi, telefon, arama girdileri, KDV oranları, dosya türleri, link anahtarları |
| **Sınır değer analizi** | Birim fiyat ve miktar, km, plaka uzunluğu, gecikme anı, çıkış km |
| **Durum geçiş testi** | İş emri durumları (16 izinli geçiş), kalem onay durumları, kabul kilidi |
| **Karar tablosu** | Müşteri kararı ve iş emri durumu, bulgu kaydı, kapanış kontrol listesi, rol ve yetki matrisi |
| **Hata tahmini** | Çift gönderim, iki sekmeden aynı işlem, başka kullanıcının kaydına kimlikle erişim, enjeksiyon girdileri |
| **Beyaz kutu (dal kapsaması)** | `services` fonksiyonlarının tüm dalları; `pytest --cov` (satır ve dal) |

## 4. Karar tabloları

**K-A · Müşteri kararından sonra iş emri durumu (UC-06, BR-12) · TC-47**

| Koşul | K1 | K2 | K3 | K4 |
|---|:---:|:---:|:---:|:---:|
| İş emrinde daha önce onaylanmış kalem var mı? | E | E | H | H |
| Bu gönderimde en az bir kalem onaylandı mı? | E | H | E | H |
| **Sonuç** | İşlemde | İşlemde | İşlemde | Onay bekliyor kalır; danışman yeni öneri yapar ya da İptal'e alır |

**K-B · Bulgu kaydı (UC-05, BR-13) · TC-42**

| Koşul | K1 | K2 | K3 | K4 | K5 |
|---|:---:|:---:|:---:|:---:|:---:|
| Renk | Yeşil | Sarı / kırmızı | Sarı / kırmızı | Sarı / kırmızı | Sarı / kırmızı |
| Not var mı? | – | E | E | H | H |
| Fotoğraf var mı? | – | E | H | E | H |
| **Sonuç** | Kaydedilir | Kaydedilir | Red | Red | Red |

**K-C · Kapanış kontrol listesi (UC-07, BR-14) · TC-55**

| Koşul | K1 | K2 | K3 | K4 | K5 |
|---|:---:|:---:|:---:|:---:|:---:|
| Durum Teslime hazır mı? | E | H | E | E | E |
| Önerildi durumunda kalem yok mu? | E | E | H | E | E |
| Çıkış km ≥ giriş km mi? | E | E | E | H | E |
| Teslim alanın adı ve beyanı alındı mı? | E | E | E | E | H |
| **Sonuç** | Kapanır, fiş üretilir | Red | Red | Red | Red |

Her red durumunda eksik madde kullanıcıya gösterilir.

## 5. Test ortamı ve verisi

- **Ortam:** Python 3.11, sabit sürümlü `requirements.txt` ve `requirements-dev.txt`; CI'da Ubuntu, yerelde Windows ve macOS.
- **Veritabanı:** Her test bellekte temiz bir SQLite ile başlar.
- **Zaman:** Servisler saati dışarıdan alır; testlerde `FixedClock` (ör. `2026-11-24 09:00 Europe/Istanbul`).
- **Veri:** Yalnız sentetik müşteri, plaka, telefon ve fotoğraf. NFR-11 için 10.000 araçlık sentetik veri üreten bir yardımcı yazılır; dış kütüphane eklenmez.
- **Fotoğraflar:** Test sırasında üretilen küçük görüntüler; NFR-12 için EXIF'ine sentetik GPS bilgisi yazılmış bir örnek.
- **Mobil:** Tarayıcı geliştirici araçlarında 360 px öykünme ve en az bir gerçek telefon.

## 6. Giriş, çıkış ve askıya alma kriterleri

| Kriter | Tanım |
|---|---|
| **Giriş** | İlgili use case'in gereksinimleri belge kapısından (KK-1) geçmiş; kod çalışıyor ve CI kuruluyor. |
| **Çıkış** | Birim ve entegrasyon: tüm testler geçer, kapsama ≥ %80. Sistem: tüm TC'ler koşulmuş, Kritik ve Yüksek açık hata yok. Kabul: kullanılabilirlik testi eşikleri ölçülmüş; karşılanmayan eşik için iyileştirme kararı yazılı. |
| **Askıya alma** | CI çalışmıyorsa ya da Kritik bir hata bir akışı tamamen engelliyorsa testler durur; hata düzeltilince kaldığı yerden devam edilir. |

## 7. Test senaryoları

| TC | UC | Gereksinim | Teknik | Girdi / koşul | Beklenen | Seviye |
|---|---|---|---|---|---|---|
| TC-01 | UC-01 | FR-01 | Denklik | Doğru kullanıcı adı, yanlış parola | Reddedilir, genel hata mesajı | Birim |
| TC-02 | UC-01 | FR-01 | Denklik | Var olmayan kullanıcı adı | TC-01 ile aynı mesaj | Birim |
| TC-03 | UC-01 | NFR-03 | Beyaz kutu | Kayıtlı personelin veritabanı satırı | Parola özeti `$argon2id$` ile başlar; düz metin yok | Entegrasyon |
| TC-04 | UC-01 | FR-01 | Sınır değer | 2 ve 3 ardışık hatalı giriş; ardından yanlış CAPTCHA ile doğru parola | 2'den sonra CAPTCHA yok, 3'ten sonra var; CAPTCHA yanlışsa doğru parola da kabul edilmez | Birim |
| TC-05 | UC-01 | FR-01 | Kara kutu | Oturum açmadan bir personel sayfası | Giriş ekranı açılır | Sistem |
| TC-06 | UC-01 | FR-02 | Durum geçişi | Personel pasifleştirilir; açık oturumuyla işlem, ardından yeniden giriş dener | İkisi de reddedilir | Entegrasyon |
| TC-07 | UC-01 | NFR-04 | Karar tablosu | Rol ve yetki matrisinin her hücresi | İzinli eylemler çalışır; her izinsiz eylem servis katmanında reddedilir | Entegrasyon |
| TC-08 | UC-01 | FR-02, BR-16 | Sınır değer | Son aktif yöneticiyi pasifleştirme; var olan kullanıcı adıyla personel ekleme | İkisi de reddedilir | Birim |
| TC-09 | UC-01 | FR-02 | Kara kutu | Geçici parolayla ilk giriş | Parola değiştirilmeden başka ekran açılmaz | Sistem |
| TC-10 | UC-02 | FR-03, BR-04 | Denklik | "34abc123", "34 ABC 123", "34 abc 123" ile arama | Üçü de aynı aracı bulur | Entegrasyon |
| TC-11 | UC-02 | BR-04 | Denklik | "34 abi 12"; "34 ŞK 123", "00 AB 123", "82 AB 123", "34 ABCD 12" | İlki `34ABI12` olarak kabul; diğerleri reddedilir | Birim |
| TC-12 | UC-02 | BR-04 | Sınır değer | Yabancı plaka işaretli: 1, 2, 12, 13 karakter | Red, kabul, kabul, red | Birim |
| TC-13 | UC-02 | FR-04, BR-04 | Kara kutu | `34ABC123` kayıtlıyken "34 abc 123" ile yeni kayıt | Reddedilir; mevcut araca bağlantı verilir | Entegrasyon |
| TC-14 | UC-02 | BR-05 | Sınır değer | Şasi 16, 17, 18 karakter; I, O ya da Q içeren 17 karakter; kayıtlı şasi | Red, kabul, red; red; red | Birim |
| TC-15 | UC-02 | BR-06 | Denklik | `0532 123 45 67`, `(532) 123-4567`, `212 123 4567`, `53212`, boş | Kabul (`5321234567`), kabul, red, red, red | Birim |
| TC-16 | UC-02 | FR-03 | Denklik | "ŞÜKRÜ" kaydı "şükrü" ile; telefonla arama; `' OR 1=1 --` ile arama | Kayıt bulunur; müşterinin tüm araçları gelir; enjeksiyon girdisi sonuçsuz döner, hata yok | Entegrasyon |
| TC-17 | UC-02 | FR-03 | Kara kutu | Kayıtsız plakayla arama | "Yeni araç kaydı" önerilir, plaka alanı dolu | Sistem |
| TC-18 | UC-02 | NFR-11 | Performans | 10.000 araçlık veride plaka, telefon ve ad araması | Her arama ≤ 1 sn | Entegrasyon |
| TC-19 | UC-02 | FR-15 | Kara kutu | Üç iş emri ve bir ertelenen kalemi olan araç | İş emirleri yeniden eskiye, kalemleriyle; ertelenen kalem ayrı listede | Entegrasyon |
| TC-20 | UC-02 | BR-07, NFR-12 | Beyaz kutu | Müşteri tablosu ve kayıt formu | TCKN, VKN ve vergi dairesi alanı yok | Entegrasyon |
| TC-21 | UC-03 | BR-08 | Sınır değer | Son km 84.200 olan araçta 84.199 (gerekçesiz), 84.199 (gerekçeli), 84.200, 2.000.000, 2.000.001; yeni araçta −1 ve 0 | Red, kabul, kabul, kabul, red; red, kabul | Birim |
| TC-22 | UC-03 | BR-08 | Karar tablosu | Ön, arka, sol, sağ fotoğraflarından biri ya da birkaçı eksik; hasar fotoğrafı yok | Dört açı tamsa kaydedilir; eksik açı varsa eksikler gösterilerek reddedilir | Birim |
| TC-23 | UC-03 | BR-08 | Durum geçişi | Kayıtlı kabul belgesinde km, şikâyet ya da fotoğraf değiştirme | Reddedilir | Entegrasyon |
| TC-24 | UC-03 | BR-08 | Kara kutu | Açık iş emri olan araca ikinci kabul | Reddedilir; açık iş emrine bağlantı verilir | Entegrasyon |
| TC-25 | UC-03 | FR-05, BR-15 | Beyaz kutu | Sabit saatle kabul kaydı | Teslim zamanı sabit saate eşit (UTC); iş emri Açık durumda açılır | Birim |
| TC-26 | UC-03 | NFR-12 | Beyaz kutu | EXIF'inde GPS bilgisi olan fotoğraf | Saklanan dosyada konum bilgisi yok | Entegrasyon |
| TC-27 | UC-03 | FR-05 | Denklik | JPEG; PNG; PDF; uzantısı `.jpg` yapılmış metin dosyası; boyut sınırının 1 bayt üstü | Kabul, kabul, red, red, red | Birim |
| TC-28 | UC-04 | FR-06, BR-03 | Kara kutu | 1 saat × 1.500 TL işçilik + 1 × 2.400 TL parça, %20 KDV | Matrah 3.900,00; KDV 780,00; toplam 4.680,00 TL | Birim |
| TC-29 | UC-04 | BR-03 | Sınır değer | 0,33 × 1.001 TL, %20 KDV | Matrah 330,33 TL; KDV 66,07 TL | Birim |
| TC-30 | UC-04 | BR-02 | Sınır değer | Birim fiyat 0 / 1 / 1.000.000 / 1.000.001 TL ve 1,5 TL; miktar 0 / 0,01 / 1.000 / 1.000,01 ve 0,001 | Red, kabul, kabul, red, red; red, kabul, kabul, red, red | Birim |
| TC-31 | UC-04 | BR-03 | Denklik | KDV oranı %0, %1, %10, %20 ve %18 | İlk dördü kabul, %18 red | Birim |
| TC-32 | UC-04 | BR-12 | Durum geçişi | 16 izinli geçişin her biri; her durumdan en az bir izinsiz geçiş (ör. Açık → Teslim edildi, Teslim edildi → İşlemde, İptal → Açık) | İzinliler gerçekleşir, izinsizler reddedilir | Birim |
| TC-33 | UC-04 | BR-12, NFR-04 | Karar tablosu | Her geçişi yetkisi olmayan rolle deneme (ör. teknisyenin kapanış yapması) | Reddedilir | Entegrasyon |
| TC-34 | UC-04 | BR-09 | Durum geçişi | Açık durumda kalem ekleme; Teşhis'ten sonra kalem ekleme | İlki onaylı (kanal yüz yüze), ikincisi önerildi başlar | Birim |
| TC-35 | UC-04 | BR-10, BR-16 | Durum geçişi | Onaylı, ertelenmiş ve önerildi kalemi düzenleme ve silme | Onaylı ve ertelenmiş kalemde ikisi de red; önerildi kalem silinir | Birim |
| TC-36 | UC-04 | BR-15 | Sınır değer | Söz verilen zamandan 1 sn önce ve 1 sn sonra (sabit saat) | Önce "gecikti" yok, sonra var | Birim |
| TC-37 | UC-04 | FR-08 | Kara kutu | Her durumda birer iş emri; biri teslim edilmiş, biri iptal | Pano altı kolonu doğru gösterir; teslim edilen ve iptal edilen görünmez | Entegrasyon |
| TC-38 | UC-04 | FR-07 | Kara kutu | Açık → Teşhis → İşlemde geçişleri | Geçmişte üç kayıt; zaman ve yapan personelle | Entegrasyon |
| TC-39 | UC-04 | NFR-07 | Hata tahmini | Aynı geçiş iki sekmeden aynı anda | Bir geçiş gerçekleşir; ikinci istek değişiklik yapmaz | Entegrasyon |
| TC-40 | UC-05 | FR-09 | Kara kutu | Teknisyene atanmış üç açık ve bir kapanmış iş emri; başka teknisyene atanmış bir iş emri | Üç açık iş, söz verilen saate göre; kapanmış ve başkasınınki yok | Entegrasyon |
| TC-41 | UC-05 | NFR-04 | Hata tahmini | Başka teknisyenin iş emrini kimlikle açma, bulgu ekleme, fotoğrafını açma | Hepsi reddedilir | Entegrasyon |
| TC-42 | UC-05 | BR-13 | Karar tablosu | K-B'nin beş kuralı | Tablodaki sonuçlar | Birim |
| TC-43 | UC-05 | FR-10 | Kara kutu | Teknisyen bulguya kalem önerir; aynı kaleme fiyat girmeyi dener | Kalem fiyatsız ve önerildi oluşur; fiyat girme reddedilir | Birim |
| TC-44 | UC-05 | NFR-10 | Elle | İşlerim, iş detayı ve bulgu ekranları 360 px genişlikte | Yatay kaydırma yok; eylemlere erişilir | Sistem |
| TC-45 | UC-06 | FR-11, BR-10 | Denklik | Biri fiyatsız iki önerilen kalemle onay isteme | Reddedilir; fiyatsız kalem gösterilir | Birim |
| TC-46 | UC-06 | BR-11, NFR-05 | Beyaz kutu | Onay isteği; aynı iş emrinde ikinci onay isteği | Anahtar `secrets` ile üretilir, en az 128 bit; ikinci istekte aynı link | Birim |
| TC-47 | UC-06 | BR-12 | Karar tablosu | K-A'nın dört kuralı | Tablodaki sonuçlar | Birim |
| TC-48 | UC-06 | FR-12, BR-10 | Kara kutu | Ön balata Onayla, arka balata Şimdilik değil; ardından ön balatanın fiyatını değiştirme | Ön onaylandı, arka ertelendi; onay tutarı 4.680,00 TL; fiyat değişikliği reddedilir | Entegrasyon |
| TC-49 | UC-06 | NFR-07 | Hata tahmini | Aynı kararların iki kez gönderilmesi (çift tıklama, geri tuşu) | Tek onay kaydı; ikinci gönderimde "Kararınız alındı" | Entegrasyon |
| TC-50 | UC-06 | BR-11, NFR-05 | Denklik | Rastgele anahtar; teslim edilmiş iş emrinin anahtarı; iptal edilmiş iş emrinin anahtarı | Üçü de aynı genel mesaj ve servis telefonu; iş emri bilgisi yok | Entegrasyon |
| TC-51 | UC-06 | FR-12 | Kara kutu | Üç kalemden ikisine karar verilmiş sayfa | Gönderilemez | Birim |
| TC-52 | UC-06 | FR-13 | Kara kutu | Danışmanın telefonla alınan kararı kaydetmesi | Kalem durumları güncellenir; onay kaydında kanal "telefon" ve danışman | Birim |
| TC-53 | UC-06 | NFR-05, NFR-12 | Beyaz kutu | Onay sayfasının içeriği | Yalnız ilgili iş emri ve onun fotoğrafları; müşteri telefonu ve başka iş emri yok | Entegrasyon |
| TC-54 | UC-06 | NFR-10 | Elle | Onay sayfası 360 px genişlikte | Yatay kaydırma yok; renkler metinle birlikte | Sistem |
| TC-55 | UC-07 | BR-14 | Karar tablosu | K-C'nin beş kuralı | Tablodaki sonuçlar | Birim |
| TC-56 | UC-07 | BR-14 | Sınır değer | Giriş km 84.200; çıkış km 84.199, 84.200, 84.215 | Red, kabul, kabul | Birim |
| TC-57 | UC-07 | FR-14 | Kara kutu | Bir onaylı ve bir ertelenmiş kalemi olan iş emrinin kapanışı | Fiş toplamı onaylı kalemin toplamına eşit; ertelenen kalem fişte yok, araç kartında var | Entegrasyon |
| TC-58 | UC-07 | BR-14, BR-11 | Durum geçişi | Kapanıştan sonra kalem ve fiş düzenleme; müşteri linkini açma | Düzenleme reddedilir; link genel mesaj verir | Entegrasyon |
| TC-59 | — | NFR-06 | Hata tahmini | Veritabanı bağlantısı kesikken işlem | Genel hata mesajı; yığın izi görünmez | Sistem |
| TC-60 | Tümü | FR-01 – FR-15 | Kara kutu | [Gereksinimlerdeki örnek senaryo](../faz1/gereksinimler.md#örnek-senaryo-veriler-sentetiktir) baştan sona | Her adımda beklenen durum; fiş toplamı 4.680,00 TL | Sistem |
| TC-61 | UC-03, UC-05, UC-06 | NFR-09 | Kullanılabilirlik testi | Kullanılabilirlik testi planındaki 5 görev, 5 katılımcı | Plandaki başarı eşikleri | Kabul |
| TC-62 | — | NFR-10 | Elle | Tema renklerinin kontrast ölçümü | Metin ≥ 4,5:1; arayüz bileşenleri ≥ 3:1 | Sistem |

## 8. Hata yönetimi

- Her hata bir GitHub issue'su olarak açılır (`bug` etiketi) ve proje panosunda izlenir.
- **Önem dereceleri:** Kritik = veri kaybı, yanlış tutar, yetkisiz erişim ya da kişisel veri sızıntısı · Yüksek = bir use case tamamlanamıyor · Orta = geçici çözümü olan hata · Düşük = görsel ya da metin hatası.
- Issue'da adımlar, beklenen, gerçekleşen, ilgili TC ve ekran görüntüsü (sentetik veriyle) yer alır.
- Düzeltme PR'ı hatayı yeniden üreten bir test içerir (regresyon testi).

## 9. Sorumluluklar (öneri)

| Kim | Sorumluluk |
|---|---|
| Her use case sahibi | Kendi use case'inin birim ve entegrasyon testleri; kendi TC'lerinin Faz 4'te koşulması |
| Üye 7 · QA ve test lideri | Test planı, sistem testleri, TC-60, test sonuç raporu; KK-1 ve KK-4 |
| Üye 6 · beyaz kutu | Entegrasyon testleri, kapsama ve McCabe ölçümü ve yorumu |
| Üye 5 · DevSecOps | Güvenlik senaryoları (TC-01 – TC-09, TC-16, TC-26, TC-27, TC-33, TC-41, TC-46, TC-50, TC-53, TC-59), CI, KK-5 |
| Üye 4 · UX | Kullanılabilirlik testi (TC-61) ve erişilebilirlik kontrolleri (TC-44, TC-54, TC-62); KK-2 |

## 10. Ölçülecek metrikler

Test geçme oranı · satır ve dal kapsaması · modül bazında ortalama ve en yüksek McCabe · önem derecesine göre bulunan ve kapanan hata sayısı · kullanılabilirlik testi görev başarısı, süre ve SEQ ortalaması.

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 25.11.2026 | İlk taslak: kapsam, seviyeler, teknikler, 3 karar tablosu, 62 test senaryosu |
