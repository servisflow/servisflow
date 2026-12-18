::kapak
::icindekiler
::tablolistesi
::sekillistesi
::sayfa

# 1. Giriş

Bu rapor ServisFlow v2'nin Faz 4 çıktılarını özetler. Faz 4'ün 4 isteği ve rapordaki karşılıkları aşağıdadır ({T:istekler}).

::tablo istekler | Faz 4 istekleri ve rapordaki karşılıkları
| İstek | Bölüm | Durum |
|---|---|---|
| (i) Faz 3 çıktılarının gözden geçirilmesi | 2 | Otomatik belge denetimi yapıldı. Elle inceleme yapılmadı. |
| (ii) Beyaz ve kara kutu testleri, kullanıcı testleri, hata düzeltme | 3, 4 | Otomatik testler ve yayın testleri yapıldı. Tam tarama, keşif turu ve kullanılabilirlik testi yapılmadı. |
| (iii) Modül bazında McCabe hesabı ve yorumu | 5 | Yapıldı. |
| (iv) Devreye alma | 6 | Yapıldı. KK-5 yayın kapısı geçilmedi. |

Rapordaki sayılar elle yazılmaz. `tools/rapor/faz4.py` sayıları kayıtlardan okur ve raporu üretir ({T:kayitlar}). Ölçülen kod, `v2` dalındaki {kod_commit} commit'iyle aynıdır. Bu raporda yapılmayan işler "Yapılmadı" notuyla gösterilir.

::tablo kayitlar | Raporun okuduğu kayıtlar
| Kayıt | Üreten | İçerik | Bölüm |
|---|---|---|---|
| `docs/v2/faz4/olcum/testler.json` | `tools/test_ozeti.py` | pytest ve Vitest sonuçları, kapsama, gereksinim izlenebilirliği | 3.2 |
| `docs/v2/faz4/olcum/mccabe-*.csv`, `mccabe-ozet.json` | `tools/mccabe.py` | Fonksiyon ve modül karmaşıklığı | 5 |
| `docs/v2/faz4/olcum/yayin-testleri.json` | 17.12.2026 tarihli test çıktıları | Yayın ortamı, yayın testleri, bulgular | 3.5, 4.1, 6 |
| `docs/v2/faz3/kod-inceleme-kayitlari.md` | Ekip | KR kayıtları | 4.2 |
| `.github/workflows/ci.yml` | Ekip | CI adımları | 3.2 |
| `docs/v2/README.md` | Ekip | Faz 3 belgelerinin sürümleri | 2 |

# 2. Faz 3 çıktılarının gözden geçirilmesi

::not Faz 3 belgelerinin ve kodunun elle incelemesi yapılmadı. Bu bölüm inceleme yapıldıktan sonra yazılacak.

Gözden geçirmenin otomatik kısmı yapıldı. `tools/check_docs.py` {belge_sayisi} belgeyi denetledi. Sonuç "{belge_sonuc}" oldu. Araç göreli bağlantıları, bölüm çapalarını, durum satırı ile değişiklik geçmişinin uyumunu, belge dizinindeki sürümleri ve karar tablosu atıflarını denetler.

İncelenecek Faz 3 belgeleri aşağıdadır ({T:faz3}). İnceleme KK-1 belge kapısının kontrol listesiyle yapılır. Bulgular KR kaydına yazılır.

::tablo faz3 | İncelenecek Faz 3 belgeleri

# 3. Testler

## 3.1. Test yaklaşımı ve seviyeleri

Test planı 5 test seviyesi tanımlar ({T:seviyeler}). Beyaz kutu testleri kodun iç yapısını bilerek yazılır. Birim, entegrasyon ve mimari kural testleri bu türdendir. Kara kutu testleri uygulamayı kullanıcı gibi kullanır. Özellik haritasının taraması, uçtan uca akış ve yayın testleri bu türdendir.

::tablo seviyeler | Test seviyeleri ve bu fazdaki durumları
| Seviye | Tür | Araç | Bu fazda |
|---|---|---|---|
| Birim | Beyaz kutu | pytest, Hypothesis, Vitest | Yapıldı (3.2) |
| Entegrasyon: servis, veritabanı, API | Beyaz kutu | pytest, FastAPI TestClient | Yapıldı (3.2) |
| Sistem: özellik haritası | Kara kutu | Playwright sürücüsü, axe-core | Tam tarama yapılmadı (3.4). Uçtan uca akış yapıldı (3.5). |
| Model denetimi | Biçimsel | TLA+ | Bu raporun kapsamında değil |
| Kabul: kullanılabilirlik | Kara kutu | 5 katılımcı, 5 görev | Yapılmadı |

## 3.2. Otomatik testler

CI her PR'da ve `v2` dalındaki her push'ta {ci_adim} adım çalıştırır ({T:ci}). Adımlardan biri kalırsa PR birleşmez.

::tablo ci | CI adımları

Testler {test_tarih} tarihinde geliştirme bilgisayarında (Windows 11) çalıştırıldı. Arka uçta {be_test} test vardı ve {be_kaldi} test kaldı. {be_atlandi} test atlandı. Atlanan test bağlantı anahtarı dosyasının izinlerini denetler ve POSIX dosya izinleri ister. Bu yüzden Windows'ta atlanır, CI'da (Linux) çalışır. Testlerin gruplara dağılımı aşağıdadır ({T:gruplar}).

::tablo gruplar | Arka uç testlerinin gruplara dağılımı

Kapsama yalnız `api`, `services` ve `repository` katmanlarında ölçülür. Toplam kapsama %{be_kapsama} olarak ölçüldü. CI eşiği %80'dir ({T:kapsama}).

::tablo kapsama | Arka uç kapsaması

Ön yüzde {fe_dosya} test dosyasında {fe_test} test vardı ve {fe_kaldi} test kaldı. Satır kapsaması %{fe_satir}, dal kapsaması %{fe_dal}, fonksiyon kapsaması %{fe_fonk} olarak ölçüldü. CI eşiği her ölçü için %70'tir.

Testler karşıladıkları gereksinimi etiketle gösterir. Arka uçta etiket `@pytest.mark.req("BR-12")` biçimindedir. Ön yüzde etiket test adındadır, örneğin `[FR-05]`. {T:izlenebilirlik}, gereksinimler belgesindeki kodlardan kaçının en az bir testte geçtiğini gösterir.

::tablo izlenebilirlik | Gereksinim kodlarının testlerdeki karşılığı

Testte geçmeyen kodların nedenleri:

- NFR-01, NFR-02 ve NFR-03'ü test değil CI adımları denetler. Bu adımlar McCabe eşiği, kapsama eşiği ve güvenlik taramalarıdır.
- NFR-09 kullanılabilirlik testiyle ölçülür. Bu test yapılmadı.
- FR-25'in durum adımları, sekmeler, özet kartı ve paket ekleme kısmı kodlandı. Bu kısmın testlerinde FR-25 etiketi yok. "Müşteri linki açtı" bildirimi ve hatırlatma kodlanmadı.
- FR-31'deki bildirim listesi kodlanmadı.

NFR-11 için yerel bir zamanlı test de vardır: `tests/test_search_performance.py`. Test 10.000 araçlık sentetik veride aramanın süresini ölçer.

## 3.3. Test teknikleri ve örnekler

Test planı 8 test tekniği öngörür. Teknikler test girdilerini seçmek için kullanılır. Kara kutu teknikleri girdiyi gereksinimden seçer. Beyaz kutu teknikleri kodun yapısına bakar. Her tekniğin projedeki yeri ve örnek testi aşağıdadır ({T:teknikler}). Örnekler depodaki testlerden olduğu gibi alındı.

::tablo teknikler | Test teknikleri ve projedeki uygulamaları

### 3.3.1. Sınır değer analizi

Sınır değer analizi, hataların çoğunun aralıkların uçlarında çıktığı varsayımına dayanır. Test, aralığın iki ucunu ve uçların hemen dışını dener. BR-08'e göre giriş km'si 0 ile 2.000.000 arasında bir tam sayıdır. İlk test 0, 1, 1.999.999 ve 2.000.000 değerlerinin kabul edildiğini denetler. İkinci test −1, 2.000.001 ve boş değerin reddedildiğini ve hatanın `km_in` alanında gösterildiğini denetler ({K:km}).

::kod km | `tests/test_intake.py`: giriş km'sinin sınırları (BR-08)

### 3.3.2. Denklik sınıfları

Denklik sınıfı, sistemin aynı biçimde işlediği girdilerin kümesidir. Her sınıftan bir değer denemek yeterlidir. Türk plakasının 3 parçası vardır ve her parçanın bir geçerli aralığı vardır: il kodu 01 – 81, harf sayısı 1 – 3, rakam sayısı 2 – 4. Testteki her satır bir sınıfı ya da bir sınırı dener ({K:plaka}). `00 A 12` il kodunun alt sınırının altındadır ve reddedilir. `34 ABC 1234` geçerli sınıftandır ve kabul edilir.

::kod plaka | `tests/test_plate_phone.py`: Türk plakasının denklik sınıfları ve sınırları (BR-04)

### 3.3.3. Durum geçiş testi

Durum geçiş testi, bir nesnenin izinli ve izinsiz bütün geçişlerini dener. İş emrinin {durum_sayisi} durumu vardır. Test her kaynak ve hedef durum çiftini 4 aktörle dener: servis sahibi, danışman, teknisyen ve sistem. Toplam {gecis_hucre} test vardır. İzinli {gecis_izinli} geçiş ve geçişi yapabilecek aktörler tablodadır ({K:gecis}). İzinli geçişte durum değişir ve geçmişe 1 kayıt yazılır. İzinsiz geçişte sistem çakışma ya da yetki hatası verir; durum ve geçmiş değişmez.

::kod gecis | `tests/test_workflow.py`: izinli geçişler ve aktörleri (BR-12)

**Belge ile kod farkı.** Test planı 16 izinli geçiş yazar. Mimari kararlar belgesi 17 izinli geçiş yazar. Testteki tabloda {gecis_izinli} durum çifti vardır. Belgeler bu tabloyla karşılaştırılıp düzeltilmelidir.

### 3.3.4. Karar tablosu

Karar tablosu, koşulların her birleşimine bir sonuç bağlar. Gereksinimlerdeki 5 karar tablosunun 5'i de test edildi ({T:kararlar}). Örnekteki test KT-4'ün 4 sütununu dener. Onaylı tutar ile ödenen tutarın birleşimi ödeme durumunu belirler ({K:kt4}).

::tablo kararlar | Karar tabloları ve testleri
::kod kt4 | `tests/test_payments.py`: KT-4 ödeme durumu tablosunun sütunları

### 3.3.5. Özellik tabanlı test

Özellik tabanlı testte girdileri araç üretir. Test tek bir örneği değil, her girdide doğru kalması gereken bir özelliği denetler. Projede Hypothesis kütüphanesi kullanıldı ve {n_given} test bu yolla yazıldı. Örnekteki test her geçerli Türk plakasını rastgele boşluk, tire ve küçük harfle yazar. Normalleştirme her yazımda aynı sonucu vermelidir ({K:hypothesis}).

::kod hypothesis | `tests/test_plate_phone.py`: plakanın yazımdan bağımsız normalleştirilmesi (BR-04)

### 3.3.6. Hata tahmini

Hata tahmini, deneyime dayanarak olası hatalardan test üretir. Projede 3 hata türü hedeflendi: çift gönderim, aynı anda iki işlem ve başka kullanıcının kaydına erişim. Örnekteki test müşterinin kararı iki kez göndermesini dener. Bu durum çift tıklamada, geri tuşunda ya da iki sekmede oluşur. İkinci gönderim yeni kayıt yazmaz ({K:cift}). `tests/test_api_concurrency.py` dosyasındaki {n_yaris} test aynı anda gelen iki isteğin yarışını sınar. Örneğin iki danışman aynı iş emrine aynı anda plan atarsa biri kazanır, diğeri çakışma (409) alır.

::kod cift | `tests/test_approvals.py`: çift gönderim (BR-10)

### 3.3.7. Beyaz kutu: dal kapsaması ve yapısal kurallar

Beyaz kutu testleri kodun yapısını bilerek yazılır. Dal kapsaması, her koşulun iki yönünün de testte çalışıp çalışmadığını ölçer. Arka uçta dal kapsaması %{be_dal} olarak ölçüldü ({T:kapsama}). Yapısal kural testleri kodu çalıştırmaz, kaynak kodu okur. {n_mimari} test katman sınırlarını, durum alanının yazıldığı yeri ve servislerde yasak API'leri denetler. Örnekteki test iş emrinin durum alanına yalnız `workflow.transition` fonksiyonunun yazdığını denetler ({K:yapisal}). Aynı dosyadaki ikinci test, aracın `workflow.py`'deki yazımı gerçekten bulduğunu denetler. Böylece kural boş geçemez.

::kod yapisal | `tests/architecture/test_status_writes.py`: durumu yalnız geçiş fonksiyonu yazar

### 3.3.8. Ön yüz testleri

Ön yüz testleri ekranı kullanıcının gördüğü gibi sınar. Testler öğeleri rolü ve adıyla bulur, örneğin "Kabul et ve iş emri aç" düğmesi. Bu yöntem, öğelerin ekran okuyucuya doğru adla göründüğünü de dolaylı olarak denetler. Örnekteki test 2 zorunlu fotoğraf eksikken kabulü dener. İstek sunucuya gitmez ve ekran eksik açıları yazar ({K:onyuz}).

::kod onyuz | `frontend/src/pages/staff/IntakePage.test.tsx`: eksik fotoğrafla kabul (BR-08)

## 3.4. Tam tarama ve keşif turu

::not Tam tarama ve keşif turu bu raporun tarihine kadar yapılmadı. KK-4 test tamamlama kapısı ve KK-5 yayın kapısı ikisini de ister.

Özellik haritasında {harita_dosya} özellik dosyası var. Tam tarama her dosyayı yayın adresinde baştan sona sürer ve her özellik için PASS ya da FAIL yazar. Keşif turu uygulamayı plansız kullanarak hata arar. Sonuçlar bu bölüme tablo olarak eklenecek.

## 3.5. Yayın testleri

Yayın testleri 2 gruba ayrılır. Pre-production testleri yayından önce, üretime benzeyen bir ortamda yapılır [5]. Production testleri yayından sonra, yayın adresinde yapılır [6]. Yaygın test türleri ve bu projedeki karşılıkları aşağıdadır ({T:turler}).

::tablo turler | Yaygın yayın testi türleri ve bu projedeki karşılıkları
| Ortam | Test türü | Ne sınar | Bu projede |
|---|---|---|---|
| Pre-production | Duman testi | Derleme açılıyor mu, kritik birkaç istek çalışıyor mu | Yapıldı |
| Pre-production | Gerileme testi | Bütün otomatik testlerin yeniden çalışması | Yapıldı (CI) |
| Pre-production | Performans ve yük | Yanıt süresi, yük altında hata | Yapıldı (NFR-11, ayrı konteyner) |
| Pre-production | Kullanıcı kabul testi | Paydaşın beklentisi | Uçtan uca akışla kısmen |
| Pre-production | Operasyonel kabul [4] | Yedekleme, geri yükleme, kurtarma | Yapıldı |
| Production | Yayın sonrası duman testi | Yayından hemen sonra kritik yollar | Yapıldı |
| Production | Güvenlik denetimi | Erişim, çerez, CSRF, TLS, portlar | Yapıldı |
| Production | Kaos mühendisliği | Bilerek verilen hataya dayanıklılık | Süreç çökmesi yapıldı |
| Production | Mavi-yeşil, kanarya, A/B, gölge testi | Yeni sürümün kullanıcıların bir kısmında denenmesi | Yapılmadı: tek makine, gerçek kullanıcı yok |
| Production | Sentetik izleme ve gerçek kullanıcı izleme [7] | Sürekli erişilebilirlik ve performans | Yapılmadı: dış izleme hesabı yok |

### 3.5.1. Pre-production testleri

::tablo onuretim | Pre-production testleri

### 3.5.2. Yayın sonrası duman testi

::tablo duman | Yayın sonrası duman testi

### 3.5.3. Güvenlik

Güvenlik testinde {guv_denetim} denetim yapıldı. {guv_gecti} denetim beklenen sonucu verdi ({T:guvenlik}). HSTS başlığının olmaması bulgu olarak kaydedildi (B-01).

::tablo guvenlik | Güvenlik denetimleri

### 3.5.4. Yük

{yuk_kullanici} sanal kullanıcı {yuk_sure} saniye boyunca istek gönderdi. Kullanıcılar istekler arasında {yuk_bekleme} saniye bekledi ve tek bir oturumu paylaştı. Toplam {yuk_istek} istekte hata olmadı. Uç noktaların %95'lik süreleri en çok {yuk_p95_max} ms olarak ölçüldü ({T:yuk}, {F:yuk}).

::tablo yuk | Yük testi: uç nokta başına yanıt süreleri
::sekil yuk | Yük testi: uç nokta başına ortanca ve %95'lik yanıt süresi

Konteynerin bellek kullanımı {yuk_bellek} MB arasında kaldı. İşlemci kullanımı %{yuk_islemci} arasındaydı. 7 saniyelik 2 yanıt testin ilk saniyelerinde, 15 kullanıcı aynı anda bağlanırken ölçüldü (B-05).

### 3.5.5. NFR-11: 10.000 araçta genel arama

Ölçüm yayın makinesinde, ayrı bir geçici konteynerde yapıldı. Canlı veritabanı değişmedi. Konteyner {nfr_arac} sentetik aracı API üzerinden {nfr_yukleme} saniyede yükledi. Sonra 10 sorgu 10'ar kez çalıştı. En uzun arama {nfr_en_uzun} ms sürdü. Eşik {nfr_esik} ms olarak tanımlıdır ({T:nfr11}). Sorgu başına sonuçlar Ek B'dedir.

::tablo nfr11 | NFR-11 ölçümü

NFR-11 eşiği yerel ortam içindir. Bu ölçüm 1 OCPU'luk yayın makinesinde yapıldı. Genel arama plakaya, şasi numarasına, telefona ve müşteri adına bakar. Bu yüzden marka ve model sorguları sonuç döndürmedi.

### 3.5.6. Uçtan uca akış

Akış Playwright ve API çağrılarıyla 34 ABC 123 plakalı araçta sürüldü. Kabul ve müşteri kararı arayüzden yapıldı. Akışın {e2e_adim} adımından {e2e_gecti} adım geçti ({T:uctanuca}).

::tablo uctanuca | Uçtan uca akış

### 3.5.7. Operasyonel kabul ve dayanıklılık

::tablo operasyon | Operasyonel kabul ve dayanıklılık testleri

Geri yükleme konteyneri, diski ve yedek dosyası testten sonra silindi.

### 3.5.8. Testlerin canlıda bıraktığı veri

::liste canlida

# 4. Hatalar ve kod inceleme kayıtları

## 4.1. Bulunan hatalar ve düzeltmeler

v2'de hatalar GitHub issue olarak kaydedilmedi. Kod incelemesinde bulunan hatalar KR kaydına, yayın testlerinde bulunanlar bu rapora yazıldı. Yayın testleri {bulgu_sayisi} düşük önemli bulgu verdi ({T:bulgular}). B-04 canlıda giderildi, diğerleri açıktır.

::tablo bulgular | Yayın testlerinin bulguları

## 4.2. KR kayıtları

KR kaydında {kr_sayisi} kayıt var ({T:kr}). Düşük önemli kayıt sayısı {kr_dusuk}, ertelenen kayıt sayısı {kr_ertelendi} olarak sayıldı.

::tablo kr | Kod inceleme kayıtları

## 4.3. Açık bulgular

Bu raporun tarihinde {acik_bulgu} yayın bulgusu ve {kr_ertelendi} KR kaydı açıktır. Önerilen sıra:

1. B-01 ve B-02: Caddy ayarı ve uvicorn başlatma seçeneği düzeltilir.
2. B-04: `render/seed.py` servisin fatura bilgisini de yükler.
3. B-03: Bulgu KR kaydına işlenir.
4. KR-01 – KR-06: Ertelenen kayıtlar faz sonunda toplu düzeltilir.

# 5. McCabe karmaşıklığı

## 5.1. Yöntem

Çevrimsel karmaşıklık, bir fonksiyondaki bağımsız yolların sayısıdır [1]. Akış çizgesinde M = E − N + 2P'dir. E kenar sayısı, N düğüm sayısı, P bağlı bileşen sayısıdır. Tek bir fonksiyonda P = 1'dir ve M karar noktası sayısının 1 fazlasına eşittir.

Arka uç radon {mc_radon} ile ölçüldü [2]. Radon koşulları, döngüleri, `except` bloklarını, `assert` deyimlerini, kavrayışları (comprehension) ve mantıksal işleçleri karar noktası sayar. Ön yüz ESLint {mc_eslint} ile, `complexity` kuralıyla ölçüldü [3]. ESLint koşulları, döngüleri, `case` ve `catch` dallarını, koşullu ifadeyi ve mantıksal işleçleri sayar. Ölçüm fonksiyon ve metot başınadır. Test dosyaları, test yardımcıları ve üretilmiş tür dosyası ölçülmedi.

Radon fonksiyonları karmaşıklığa göre 6 dereceye ayırır ({T:dereceler}). CI eşiği her PR'da zorlar. Arka uçta xenon B derecesinin üstünü reddeder. Ön yüzde ESLint 10'un üstünü reddeder.

::tablo dereceler | Radon dereceleri
| Derece | Karmaşıklık | Radon'un açıklaması |
|---|---|---|
| A | 1 – 5 | Düşük risk, basit blok |
| B | 6 – 10 | Düşük risk, iyi yapılandırılmış blok |
| C | 11 – 20 | Orta risk, biraz karmaşık blok |
| D | 21 – 30 | Orta ve yüksek arası risk |
| E | 31 – 40 | Yüksek risk, karmaşık blok |
| F | 41 ve üstü | Çok yüksek risk, hataya açık blok |

Ölçümü `tools/mccabe.py` yapar ve sonucu `docs/v2/faz4/olcum/` altındaki 3 kayda yazar. Ölçüm {mc_tarih} tarihinde yapıldı. CI'daki radon raporu arka uç ortalamasını {mc_sinifli_ort} gösterir. Bu raporun arka uç ortalaması ise {mc_be_ort} olarak ölçüldü. Fark, CI raporunun sınıfları da saymasından gelir. Pydantic modelleri gibi dallanmasız sınıflar ortalamayı düşürür.

**Örnek hesap.** `_due_date` fonksiyonu tahsilatın vade tarihini denetler ({K:ornek}).

::kod ornek | `src/servisflow/services/payments.py`, `_due_date` fonksiyonu

Fonksiyonda 2 `if` ve 2 `and` vardır. Her biri bir karar noktasıdır. Karar noktası sayısı 4 olduğu için M = 4 + 1 = 5'tir. Radon da {ornek_cc} ölçer. Fonksiyonun derecesi A'dır.

## 5.2. Genel ve katman bazında sonuçlar

Toplam {mc_toplam} fonksiyon ölçüldü. Hiçbir fonksiyonun karmaşıklığı 10'u geçmiyor. A derecesindeki fonksiyonların oranı %{mc_a_yuzde} olarak ölçüldü ({T:katman}). Karmaşıklık değerlerinin dağılımı aşağıdadır ({F:dagilim}).

::tablo katman | Katman bazında McCabe sonuçları
::sekil dagilim | Karmaşıklık değerlerinin dağılımı (fonksiyonların yüzdesi)

## 5.3. Modül bazında sonuçlar

Arka uçta {mc_be_dosya}, ön yüzde {mc_fe_dosya} dosya ölçüldü. En az 5 fonksiyonu olan dosyalardan ortalaması en yüksek 10 dosya aşağıdadır ({T:modul}). Bütün dosyalar Ek A'dadır.

::tablo modul | Ortalaması en yüksek 10 dosya (en az 5 fonksiyon)

## 5.4. En karmaşık fonksiyonlar

Karmaşıklığı 9 ya da 10 olan {mc_9_10} fonksiyon var ({T:en}).

::tablo en | Karmaşıklığı 9 ya da 10 olan fonksiyonlar

## 5.5. Yorum

**Eşik tutuyor.** CI ilk PR'dan beri fonksiyon başına 10 eşiğini zorluyor. Bu yüzden 10'u geçen fonksiyon yok.

**Fonksiyonlar eşiğe yığılıyor.** {mc_on} fonksiyon tam 10'dadır, 11 ve üstü yoktur. Bu dağılım, eşiği aşan fonksiyonların bölünerek 10'a indirildiğini gösterir. Eşikteki bir fonksiyon, bir sonraki koşul eklendiğinde yeniden bölünmek zorunda kalır.

**Karmaşıklık servis katmanında toplanıyor.** `services` katmanının ortalaması {mc_srv_ort}, `api` katmanının ortalaması {mc_api_ort} olarak ölçüldü. `api` katmanındaki en yüksek değer {mc_api_max} olarak ölçüldü. Bu sonuç, iş kurallarını servis katmanına koyan katman kararıyla (ADR-001) tutarlıdır. API yolları girdiyi alır, servisi çağırır ve yanıtı kurar.

**Eşikteki arka uç fonksiyonları kural tablosudur.** `normalize_plate` plakayı, `clean_text` metni normalleştirir. `_check_angles` kabul fotoğraflarını, `_open_decisions` müşteri kararlarını denetler. Bu fonksiyonların dalları birbirinden bağımsız koşullardır. `normalize_plate` ve `clean_text` için ayrı test dosyaları vardır: `tests/test_plate_phone.py` ve `tests/test_text.py`.

**Ön yüzde sayı aracın sayma biçiminden etkilenir.** ESLint her ok fonksiyonunu ayrı fonksiyon sayar. Ön yüzdeki {mc_fe_fonk} fonksiyonun {mc_adsiz} tanesi adsız ok fonksiyonudur ve çoğu tek satırlık olay işleyicisidir. Ön yüz ortancasının 1 olmasının nedeni budur. ESLint mantıksal işleçleri de sayar. `TextField`, `TextArea` ve `Button` bileşenleri isteğe bağlı özelliklerini bu işleçlerle işler. Bu bileşenlerin akışı basittir, ama karmaşıklık değeri 10'a ulaşır.

**Öneri.** Eşikteki {mc_on_be} arka uç fonksiyonu, koşulları bir tabloda tutan bir yapıya çevrilebilir. Yeni kod için eşiği 8'e indirmek ekibin kararıdır.

# 6. Devreye alma

## 6.1. Yöntem ve platform seçimi

Uygulama tek köken olarak yayınlanır. FastAPI hem API'yi hem ön yüzün derlenmiş dosyalarını sunar (ADR-017). Yayın ortamı için {platform_sayisi} seçenek denendi ya da değerlendirildi ({T:platformlar}).

::tablo platformlar | Denenen ve değerlendirilen yayın ortamları

Vercel denemesinin sonucu seçimi belirledi. Sunucusuz platformda her kopyanın kendi geçici veritabanı vardır. Oturumu ve veriyi tek veritabanında tutmak için tek süreçli bir sanal makine seçildi [8].

## 6.2. Yayın ortamı ve kurulum

::tablo ortam | Yayın ortamı

Kurulum şu adımlarla yapıldı:

1. Oracle Cloud'da ağ ve sanal makine OCI CLI ile oluşturuldu. Güvenlik kuralları yalnız 22, 80 ve 443 portlarına izin verir.
2. Makineye 4 GB takas alanı eklendi. Makinenin güvenlik duvarında 80 ve 443 açıldı.
3. Docker ve Caddy Ubuntu paketlerinden kuruldu.
4. `v2` dalı indirildi ve imaj `render/Dockerfile` ile derlendi.
5. Konteyner `servisflow-veri` diskiyle ve `unless-stopped` yeniden başlatma kuralıyla başlatıldı. Uygulamaya yalnız makinenin içinden erişilir.
6. Caddy HTTPS sertifikasını Let's Encrypt'ten aldı ve istekleri uygulamaya iletir.

İlk açılışta demo verisi ve demo iş emirleri yüklenir. Veri kalıcı diskte durduğu için sonraki açılışlarda yeniden yüklenmez.

## 6.3. Bilinen kısıtlar

::liste kisitlar

## 6.4. Yayın kaydı ve KK-5 durumu

İlk yayın {yayin_tarih} tarihinde, `v2` dalının {kod_commit} commit'iyle yapıldı. Yayın adresi {adres} olarak kaydedildi.

KK-5 yayın kapısı {kk5_kosul} koşul ister ({T:kk5}). Koşullardan {kk5_evet} tanesi karşılandı. KK-5 geçilmedi. `v2` dalından `main` dalına sürüm PR'ı açılmadı.

::tablo kk5 | KK-5 yayın kapısının koşulları

# 7. Kaynaklar

::kaynaklar
[1] T. J. McCabe, "A Complexity Measure," IEEE Transactions on Software Engineering, cilt SE-2, sayı 4, s. 308–320, 1976.
[2] Radon belgeleri, "Introduction to Code Metrics." https://radon.readthedocs.io/en/latest/intro.html
[3] ESLint belgeleri, "complexity." https://eslint.org/docs/latest/rules/complexity
[4] Wikipedia, "Operational acceptance testing" (ISTQB tanımı). https://en.wikipedia.org/wiki/Operational_acceptance_testing
[5] TechTarget, "Staging environment." https://www.techtarget.com/it-infrastructure/definition/staging-environment
[6] Microsoft Learn, "Shift right to test in production." https://learn.microsoft.com/devops/deliver/shift-right-test-production
[7] MDN, "Performance monitoring: RUM vs. synthetic monitoring." https://developer.mozilla.org/en-US/docs/Web/Performance/Guides/Rum-vs-synthetic
[8] Oracle, "Always Free Resources." https://docs.oracle.com/iaas/Content/FreeTier/resourceref.htm

::sayfa

# Ek A. Modül bazında McCabe tablosu

::tablo ekmodul | Bütün dosyaların McCabe sonuçları

# Ek B. NFR-11 sorgu sonuçları

::tablo eknfr | NFR-11: sorgu başına arama süreleri
