# Özellik haritası

> **Durum:** v0.27 taslak · 10.12.2026 · UC-02 eki PR'ı: `arac-bulma-ve-kayit` v0.9
>
> Bu klasör, ServisFlow'un kullanıcıya görünen davranışını doğrulamanın kaynağıdır ([doğrulama çerçevesi](../faz2/dogrulama-cercevesi.md#36-özellik-haritası), Bölüm 3.6). Uygulamayı sürmeden önce bu dizini oku. Sonra ilgili özellik dosyasını tarif olarak kullan.

## Özellikler

| Özellik dosyası | UC | Durum |
|---|---|---|
| [giris-ve-personel](giris-ve-personel.md) | UC-01 | v0.9: giriş, CAPTCHA ve "Yeni soru", parolayı göster, hesap menüsü ve Profil penceresi, çıkış, parola değişikliği ve parola kuralları, Ayarlar sekmeleri, servis ayarları ve "Vazgeç", kenar çubuğunda servis adı, personel ekleme ve rol pencereleri, pasifleştirme ve yetkisiz erişim sürülür; yönetici ve danışmanın ilk ekranı atölye panosu, teknisyeninki İşlerim'dir. Erişilemedi: başka tarayıcıdaki pasif oturum. |
| [arac-bulma-ve-kayit](arac-bulma-ve-kayit.md) | UC-02 | v0.9: kart sekmeleri (plaka, sahiplik, km geçmişi), plaka ve sahip değişikliği, Yeni teklife ekle; arama (plaka, şasi, telefon, ad), boş sonuç, sınırda kesilen sonuç, hızlı kayıt ve ardından kabul formu, tireli plaka, alan hataları, aynı plaka, araç kartı (sonraki bakım dahil), danışman ve teknisyen hesabı sürülür. Kartın ertelenen kalem satırları ve teslimden sonraki değerleri [teslim-ve-kapanis](teslim-ve-kapanis.md)'te sürülür. |
| [arac-kabulu](arac-kabulu.md) | UC-03 | v0.5: kayıttan ve karttan kabul, eksik açı, fotoğraf olmayan dosya, beyan, kabul ve iş emri sayfası, veritabanı okuması (EXIF yok), kartta açık iş emri, ikinci kabul, iptalden sonra düşük km gerekçesi ve teknisyen sürülür. Eş zamanlı ikinci kabul, gerçek tablet kamerası ve 10 MB sınırı erişilemedi. |
| [is-emri-ve-pano](is-emri-ve-pano.md) | UC-04 | v0.9: pano süzgeçleri, kart ekleri, TV modu, teknisyenin salt okunur panosu; pano ve gecikme, atama, plan, işçilik ve parça kalemi, tutarlar (4.680,00 ₺), önerilen kalemi düzenleme ve silme, parça bekleme, gerekçeli iptal, durum geçmişi, bulgular ve teknisyenin iş ekranına yönlendirilmesi sürülür. Onay bekliyor durumu ve onay kayıtları [ek-is-onayi](ek-is-onayi.md)'nda sürülür. Onaylı kalemi değiştirme isteği ve iki sekmeden geçiş erişilemedi. |
| [teknisyen-isler-ve-bulgu](teknisyen-isler-ve-bulgu.md) | UC-05 | v0.5: işlerim, iş detayı, KT-2 hataları, fotoğraf olmayan dosya, kırmızı ve yeşil bulgu, fiyatsız işçilik ve parça önerisi, danışmanın görünümü, önerili "Ek iş yok" ve "İşler bitti" reddi, parça bekleme, işler bitti ve başka teknisyenin işi sürülür. Gerçek telefon kamerası, Onay bekliyor'da bulgu ve fiyat gönderme denemesi erişilemedi. |
| [ek-is-onayi](ek-is-onayi.md) | UC-06 | v0.4: geri çekme, eski tur, Linki göster, istek sınırı; fiyatsız öneride kapalı Onay iste, hazır mesaj ve Metni kopyala, müşteri sayfası, kalem kararları ve onaylanan toplam, imza alt sayfası, Kararınız alındı, onay kayıtları, telefonla karar, hepsi ertelenince Onay bekliyor, iptal edilmiş ve bilinmeyen link sürülür. Erişilemedi: WhatsApp bağlantısını açmak, arayüzden ikinci gönderim (API ile sürüldü). Teslim edilmiş iş emrinin linki [teslim-ve-kapanis](teslim-ve-kapanis.md)'te sürülür. |
| [teslim-ve-kapanis](teslim-ve-kapanis.md) | UC-07 | v0.5: "Teslim et", tahsilat kartı, fatura kartı ([fatura](fatura.md)) ve ters kayıt (UC-09 tahsilat kısmı), kapanış kontrolü (KT-3) ve eksik maddeler, çıkış km sınırı, sonraki bakım reddi, teslim alan imzası penceresi, kapanış ve veritabanı okuması, servis fişi ve imzası, iş emri sayfasında "Servis fişi", araç kartında ertelenen işler ve sonraki bakım, teslimden sonra link, ikinci kapanış ve teknisyen sürülür. Erişilemedi: eş zamanlı iki kapanış ve yarıda kalan kapanış (API testleriyle), Teslime hazır olmayan iş emrinde ekran, kâğıda yazdırma. |
| [listeler-ve-musteri-karti](listeler-ve-musteri-karti.md) | UC-11 | v0.1: menü, iş emri, araç ve müşteri listeleri, süzgeçler, sayfalama, boş durum, müşteri kartı, izin değişimi ve geçmişi, teknisyenin erişimi. Erişilemedi: ikinci sayfa (demo verisi az), TCKN/VKN (fatura kısmı). |
| [musteri-durum-sayfasi](musteri-durum-sayfasi.md) | UC-13 | v0.2: Durum linki, durum sayfası, karar sayfası, teslim özeti ve fatura bağlantısı, linkin 30 günü. Erişilemedi: 30/31. gün (saat). |
| [fatura](fatura.md) | UC-09 | v0.1: fatura kartı, eksik servis bilgisi, geçersiz TCKN, taslak, test modunda gönderim, Hata ve alıcıyı düzeltme, Faturalar listesi ve detayı, PDF ve UBL-TR, müşteri linkinde fatura, teknisyen. Erişilemedi: arayüzde e-Fatura türü (demo verisinde şirket yok), XSD doğrulaması, 31. gün. |
| [randevular](randevular.md) | UC-08 | v0.1: gün ve hafta görünümü, durumlar ve Gecikti, yeni randevu ve araç arama, aynı gün ikinci randevu, Değiştir ve Sil, Gelmedi, Geldi · Kabul başlat ve kabulün randevuya bağlanması, açık iş emri, hazır mesaj, dar ekran. Erişilemedi: :15 ve geçmiş saat arayüzden, Gecikti sınırının 1 saniyesi, bildirim olayı. |
| [raporlar](raporlar.md) | UC-10 | v0.1: dönem (Bugün, Bu hafta, Bu ay), ciro ve önceki dönem, açık ve geciken iş emri, ortalama teslim süresi, onay oranı, tahsil edilecek, günlük ciro, teknisyen yükü, geciken işler, açık bakiyeler, 360 px, danışmanın erişimi. Erişilemedi: geciken işin satırı, boş dönem ve hata durumu (bileşen testleriyle). |
| [paketler-ve-kontrol-maddeleri](paketler-ve-kontrol-maddeleri.md) | UC-12 | v0.1: Ayarlar sekmesi, paket penceresi (iki kalem), paket listesi ve ayrıntı, kontrol maddesi ve hazır notlar, maddeyi kapatma, Açık ve Teşhis iş emrine paket (onaylı ve önerildi), teknisyenin bulgu formunda madde ve hazır not, teknisyende fiyat olmaması ve 403. Erişilemedi: sınır dışı kalem fiyatının satır hatası arayüzde (bileşen testiyle). |
| [cevrimdisi-calisma](cevrimdisi-calisma.md) | UC-14 | v0.1: iş sayacı, yapıldı, çevrimdışı bandı, kapalı durum düğmeleri, çevrimdışı bulgu, bekleyenler, çevrimdışı yeniden açma, bağlantı gelince gönderim, red ve Telefondan sil. Erişilemedi: gönderim ortasında kopma, sunucunun sayacı durdurması ekranda, Yeniden dene ile kayıt (testlerle). |
| `ortak-akislar` | Tümü | Yazılmadı. Ana akışın bütün adımları kodlanınca yazılır. |

## Temel ön koşullar

> **Uyarı:** Bu çalıştırmanın başlatmadığı bir uygulamayı sürme. Başka birinin oturumunu ve verisini bozarsın.

- Python sanal ortamı `.venv` depo kökünde kurulu olsun. Sürücü Python'u oradan alır; `.venv` yoksa `PATH`'teki `python`'u kullanır.
- Ön yüzü derle: `frontend/` içinde `npm run build`. Sürücü `frontend/dist/index.html` dosyasını ister.
- Uygulamayı yalnız sürücüyle başlat: `frontend/` içinde `npm run driver -- launch`.
- `launch` her çalıştırmada `.verify/<çalıştırma>/` altında yeni ve boş bir SQLite dosyası açar. Uygulama tabloları ilk açılışta kurar (ADR-014).
- `npm run driver -- doctor` çalıştır. 6 denetimin hepsi `"ok": true` vermeli.
- Boş veritabanında personel yoktur. İlk yöneticiyi `manager` komutuyla aç.
- Yalnız sentetik veri kullan (NFR-12). Bu haritadaki örnek hesap: kullanıcı adı `yonetici`, ad `Deneme Yönetici`, parola `deneme-parola-2026`.

## Sürme kuralları

- Komutları `frontend/` klasöründe çalıştır: `npm run driver -- <komut> [seçenekler]`.
- Her komut 1 satır JSON yazar. `"ok": false` ise çıkış kodu 1'dir ve `error` alanı nedeni söyler.
- Öğeyi rolü ve erişilebilir adıyla bul: `--role button --name "Giriş yap"`. Alanı etiketiyle bul: `--label "Parola"`. CSS seçici kullanma.
- Komutları olduğu gibi yaz. Tırnak içindeki adları ve seçenekleri değiştirme.
- `click` sonucu beklemez. Tıklamadan sonra sonraki ekranın öğesini `wait-for` ya da `text` ile bekle.
- Komut, çalıştırmayı `--run <ad>` ile seçer. `--run` yoksa son `launch` çalıştırması kullanılır.
- Git Bash'te önce `export MSYS_NO_PATHCONV=1` çalıştır. Bu değişken yoksa Git Bash `/giris` yolunu Windows yoluna çevirir ve `open` reddeder.

| Komut | Ne yapar |
|---|---|
| `launch [--run <ad>] [--port <n>] [--dist <klasör>]` | Boş veritabanıyla sunucuyu ve başsız Chromium'u başlatır. |
| `doctor` | Salt okunur denetim: sunucu ve tarayıcı süreci bu çalıştırmanın mı, port yanıt veriyor mu, CSP ve nosniff başlıkları, `schema_version` satırı, CDP. |
| `manager --username <ad> --full-name <ad> --password <parola>` | İlk yönetici hesabını açar (`python -m servisflow.create_manager`). |
| `open <yol>` | Sayfayı açar ve ağ trafiği durana kadar bekler. |
| `fill --label <etiket> --value <değer>` | Etiketi verilen alanı doldurur. |
| `upload --label <etiket> --file <yol> [--file <yol> …]` | Etiketi verilen dosya alanına dosyaları koyar (fotoğraf yükleme). Kullanıcının dosya seçmesiyle aynı olay oluşur. |
| `select --label <etiket> --value <seçenek>` | Etiketi verilen seçim kutusunda görünen adı verilen seçeneği seçer. |
| `click --role <rol> --name <ad>` | Öğeyi tıklar. |
| `press --key <tuş>` | Klavye tuşuna ya da kısayola basar: `Enter`, `Escape`, `Control+K`, `ArrowDown`. |
| `wait-for --role <rol> --name <ad>` | Öğe görünene kadar bekler (en çok 10 sn; `--timeout <ms>`). |
| `text --role <rol> [--name <ad>]` | Eşleşen öğelerin metnini `texts` alanına yazar. |
| `snapshot --out <dosya>` | Sayfanın ARIA ağacını `.yml` dosyasına yazar. |
| `screenshot --out <dosya>` | Sayfanın tam ekran görüntüsünü `.png` dosyasına yazar. |
| `audit [--width <px>] [--out <dosya>]` | axe-core ile WCAG 2.2 AA (kontrast dahil) ve yatay taşmayı denetler. Varsayılan genişlik 360 px'tir. İhlal ya da taşma varsa çıkış kodu 1'dir. |
| `db --sql "SELECT ..."` | Çalıştırmanın veritabanını salt okunur açar. Yalnız tek bir SELECT kabul eder. `stop`'tan sonra da çalışır. |
| `stop` | Yalnız bu çalıştırmanın sunucu ve tarayıcı süreçlerini durdurur. Profili siler; veritabanını, günlükleri ve kanıtı bırakır. |

## Kanıt kuralları

> **Uyarı:** Kanıt dosyalarını depoya commit etme. Kanıtı PR yorumuna ekle ([doğrulama çerçevesi](../faz2/dogrulama-cercevesi.md#35-kanıt-kuralları), Bölüm 3.5).

- Eylemi ve eylemden sonraki durumu kaydet. Yalnız son ekranı kaydetme.
- Arayüz kanıtı 2 dosyadır: `snapshot` çıktısı ve `screenshot` çıktısı.
- Her ekranda `audit` komutunu 1280 px ve 360 px genişlikte çalıştır (NFR-10).
- Veri değiştiren eylemden sonra değeri `db` komutuyla ikinci bir görünümden oku.
- Göreli `--out` yolu `.verify/<çalıştırma>/artifacts/` klasörüne yazılır. `stop` bu klasörü silmez.
- Erişilemeyen yolu adıyla ve nedeniyle yaz. Bu yolu başka bir yoldan doğrulanmış gibi yazma.
- "Belirsiz" sonuç geçti sayılmaz.

## Özellik dosyası sözleşmesi

Her özellik dosyası 1 H1 başlıkla başlar. Başlıktan sonra durum satırı ve kullanıcıya görünen davranışı anlatan 1 paragraf gelir. Sonra 4 H2 bölümü bu sırayla gelir:

1. `Alt özellikler`: her davranış için kısa bir kimlik ve 1 satır.
2. `Kullanıcı nasıl ulaşır`: kullanıcının her giriş yolu.
3. `Sürücüyle sürme`: `Ön koşullar:` satırıyla başlar. Her adım kullanıcı eylemini, sürücü komutunu ve görünen sonucu verir.
4. `Tuzaklar`: doğrulamayı boşa harcayan ya da geçersiz kılan durumlar. Erişilemeyen alt özellik burada "erişilemedi" ile ve nedeniyle yazılır.

Dosyanın sonunda `Değişiklik geçmişi` tablosu vardır. Haritaya kod ayrıntısı yazma. Yalnız kullanıcı yollarını, erişilebilir adları, gereken durumu, komutları ve görünen kanıtı yaz.

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 04.12.2026 | İlk sürüm: 8 özellik dosyasının dizini, temel ön koşullar, sürme kuralları ve sürücü komutları, kanıt kuralları, özellik dosyası sözleşmesi |
| v0.2 | 05.12.2026 | `giris-ve-personel` durumu UC-01'e göre güncellendi; `select` komutu eklendi |
| v0.3 | 05.12.2026 | `arac-bulma-ve-kayit` özellik dosyası dizine eklendi. Sürücü komutlarına `press` eklendi (Ctrl K, Enter, Esc) |
| v0.4 | 05.12.2026 | `arac-bulma-ve-kayit` durumu v0.2'ye göre güncellendi (sınırda kesilen sonuç) |
| v0.5 | 05.12.2026 | `giris-ve-personel` v0.3 ve `arac-bulma-ve-kayit` v0.3 dizine işlendi; danışman ve teknisyen hesabı artık sürülür |
| v0.6 | 05.12.2026 | `arac-kabulu` v0.1 dizine eklendi; `arac-bulma-ve-kayit` v0.4 (kayıttan sonra kabul formu). Sürücü komutlarına `upload` eklendi |
| v0.7 | 05.12.2026 | `is-emri-ve-pano` v0.1 dizine eklendi; `arac-kabulu` v0.2 (düşük km gerekçesi), `giris-ve-personel` v0.4 (yönetici ve danışmanın ilk ekranı pano) |
| v0.8 | 06.12.2026 | `teknisyen-isler-ve-bulgu` v0.1 dizine eklendi (`teknisyen-islerim` satırının yerine); `is-emri-ve-pano` v0.2 (bulgular, teknisyenin yönlendirilmesi), `giris-ve-personel` v0.5 (teknisyenin ilk ekranı İşlerim) |
| v0.9 | 06.12.2026 | `teknisyen-isler-ve-bulgu` v0.2 (öneri formunda okunan sayı ve "0.500" reddi) |
| v0.10 | 06.12.2026 | `teknisyen-isler-ve-bulgu` v0.3 (alan değişince hata kalkar; düğme listeleri), `is-emri-ve-pano` v0.3 (teknisyenin düğme listesi) |
| v0.11 | 06.12.2026 | Tasarım PR'ı: personel sayfaları tasarım sistemi kabuklarına taşındı. Üst çubuğa, hesap menüsüne, Profil penceresine ve düğme listelerine dayanan adımlar çalışan uygulamada yeniden sürüldü: `giris-ve-personel` v0.6, `arac-bulma-ve-kayit` v0.5, `arac-kabulu` v0.3, `is-emri-ve-pano` v0.4, `teknisyen-isler-ve-bulgu` v0.4 |
| v0.12 | 07.12.2026 | `giris-ve-personel` v0.7: kenar çubuğunda servis adı adımı |
| v0.13 | 07.12.2026 | UC-01 Figma PR'ı: `giris-ve-personel` v0.8 (giriş kartı, Captcha, parola kuralları, Ayarlar sekmeleri, personel pencereleri) ve `arac-bulma-ve-kayit` v0.6 (personel hesabı ve ilk giriş adımları) çalışan uygulamadan güncellendi |
| v0.14 | 07.12.2026 | K9: `giris-ve-personel` v0.9 (fatura bilgileri, teslim sözü, uzmanlık, son giriş, Etkinleştir, "Servis sahibi"), `arac-bulma-ve-kayit` v0.7 ve `arac-kabulu` v0.4 (yetki mesajlarında "servis sahibi") |
| v0.15 | 07.12.2026 | Ekran tasarımı PR'ı: `is-emri-ve-pano` v0.5 (pano kartı, iş emri sayfası: adımlar, Özet, sekmeler, pencereler; çalışan uygulamada sürüldü), `arac-kabulu` v0.5 ve `teknisyen-isler-ve-bulgu` v0.5 (sekme tıklaması ve `table "Kalem listesi"`) |
| v0.16 | 07.12.2026 | UC-06 PR'ı: `ek-is-onayi` v0.1 çalışan uygulamadan yazıldı; `is-emri-ve-pano` v0.6 (Özet kartında Onay iste, Onay bekliyor artık erişilebilir, şema sürümü 7) |
| v0.17 | 07.12.2026 | `ek-is-onayi` v0.2 (geri çekme ve Teşhis'e dönüş, eski sayfanın kararı, Linki göster, tek dokunuşluk imza, istek sınırı, tek kalemli bulgu, geçersiz link sayfası), `is-emri-ve-pano` v0.7 |
| v0.18 | 07.12.2026 | UC-07 PR'ı: `teslim-ve-kapanis` v0.1 çalışan uygulamadan yazıldı; `is-emri-ve-pano` v0.8 (Teslim et ve Servis fişi bağlantısı, şema sürümü 8), `arac-bulma-ve-kayit` v0.8 (kartta Sonraki bakım; ertelenen kalem satırı sürüldü), `ek-is-onayi` v0.3 (teslim edilmiş iş emrinin linki sürüldü) |
| v0.19 | 10.12.2026 | UC-11 PR'ı: `listeler-ve-musteri-karti` v0.1 çalışan uygulamadan yazıldı |
| v0.20 | 10.12.2026 | UC-13 PR'ı: `musteri-durum-sayfasi` v0.1 çalışan uygulamadan; `ek-is-onayi` v0.4 ve `teslim-ve-kapanis` v0.4 (teslimden sonra özet, Durum linki) |
| v0.21 | 10.12.2026 | UC-09 fatura PR'ı: `fatura` v0.1 çalışan uygulamadan yazıldı; `teslim-ve-kapanis` v0.5 (fatura kartı), `musteri-durum-sayfasi` v0.2 (fatura bağlantısı) |
| v0.22 | 10.12.2026 | UC-08 PR'ı: `randevular` v0.1 çalışan uygulamadan yazıldı |
| v0.23 | 10.12.2026 | UC-10 PR'ı: `raporlar` v0.1 çalışan uygulamadan yazıldı |
| v0.24 | 10.12.2026 | UC-12 PR'ı: `paketler-ve-kontrol-maddeleri` v0.1 çalışan uygulamadan yazıldı |
| v0.25 | 10.12.2026 | UC-14 PR'ı: `cevrimdisi-calisma` v0.1 çalışan uygulamadan yazıldı |
| v0.26 | 10.12.2026 | UC-04 eki PR'ı: `is-emri-ve-pano` v0.9 (pano süzgeçleri, kart ekleri, TV modu, teknisyen panosu) |
| v0.27 | 10.12.2026 | UC-02 eki PR'ı: `arac-bulma-ve-kayit` v0.9 (kart sekmeleri, plaka ve sahip değişikliği) |
