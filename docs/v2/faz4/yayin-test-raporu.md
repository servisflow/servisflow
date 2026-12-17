# Faz 4 · Yayın ve test raporu

> **Durum:** v0.1 taslak · 17.12.2026 · Oracle Cloud yayını; pre-production ve production testleri · ekip incelemesi bekliyor
>
> Bu belge ServisFlow v2'nin ilk bulut yayınını ve yayın çevresinde yapılan testleri kaydeder. Belge KK-5 yayın kapısının geçildiğini göstermez. KK-5'in karşılanmayan koşulları Bölüm 6'dadır.

## 1. Yayın ortamı

| Öğe | Değer |
|---|---|
| Adres | `https://130-162-224-223.sslip.io` |
| Sağlayıcı | Oracle Cloud Infrastructure, Always Free katmanı, Frankfurt bölgesi (`eu-frankfurt-1`) |
| Makine | `VM.Standard.E2.1.Micro`: 1 OCPU, 1 GB bellek, 45 GB disk, 4 GB takas alanı |
| İşletim sistemi | Ubuntu 24.04, otomatik güvenlik güncellemesi açık |
| Kod | `v2` dalı, commit `60957c9` (PR #64) |
| Paketleme | `render/Dockerfile` ile tek Docker imajı (295 MB), tek uvicorn süreci |
| Veritabanı | SQLite, `servisflow-veri` Docker diskinde (`/data/servisflow.db`) |
| HTTPS | Caddy 2.6.2, Let's Encrypt sertifikası |
| Yeniden açılış | Docker ve Caddy makine açılışında başlar. Konteynerin yeniden başlatma kuralı `unless-stopped`'tır. |
| Demo verisi | İlk açılışta `servisflow.demo_data` ve `render/seed.py` yüklenir. Veriler sentetiktir. |

Ücretsiz katmandaki ARM makine (`VM.Standard.A1.Flex`) 3 bölgede de "Out of host capacity" hatası verdi. Bu yüzden AMD makine kullanıldı.

## 2. Pre-production testleri

| Test | Ortam | Sonuç | Tarih |
|---|---|---|---|
| CI kalite kapıları (KK-3) | GitHub Actions, PR #63 ve PR #64 | Geçti. Arka uçta 1.810 test geçti, kapsama %98,44. Ön yüzde 62 dosyada 405 test geçti. black, flake8, katman sınırları, yasak API kuralları, McCabe eşiği, tsc, ESLint, stylelint, Vite derlemesi ve belge tutarlılığı geçti. bandit, pip-audit ve npm audit bulgu vermedi. | 17.12.2026 |
| Yayın kurulumunun provası | Geliştirme bilgisayarı, yayındaki klasör düzeni, Playwright | Geçti. 4 rolle arayüzden giriş, panonun 6 sütunu, müşteri linkinden imzalı karar, aynı anda 30 isteğin 30'u. | 17.12.2026 |
| Docker imajının derlenmesi | Yayın makinesi | Geçti. Derleme 257 saniye sürdü. | 17.12.2026 |
| Vercel denemesi | Vercel, sunucusuz işlevler | Kaldı. Aynı anda 30 istekten 20'si 401 aldı. Her işlev kopyasının ayrı veritabanı vardır ve oturumlar kopyalar arasında paylaşılmaz. Bu sonuç tek süreçli kurulumun gerekçesidir. | 10.12.2026 |

## 3. Production testleri

Testler 17.12.2026'da yayın adresinde yapıldı. Test betikleri depoda değildir.

### 3.1. Yayın sonrası duman testi

| Denetim | Sonuç |
|---|---|
| Ana sayfa ve `/giris` | 200 |
| HTTP isteği | 308 ile HTTPS'e yönlenir |
| 4 rolle arayüzden giriş (`yonetici`, `murat`, `hasan`, `ayse`) | 4'ü de geçti |
| Atölye panosu | 6 sütunun her birinde 1 iş emri |
| Müşteri linki | HTTPS adresiyle oluştu. İmzalı karar kaydedildi; 2026-0003 İşlemde durumuna geçti. |
| Aynı anda 30 istek | 30'u da 200 |
| Konteyneri yeniden başlatma | Müşteri kararı ve eski oturum korundu. Demo verisi ikinci kez yüklenmedi. |

### 3.2. Güvenlik

| Denetim | Beklenen | Sonuç |
|---|---|---|
| Girişsiz API isteği (5 yol) | 401 | 5 yolda 401 |
| Oturum çerezi (`sf_session`) | Secure, HttpOnly, SameSite=Strict | Secure, HttpOnly, SameSite=Strict, 12 saat |
| CSRF çerezi (`sf_csrf`) | Secure, SameSite=Strict | Secure, SameSite=Strict. Ön yüz okuduğu için HttpOnly değildir. |
| CSRF anahtarı olmayan ve yanlış olan POST | 403 | 403 ve 403 |
| Teknisyenin iş emri, fatura ve personel yolları | 403 | 3 yolda 403 |
| Teknisyenin rapor yolu (tarihli istek) | 403 | 403 |
| Teknisyenin iş yanıtındaki fiyat alanı | Yok | Yok |
| Var olmayan bir kullanıcı adıyla 4 hatalı giriş | 4. denemede CAPTCHA | 4. denemede "Robot doğrulaması gerekli." |
| TLS 1.0 ve TLS 1.1 | Reddedilir | Reddedildi |
| TLS 1.2 ve TLS 1.3 | Kabul edilir | Kabul edildi |
| Sertifika | Geçerli | Let's Encrypt, 17.03.2027'ye kadar |
| Güvenlik başlıkları | CSP, `X-Content-Type-Options`, `Referrer-Policy` | Üçü de var. HSTS yok (B-01). |
| Dışarıdan açık portlar (21 port denendi) | 22, 80, 443 | 22, 80, 443 |
| SSH | Yalnız anahtarla giriş | Parola girişi kapalı |

### 3.3. Yük

15 sanal kullanıcı 60 saniye boyunca istek gönderdi. Her kullanıcı istekler arasında 0,2 – 0,8 saniye bekledi. Kullanıcılar tek bir `murat` oturumunu paylaştı.

| Uç nokta | İstek | Ortanca | %95 | En uzun | Hata |
|---|---:|---:|---:|---:|---:|
| Genel arama | 678 | 78 ms | 203 ms | 7.265 ms | 0 |
| Atölye panosu | 248 | 94 ms | 266 ms | 7.125 ms | 0 |
| İş emri | 263 | 109 ms | 297 ms | 1.078 ms | 0 |
| Araç kartı | 115 | 94 ms | 234 ms | 1.391 ms | 0 |
| Toplam | 1.304 (saniyede 21,7) | | | | 0 |

Konteynerin bellek kullanımı 78 – 81 MB aralığında kaldı. İşlemci kullanımı %35 – %112 aralığındaydı. 7 saniyelik 2 yanıt testin ilk saniyelerinde, 15 kullanıcı aynı anda bağlanırken ölçüldü (B-05).

### 3.4. NFR-11: 10.000 araçta genel arama

Ölçüm yayın makinesinde, ayrı bir geçici konteynerde yapıldı. Canlı veritabanı değişmedi. Konteyner 10.000 sentetik aracı API üzerinden 288 saniyede yükledi; hata olmadı. Sonra 10 sorgu 10'ar kez çalıştı.

| Ölçü | Değer |
|---|---|
| Arama sayısı | 100 |
| Ortanca | 185 ms |
| %95 | 200 ms |
| En uzun | 233 ms |
| Eşik (NFR-11) | 1.000 ms |
| Sonuç | Geçti |

NFR-11 eşiği yerel ortam içindir. Bu ölçüm 1 OCPU'luk yayın makinesinde yapıldı. Genel arama plakaya, şasi numarasına, telefona ve müşteri adına bakar. Bu yüzden "Toyota" ve "Fiat Egea" sorguları sonuç döndürmedi.

### 3.5. Uçtan uca akış

Akış Playwright ve API çağrılarıyla 34 ABC 123 plakalı araçta sürüldü. Kabul ve müşteri kararı arayüzden yapıldı.

| # | Adım | Sonuç |
|---|---|---|
| 1 | Danışman 4 fotoğrafla kabul açar | Geçti. İş emri 2026-0009, Açık. |
| 2 | Kalem eklenir ve teknisyen atanır | Geçti. Teşhis. |
| 3 | Teknisyen fotoğraflı bulgu ve 2 kalem önerir | Geçti. Teknisyen yanıtında fiyat alanı yok. |
| 4 | Danışman önerileri fiyatlar ve onay ister | Geçti. Onay bekliyor; müşteri linki oluştu. |
| 5 | Müşteri telefondan 2 kalemi onaylar ve imzalar | Geçti. İşlemde. |
| 6 | Teknisyen işi teslime hazır yapar | Geçti. Teslime hazır. |
| 7 | Danışman kartla 1.000 TL tahsil eder | Geçti. 201. |
| 8 | Danışman teslim alanın imzasıyla kapatır | Geçti. Teslim edildi. |
| 9 | Servis fişi verisi okunur | Geçti. 200. |
| 10 | Fatura oluşturulur | İlk deneme 409 aldı, çünkü servisin fatura bilgisi eksikti (B-04). Bilgi girildikten sonra geçti; fatura `SRV2026000000001`. |
| 11 | Fatura test modunda gönderilir | Geçti. 200. |
| 12 | Fatura PDF'i indirilir | Geçti. `application/pdf`, 3.047 bayt. |
| 13 | Fatura UBL-TR XML'i indirilir | Geçti. `EARSIVFATURA`, ödenecek tutar 6.480 TL. Tutar onaylı 3 kalemin KDV dahil toplamına eşittir. |

### 3.6. Operasyonel kabul ve dayanıklılık

| Test | Yöntem | Sonuç |
|---|---|---|
| Yedekleme | SQLite çevrimiçi yedek (`backup`) | Geçti. Yedek 376 KB; `integrity_check` sonucu `ok`. |
| Geri yükleme | Yedek ayrı bir konteynerde açıldı ve tablolar sayıldı | Geçti. Canlı ve geri yüklenen veritabanında 32 tablo ve 216 satır aynı. Demo verisi yeniden yüklenmedi. 2026-0009 Teslim edildi olarak göründü. |
| Süreç çökmesi | Uygulama süreci `kill -9` ile durduruldu | Geçti. Docker süreci 14,5 saniyede yeniden başlattı. Veri değişmedi. |
| Makinenin yeniden başlaması | `systemctl reboot` | Geçti. Site 89 saniyede döndü. Giriş, iş emri 2026-0009 ve fatura yerinde. |

Geri yükleme konteyneri, diski ve yedek dosyası testten sonra silindi.

## 4. Bulgular

| Kod | Bulgu | Önem | Durum | Öneri |
|---|---|---|---|---|
| B-01 | Yanıtlarda HSTS başlığı yok. Tarayıcı siteyi yalnız HTTPS ile açmaya zorlanmaz. | Düşük | Açık | Caddy ayarına `Strict-Transport-Security` başlığını ekle. |
| B-02 | Yanıtlarda 2 `Server` başlığı var: `Caddy` ve `uvicorn`. Başlıklar kullanılan yazılımı gösterir. | Düşük | Açık | Caddy'de `Server` başlığını kaldır. uvicorn'u `--no-server-header` ile başlat. |
| B-03 | Rapor yolunda parametre denetimi yetki denetiminden önce çalışır. Teknisyen tarihsiz istekte 403 yerine 400 alır. Tarihli istekte 403 alır. | Düşük | Açık | Bulguyu KR kaydına işle. |
| B-04 | Demo verisinde servisin fatura bilgisi yok. Fatura oluşturma 409 ile reddedildi; iş kuralı doğru çalıştı. Canlıda sentetik bilgi yönetici hesabıyla girildi. | Düşük | Canlıda giderildi, `render/seed.py`'de açık | `render/seed.py` servisin fatura bilgisini de yüklesin. |
| B-05 | Yük testinin ilk saniyelerinde 2 yanıt 7 saniyeye çıktı. 15 kullanıcı tek çekirdekli makineye aynı anda bağlandı. | Düşük | Açık | Sunumda ilk istekten önce siteyi aç. Gerçek kullanımda yeniden ölç. |

## 5. Testlerin canlıda bıraktığı veri

- İş emri 2026-0009: Teslim edildi, 1.000 TL kart tahsilatı, fatura `SRV2026000000001`.
- İş emri 2026-0003: müşteri kararı kayıtlı; 2 kalem onaylı, 1 kalem ertelendi.
- Servisin fatura ayarları: sentetik unvan, VKN, vergi dairesi ve `SRV` seri öneki.
- `guvenlik-deneme` kullanıcı adında 4 hatalı giriş kaydı. Bu kullanıcı yoktur.

## 6. KK-5 ve yapılmayan testler

| KK-5 koşulu | Durum |
|---|---|
| KK-4 geçildi | Hayır. KK-4 henüz yapılmadı. |
| `v2`'de CI yeşil | Evet. PR #64, commit `60957c9`. |
| Temiz bir makinede README'deki kurulum denendi | Hayır. Yayın makinesi Dockerfile ile kuruldu. README'deki yerel kurulum ayrıca denenmedi. |
| Bulutta tam tarama ve keşif turu yapıldı | Hayır. Bölüm 3.5'teki akış tam taramanın yerine geçmez. |
| Depoda gizli bilgi yok | Denetlenmedi. |
| Bilinen kısıtlar yazıldı | Evet, Bölüm 7. |
| Demo verisi sentetik | Evet. |

Bu yayında şu testler yapılmadı:

- Tam tarama ve keşif turu.
- Kullanılabilirlik testi.
- Araçla sızma testi, örneğin OWASP ZAP taraması.
- Sürekli sentetik izleme. Dış izleme hesabı açılmadı.
- Kanarya, mavi-yeşil, A/B ve gölge testi. Yayın tek makinededir ve gerçek kullanıcı yoktur.

## 7. Bilinen kısıtlar

- Uygulama tek makinede ve tek süreçte çalışır. Makine kapanırsa site kapanır.
- Yedek otomatik alınmaz. Bölüm 3.6'daki yedek elle alındı.
- Demo hesaplarının parolası herkese açıktır. Adresi bilen kişi girip veriyi değiştirebilir.
- Adres makinenin IP adresinden türer. Makine silinirse IP ve adres değişir.
- Test betikleri depoda değildir. Testleri yeniden çalıştırmak için betiklerin depoya alınması gerekir.

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 17.12.2026 | İlk sürüm: Oracle Cloud yayını, pre-production ve production testleri, 5 bulgu, KK-5 durumu |
