# Faz 1 · Kapsam ve gereksinimler

> **Durum:** v0.5 taslak · 06.12.2026 · Tahsilat K3'ten K8'e taşındı (öneri) · ekip incelemesi bekliyor
>
> **Dayandığı belgeler:** [problem ve değer](../02-tanimlama/problem-ve-deger.md) · [personalar](../02-tanimlama/personalar.md) · [kullanıcı hikâyeleri](../02-tanimlama/kullanici-hikayeleri.md) · [veri modeli](../03-yapi/veri-modeli.md) · [iş emri durumları](../03-yapi/is-emri-durumlari.md) · [ekran envanteri](../03-yapi/ekran-envanteri.md)
>
> Bu belgedeki UC, FR, BR ve NFR numaraları v2'ye aittir; v1 raporlarındaki aynı numaralarla karıştırılmamalıdır.

## 1. Problem ve çözüm

**Problem.** Bağımsız servislerde araç kabulü, ek iş onayı ve müşteri bilgilendirmesi telefonla ve kâğıtla yürüyor. Danışman müşteriye ulaşmaya çalışırken usta onay beklerken duruyor; araç sahibi görmediği işe para ödediğini düşünüyor; sözlü onay sonradan tartışma çıkarıyor.

**Çözüm.** ServisFlow v2, aracı plakayla bulup fotoğraflı ve kilitli bir kabul belgesiyle teslim alan, teknisyenin bulgularını renk ve fotoğrafla kaydeden ve ek işleri müşteriye bir linkle kalem kalem onaylatan bir servis yönetim uygulamasıdır.

**v1'den farkı.** v1 tek kullanıcılı bir iş takibiydi (ustalar sisteme girmiyordu). v2'de üç personel rolü (servis sahibi, danışman, teknisyen) ve giriş yapmadan link üzerinden karar veren araç sahibi var. v1'de doğrulanmış kararlar korunur: tamsayı kuruş, UTC saklama ve İstanbul günü, plaka normalizasyonu, tek koşullu güncellemeyle idempotent işlemler, CAPTCHA'lı giriş, genel hata mesajları.

### Örnek senaryo (veriler sentetiktir)

1. Elif Hanım, 34 ABC 123 plakalı aracını frenlerden ses geldiği için getirir.
2. Danışman Murat plakayla aracı bulur, giriş km'sini (84.200), şikâyeti ve dört açı fotoğrafını kaydeder; Elif Hanım kabul beyanını onaylar. Kabul belgesi kilitlenir, iş emri **Açık** durumunda açılır.
3. Murat söz verilen teslim saatini girer ve teknisyen Hasan'ı atar; iş emri **Teşhis**'e geçer.
4. Hasan telefonundan iki bulgu girer: ön balata **kırmızı** (fotoğraflı), arka balata **sarı** (fotoğraflı). Her birine işçilik ve parça kalemi önerir.
5. Murat önerilen kalemleri fiyatlandırır: ön balata 1 saat × 1.500 TL işçilik + 1 takım × 2.400 TL parça = 3.900,00 TL + %20 KDV 780,00 TL = **4.680,00 TL**; arka balata 1 saat × 1.500 TL + 1 takım × 1.900 TL = 3.400,00 TL + 680,00 TL KDV = **4.080,00 TL**. "Onay iste" der; sistem linki ve mesaj metnini üretir, iş emri **Onay bekliyor**'a geçer. Murat metni WhatsApp'tan gönderir.
6. Elif Hanım linki açar, fotoğrafları görür, ön balatayı **onaylar**, arkayı **"Şimdilik değil"** der, adını yazıp gönderir. Onaylanan toplam 4.680,00 TL olarak kaydedilir; iş emri **İşlemde**'ye geçer.
7. Hasan işi bitirir, **Teslime hazır** der. Murat çıkış km'sini girer, Elif Hanım teslim beyanını onaylar; sistem servis fişini üretir, iş emri **Teslim edildi** olur ve link kapanır. Arka balata, araç kartında "ertelenen işler" arasında kalır.

## 2. Kapsam

### 2.1. MVP kapsamı

MVP, kullanıcı hikâyelerindeki **Must** hikâyelerdir (M1–M11), aşağıdaki kapsam kararlarıyla daraltılmış hâliyle:

- Rol bazlı giriş; servis bilgileri ve personel yönetimi (M11)
- Plaka, şasi, telefon ve adla genel arama; hızlı araç kaydı; araç kartı ve geçmiş (M1, M2)
- Fotoğraflı ve kilitli dijital araç kabulü (M3)
- İş emri, işçilik ve parça kalemleri, KDV'li tutar hesabı (M4)
- İş emri durum yaşam döngüsü ve atölye panosu (M9)
- Teknisyenin iş listesi ve renkli, fotoğraflı bulgu kaydı (M5, M6)
- Müşteri linkiyle kalem bazlı ek iş onayı (M7, M8)
- Kontrol listeli teslim ve servis fişi (M10)

### 2.2. Kapsam kararları

| No | Karar | Gerekçe | Durum |
|---|---|---|---|
| K1 | **Tek servis kurulumu.** Uygulama bir servis için kurulur; çok kiracılı kayıt (servislerin kendi kendine üye olması) yok. İlk yönetici hesabı kurulum betiğiyle açılır. `servisId` alanı modelde ileriye dönük kalır. | Kiracılar arası veri yalıtımı ayrı ve büyük bir güvenlik yükü; MVP'nin değerini değiştirmiyor. | Öneri |
| K2 | **Mesaj gönderimi yok.** Sistem link ve hazır mesaj metnini üretir; danışman WhatsApp ya da SMS ile kendisi gönderir. | Mesaj servisi entegrasyonu ücretli ve dış bağımlılık. | Kabul edildi |
| K3 | **e-Fatura / e-Arşiv yok.** Kapanışta yalnız servis fişi üretilir. | GİB entegrasyonu özel entegratör gerektiriyor. | Kabul edildi |
| K4 | **Stok ve katalog yok.** Parça kalemi serbest metinle (ad, miktar, birim, birim fiyat) girilir. Araç tipi, parça ve bakım planı katalogları (TecDoc vb.) yok. | Katalog verisi lisanslı; stok ayrı bir ürün alanı. | Stok: kabul edildi · Katalog: öneri |
| K5 | **İmza yerine beyan.** Kabulde, onayda ve teslimde kişi adını yazar ve beyan kutusunu işaretler. Elle çizilen imza MVP dışında kalır. | İmzanın saklanması ve kanıt değeri ayrı bir iş; MVP'de beyan yeterli. Tasarımda imza alanı var (S6, S9b) ve React'te çizim teknik olarak kolay; Faz 3'te yeniden değerlendirilebilir. | Öneri |
| K6 | **Kişisel veri en aza indirilir.** Müşteriden ad, telefon, kişi/şirket türü ve iletişim izni alınır; TCKN ve VKN tutulmaz. | Bu veriler yalnız e-Fatura için gerekliydi (K3). KVKK'nın veri en aza indirme ilkesi. | Öneri |
| K7 | **Çoklu şube ve çevrimdışı çalışma yok.** | Kapsamı dar tutmak. | Kabul edildi |
| K8 | **Should ve Could hikâyeler MVP dışı.** Zaman kalırsa önerilen sıra: S1 durum sayfası → S4 sonraki bakım → S3 randevu → S5 yönetici panosu → S2 tahsilat. | Önce Must akışını test edilmiş ve ölçülmüş biçimde bitirmek (v1'in "kapsamı sınırla, derinliği artır" dersi). | Öneri |

"Kabul edildi" kararlar proje sorumlusuyla netleşti; "Öneri" olanlar ekip incelemesinde kesinleşecek.

### 2.3. Kapsam dışı

- Mesaj gönderimi (WhatsApp, SMS), e-Fatura, e-Arşiv
- Stok, parça siparişi, parça ve araç katalogları, bakım planları
- Randevu takvimi, yönetici panosu, müşteri durum sayfası, sonraki bakım hatırlatması, tahsilat ve cari hesap (Should; K8)
- Ruhsat okuma, sigorta/hasar dosyası, ertelenen iş hatırlatması, muhasebeci erişimi (Could)
- Çok kiracılı kayıt, çoklu şube, çevrimdışı çalışma, koyu tema, mobil uygulama (uygulama mobil web olarak çalışır)
- Pano üzerinde sürükle-bırak ile durum değiştirme (durum iş emri ekranından değişir)

## 3. Aktörler ve roller

| Aktör | Sistemdeki rolü | Ne yapar |
|---|---|---|
| Servis sahibi | `yönetici` | Servis ayarları ve personel; danışmanın yapabildiği her şey |
| Servis danışmanı | `danışman` | Arama, araç kaydı, kabul, iş emri, fiyatlandırma, onay isteme, kapanış |
| Teknisyen | `teknisyen` | Kendisine atanan iş emirleri, bulgu ve kalem önerisi, iş durumunu ilerletme |
| Araç sahibi | — (giriş yok) | Yalnız kendisine gönderilen linkten ek işlere karar verir |
| Sistem | — | Zaman damgası, link üretimi, tutar hesabı, durum geçişi denetimi |

### Rol ve yetki matrisi

| Eylem | Yönetici | Danışman | Teknisyen | Araç sahibi (link) |
|---|---|---|---|---|
| Personel ekleme, rol değiştirme, pasifleştirme | Evet | — | — | — |
| Servis bilgileri ve varsayılanlar (saat ücreti, KDV) | Evet | — | — | — |
| Arama, araç ve müşteri kaydı, araç kartı | Evet | Evet | — | — |
| Araç kabulü | Evet | Evet | — | — |
| İş emri: teknisyen atama, kalem ekleme, fiyatlandırma | Evet | Evet | — | — |
| Bulgu ekleme ve fiyatsız kalem önerme | Evet | Evet | Yalnız atandığı iş emrinde | — |
| Onay isteme; telefonla alınan kararı kaydetme | Evet | Evet | — | — |
| Kalem kararı (Onayla / Şimdilik değil) | — | — | — | Yalnız kendi linkinde |
| Durum geçişi | BR-12'ye göre | BR-12'ye göre | BR-12'ye göre, atandığı iş emrinde | Dolaylı (karar gönderince) |
| Atölye panosu | Evet | Evet | — | — |
| Teslim ve kapanış | Evet | Evet | — | — |

## 4. İş kuralları (BR)

| Kod | Kural |
|---|---|
| **BR-01** | Tutarlar TL'dir ve **kuruş cinsinden tamsayı** saklanır; hesaplarda `float` kullanılmaz. |
| **BR-02** | Birim fiyat ve saat ücreti **tam TL** girilir, 1–1.000.000 TL arasında olmalıdır. Miktar 0,01–1.000, işçilik süresi 0,01–100 saat arasıdır ve en fazla 2 ondalık içerir. |
| **BR-03** | Kalem matrahı = miktar × birim fiyat (işçilikte süre × saat ücreti); kuruşa **yarım yukarı** yuvarlanır. KDV = matrah × oran; kalem bazında kuruşa yarım yukarı yuvarlanır. Oranlar %0, %1, %10, %20; varsayılan servis ayarından gelir. İş emri toplamı saklanmaz, onaylı kalemlerden her seferinde hesaplanır. Örnek: 0,33 × 1.001 TL = 330,33 TL; %20 KDV 66,066 → 66,07 TL. |
| **BR-04** | Plaka boşluklar ve tireler kaldırılıp Latin büyük harfe çevrilerek normalize edilir. Türk plakası: il kodu 01–81, 1–3 harf (Ç, Ğ, İ, Ö, Ş, Ü hariç), 2–4 rakam (v1 kuralı). "Yabancı plaka" işaretlenirse biçim denetimi yerine 2–12 harf ve rakam kuralı uygulanır. Normalize plaka sistemde tekildir. |
| **BR-05** | Şasi numarası (VIN) isteğe bağlıdır; girilirse 17 karakterdir, I, O ve Q içermez ve tekildir. |
| **BR-06** | Müşteri telefonu zorunludur. Boşluk, tire ve parantez temizlenir, baştaki 0 atılır; sonuç 5 ile başlayan 10 haneli sayı olmalıdır (v1 kuralı). |
| **BR-07** | Müşteriden yalnız ad, telefon, tür (kişi/şirket) ve iletişim izni alınır; TCKN ve VKN tutulmaz (K6). |
| **BR-08** | Giriş km'si 0–2.000.000 arası tamsayıdır; aracın son kaydedilen km'sinden düşükse gerekçe zorunludur. Ön, arka, sol ve sağ fotoğrafları zorunludur; hasar fotoğrafı isteğe bağlıdır. Kaydedilen kabul belgesi değiştirilemez. Bir aracın aynı anda en fazla bir açık (teslim edilmemiş ve iptal edilmemiş) iş emri olabilir. |
| **BR-09** | İş emri **Açık** durumundayken eklenen kalemler müşterinin kabulde istediği işlerdir ve onaylı başlar (kanal: yüz yüze). Sonra eklenen her kalem **önerildi** başlar ve müşteri kararı ister: Onayla → onaylandı, Şimdilik değil → ertelendi. Onaylı olmayan kalem yapılmaz, toplama ve servis fişine girmez; önerilen ve ertelenen kalemler ayrıca gösterilir. |
| **BR-10** | Fiyatı eksik kalem onaya gönderilemez. Müşteri gösterilen her kalem için karar vermeden gönderemez. Verilen karar kesindir; değişiklik için danışman yeni kalem önerir. Onay kaydındaki tutar o anın **anlık kopyasıdır**. Onaylı kalemin fiyatı ve miktarı değiştirilemez. Aynı kararlar ikinci kez gönderilirse hiçbir şey değişmez (idempotent). |
| **BR-11** | Her iş emrinin en fazla bir müşteri linki vardır; sonraki onay isteklerinde aynı link kullanılır. Link anahtarı (token) en az 128 bit kriptografik rastgeleliktedir. İş emri **Teslim edildi** ya da **İptal** olunca link geçersizleşir. Geçersiz linkte yalnız genel bir mesaj ve servis telefonu gösterilir. |
| **BR-12** | Durum geçişleri yalnız [iş emri durumları](../03-yapi/is-emri-durumlari.md) tablosundakilerdir; diğerleri reddedilir. Her geçişin zamanı ve yapanı kaydedilir. Kimin tetiklediği aşağıdaki tablodadır. |
| **BR-13** | Bulgunun rengi zorunludur: yeşil "sorun yok", sarı "yakında", kırmızı "hemen". Sarı ve kırmızı bulguda not ve en az bir fotoğraf zorunludur. Renk hiçbir yerde tek başına kullanılmaz, yanında metni yazar. |
| **BR-14** | Kapanış yalnız **Teslime hazır** durumunda, önerildi durumunda kalem yokken, çıkış km'si giriş km'sinden küçük değilken ve teslim alanın adı ile beyanı alınmışken yapılır. Servis fişi onaylı kalemlerden üretilir; kapanıştan sonra iş emri, kalemler ve fiş değiştirilemez. |
| **BR-15** | Zamanlar UTC saklanır, `Europe/Istanbul` saatiyle gösterilir. Kayıt zamanlarını sistem atar, kullanıcı giremez. Söz verilen teslim zamanı geçmiş ve iş emri teslim edilmemişse iş emri "gecikti" metniyle gösterilir. |
| **BR-16** | Araç, müşteri, kabul belgesi, iş emri, onay kaydı ve servis fişi silinmez. Yalnız önerildi durumundaki kalem silinebilir. Personel silinmez, pasifleştirilir; sistemde en az bir aktif yönetici kalır. |

**BR-12 · Durum geçişlerini kim tetikler**

| Geçiş | Tetikleyen |
|---|---|
| (başlangıç) → Açık | Sistem: kabul kaydedilince iş emri açılır |
| Açık → Teşhis | Danışman: teknisyen atayınca |
| Açık → İşlemde | Danışman: teknisyen atayıp "teşhis gerekmiyor" seçince (periyodik bakım) |
| Teşhis → İşlemde | Teknisyen: "ek iş yok" |
| Teşhis → Onay bekliyor, İşlemde → Onay bekliyor | Sistem: danışman onay isteyince |
| Onay bekliyor → İşlemde | Sistem: gösterilen tüm kalemler yanıtlanınca ve en az bir onaylı kalem varsa |
| İşlemde → Parça bekliyor, Parça bekliyor → İşlemde | Danışman ya da teknisyen |
| İşlemde → Teslime hazır | Teknisyen: "işler bitti" |
| Teslime hazır → Teslim edildi | Danışman: kapanış (BR-14) |
| Açık → İptal, Teşhis → İptal | Danışman: müşteri vazgeçti; gerekçe zorunlu |
| Onay bekliyor → İptal | Danışman: hiç onaylı kalem yoksa; gerekçe zorunlu |

**Karar tabloları**

Aşağıdaki tablolar BR-12, BR-13 ve BR-14'ün koşul birleşimlerini tanımlar. Testler girdilerini bu tablolardan alır ([doğrulama çerçevesi](../faz2/dogrulama-cercevesi.md), Bölüm 3.3). E: evet, H: hayır.

**KT-1 · Müşteri kararından sonra iş emri durumu (BR-12, UC-06)**

| Koşul | 1 | 2 | 3 | 4 |
|---|:---:|:---:|:---:|:---:|
| İş emrinde daha önce onaylanmış kalem var mı? | E | E | H | H |
| Bu gönderimde en az bir kalem onaylandı mı? | E | H | E | H |
| **Sonuç** | İşlemde | İşlemde | İşlemde | Onay bekliyor kalır; danışman yeni öneri yapar ya da İptal'e alır |

**KT-2 · Bulgu kaydı (BR-13, UC-05)**

| Koşul | 1 | 2 | 3 | 4 | 5 |
|---|:---:|:---:|:---:|:---:|:---:|
| Renk | Yeşil | Sarı / kırmızı | Sarı / kırmızı | Sarı / kırmızı | Sarı / kırmızı |
| Not var mı? | – | E | E | H | H |
| Fotoğraf var mı? | – | E | H | E | H |
| **Sonuç** | Kaydedilir | Kaydedilir | Red | Red | Red |

**KT-3 · Kapanış kontrol listesi (BR-14, UC-07)**

| Koşul | 1 | 2 | 3 | 4 | 5 |
|---|:---:|:---:|:---:|:---:|:---:|
| Durum Teslime hazır mı? | E | H | E | E | E |
| Önerildi durumunda kalem yok mu? | E | E | H | E | E |
| Çıkış km ≥ giriş km mi? | E | E | E | H | E |
| Teslim alanın adı ve beyanı alındı mı? | E | E | E | E | H |
| **Sonuç** | Kapanır, fiş üretilir | Red | Red | Red | Red |

Her red durumunda eksik madde kullanıcıya gösterilir.

## 5. Fonksiyonel gereksinimler (FR)

| Kod | Gereksinim | Kabul ölçütü |
|---|---|---|
| **FR-01** | Personel kullanıcı adı ve parolayla giriş yapar; parolalar Argon2id ile özetlenir. Girişten sonra rolüne göre ilk ekran açılır (yönetici ve danışman: atölye panosu, teknisyen: işlerim). 3 ardışık hatalı girişten sonra uygulamanın kendi ürettiği CAPTCHA istenir. Giriş yapılmadan hiçbir personel ekranı açılmaz. | Yanlış parola genel mesajla reddedilir; veritabanında düz metin parola yoktur; 3. hatalı denemeden sonra CAPTCHA istenir; pasif personel giriş yapamaz; teknisyen fiyatlandırma işlemini çalıştıramaz. |
| **FR-02** | Yönetici servis bilgilerini (ad, telefon, adres) ve varsayılanları (saat ücreti, KDV oranı) düzenler; personel ekler (ad, kullanıcı adı, rol, geçici parola), rolünü değiştirir, pasifleştirir. Personel ilk girişte parolasını değiştirir. | Aynı kullanıcı adı ikinci kez eklenemez; pasifleştirilen teknisyen atama listesinden çıkar ve giriş yapamaz; son aktif yönetici pasifleştirilemez; danışman personel ekranını açamaz. |
| **FR-03** | Genel arama: plaka, şasi numarasının son 6 hanesi, müşteri telefonu ya da müşteri adı. Sonuçlar eşleşme nedeniyle ("plaka", "telefon" …) listelenir. | "34abc123", "34 ABC 123" ve "34 abc 123" aynı aracı bulur; telefonla aramada müşterinin tüm araçları gelir; sonuç yoksa plaka alanı dolu "Yeni araç kaydı" önerilir. |
| **FR-04** | Hızlı araç kaydı: plaka (Türk ya da yabancı), marka, model zorunlu; şasi numarası, model yılı ve renk isteğe bağlı. Sahip, kayıtlı müşteriler arasından seçilir ya da yeni müşteri (ad, telefon, tür, iletişim izni) olarak girilir. | Aynı plaka ikinci kez reddedilir ve mevcut araca bağlantı gösterilir; geçersiz Türk plakası reddedilir; yabancı plaka işaretlenince biçim denetimi atlanır; kayıttan sonra kabul formu bu araçla açılır. |
| **FR-05** | Dijital araç kabulü: giriş km, şikâyet, ön/arka/sol/sağ fotoğrafları (hasar isteğe bağlı), teslim edenin adı ve kabul beyanı. Kaydedilince teslim zamanı atanır, belge kilitlenir ve iş emri **Açık** durumunda açılır. | Eksik açıyla kaydedilemez; kayıttan sonra km değiştirilemez; son km'den düşük km için gerekçe istenir; açık iş emri olan araca ikinci kabul başlatılamaz. |
| **FR-06** | İş emrinde söz verilen teslim zamanı girilir ve teknisyen atanır. İşçilik kalemi (açıklama, süre, saat ücreti, KDV oranı) ve parça kalemi (ad, miktar, birim, birim fiyat, KDV oranı) eklenir. Kalem matrahı, KDV'si ve iş emri toplamı anlık gösterilir. | 1 saat × 1.500 TL işçilik + 1 × 2.400 TL parça, %20 KDV ile 4.680,00 TL eder; 0,33 × 1.001 TL kalemin KDV'si 66,07 TL'dir; onaylı kalemin fiyatını değiştirme reddedilir. |
| **FR-07** | İş emri durumları BR-12'ye göre değişir; her geçişin zamanı ve yapan personel iş emrinde listelenir. | Açık → Teslim edildi denemesi reddedilir; teknisyen kendi iş emrinde Teşhis → İşlemde yapabilir; geçiş geçmişi sırasıyla görünür. |
| **FR-08** | Atölye panosu, kapanmamış iş emirlerini durum kolonlarında gösterir (Açık, Teşhis, Onay bekliyor, İşlemde, Parça bekliyor, Teslime hazır). Kartta plaka, araç, teknisyen ve söz verilen saat yazar. | Söz verilen zamanı geçmiş kart "gecikti" metniyle görünür; teslim edilen ya da iptal edilen iş emri panodan çıkar. |
| **FR-09** | Teknisyen "İşlerim" ekranında kendisine atanmış, kapanmamış iş emirlerini söz verilen saate göre sıralı görür; iş emrinde şikâyeti ve kabul fotoğraflarını açar. | Başka teknisyenin iş emri listede görünmez ve doğrudan bağlantı ya da kimlikle de açılamaz; ekran 360 px genişlikte yatay kaydırmasız kullanılır. |
| **FR-10** | Teknisyen bulgu ekler (renk, not, fotoğraf) ve bulguya bağlı kalem önerir: işçilik (açıklama, tahmini süre) ya da parça (ad, miktar, birim). Teknisyen fiyat girmez; önerilen kalem **önerildi** durumunda oluşur. | Kırmızı ya da sarı bulgu notsuz veya fotoğrafsız kaydedilemez; yeşil bulgu not ve fotoğraf olmadan kaydedilir; önerilen kalem danışmanın iş emrinde fiyatsız görünür. |
| **FR-11** | Danışman önerilen kalemleri fiyatlandırıp "Onay iste" der. Sistem iş emrinin müşteri linkini (yoksa) üretir, servis adı, plaka ve linkten oluşan hazır mesaj metnini kopyalanabilir biçimde gösterir ve iş emrini **Onay bekliyor**'a alır. | Fiyatı eksik kalemle onay istenemez; ikinci onay isteğinde aynı link kullanılır; link anahtarı en az 128 bit rastgeledir. |
| **FR-12** | Müşteri onay sayfası giriş istemez. Servis adı ve telefonu, plaka ve araç, şikâyet, bulgular (renk metni ve fotoğraflarla) ve bulgulara bağlı önerilen kalemler fiyatlarıyla görünür. Her kalem için "Onayla" ya da "Şimdilik değil" seçilir, onaylanan toplam gösterilir, ad yazılıp beyan onaylanarak gönderilir. Sistem kararları ve onay kaydını (zaman, ad, kanal, onaylanan toplam) tek işlemde kaydeder. | Ön balata onay, arka erteleme: ön onaylandı, arka ertelendi, onay tutarı 4.680,00 TL; karar verilmemiş kalem varken gönderilemez; ikinci gönderim hiçbir şeyi değiştirmez ve "kararınız alındı" der; geçersiz ya da kapanmış linkte iş emri bilgisi görünmez. |
| **FR-13** | Müşteri kararını telefonda verirse danışman kararları kalem bazında işler; onay kaydının kanalı "telefon" olur ve kaydeden danışman saklanır. | Telefonla işlenen kararlar FR-12 ile aynı kurallara uyar; onay kaydında kanal ve danışman görünür. |
| **FR-14** | Teslim ve kapanış: kontrol listesi (önerilen kalem kalmadı, durum Teslime hazır, çıkış km, teslim alanın adı ve beyanı) tamamlanınca danışman iş emrini kapatır. Sistem servis fişini onaylı kalemlerden üretir (yapılan işler, matrah, KDV, toplam, giriş ve çıkış km, teslim zamanı), iş emrini **Teslim edildi**'ye alır, iş emrini ve fişi kilitler, müşteri linkini kapatır. Fiş tarayıcıdan yazdırılabilir. | Önerilen kalem varken kapanış reddedilir; çıkış km < giriş km reddedilir; kapanıştan sonra kalem düzenleme reddedilir; fiş toplamı onaylı kalemlerin toplamına eşittir; ertelenen kalem fişe girmez. |
| **FR-15** | Araç kartı: araç bilgisi, sahibi, geçmiş iş emirleri (tarih sırasıyla) ve ertelenen kalemler. Kartta "Kabul başlat" eylemi bulunur. | Ertelenen arka balata kalemi araç kartında görünür; eski iş emirlerinin kalemleri yenisiyle karışmaz. |

## 6. Fonksiyonel olmayan gereksinimler (NFR) · ISO/IEC 25010

| Kod | ISO/IEC 25010 özelliği | Ölçülebilir hedef | Ölçüm |
|---|---|---|---|
| **NFR-01** | Bakım yapılabilirlik | Fonksiyon başına McCabe karmaşıklığı ≤ 10 | Python'da `radon` ve `xenon`, TypeScript'te ESLint `complexity` kuralı (CI) |
| **NFR-02** | Bakım yapılabilirlik · test edilebilirlik | Python arka ucunda (`api`, `services`, `repository`) satır ve dal kapsaması ≥ %80; ön yüzde ≥ %70 | `pytest-cov`, Vitest (CI) |
| **NFR-03** | Güvenlik · özgünlük | Parolalar Argon2id; `bandit` yüksek önemli bulgu 0; `pip-audit` ve `npm audit` yüksek önemli açık 0 | CI |
| **NFR-04** | Güvenlik · gizlilik ve bütünlük | Her servis fonksiyonu rolü ve kaydın sahipliğini denetler; rol ve yetki matrisindeki her izinsiz eylem reddedilir (teknisyenin başka teknisyenin iş emrine erişimi dahil) | Rol × eylem testleri |
| **NFR-05** | Güvenlik · gizlilik | Müşteri linki anahtarı ≥ 128 bit kriptografik rastgele; geçersiz, kapanmış ve hiç var olmamış anahtar aynı genel mesajı alır; sayfa yalnız ilgili iş emrini gösterir, müşterinin telefonunu göstermez | Birim testleri, kod incelemesi |
| **NFR-06** | Güvenlik | Hata durumunda kullanıcıya genel mesaj gösterilir; yığın izi ve iç yapı bilgisi arayüze yansımaz | Hata senaryosu testi |
| **NFR-07** | Güvenilirlik | Müşteri kararı, durum geçişi ve kapanış tek veritabanı işleminde yapılır; aynı istek iki kez gelirse tek etki oluşur | Tekrar istek testleri |
| **NFR-08** | Fonksiyonel uygunluk · doğruluk | Para hesabında yuvarlama hatası 0 (tamsayı kuruş, BR-03) | Birim testleri |
| **NFR-09** | Kullanılabilirlik | [Kullanılabilirlik testi](../05-dogrulama/kullanilabilirlik-testi-plani.md) eşikleri: araç kabulü < 3 dk; görev 3'te 5 katılımcıdan en az 4'ü kalem kararını doğru verir; bulgu kaydı < 1 dk; görevlerin %80'i yardımsız; ortalama SEQ ≥ 5,5 | Kullanılabilirlik testi (Faz 4) |
| **NFR-10** | Kullanılabilirlik · erişilebilirlik | Metin kontrastı ≥ 4,5:1, arayüz bileşenleri ≥ 3:1 (WCAG 2.2 AA); durum, bulgu ve gecikme metinle de yazılır; müşteri ve teknisyen ekranları 360 px genişlikte yatay kaydırmasız | Kontrast ölçümü, ekran kontrolü |
| **NFR-11** | Performans verimliliği | 10.000 araçlık sentetik veride genel arama ≤ 1 sn (yerel ortam) | Zamanlı test |
| **NFR-12** | Güvenlik · gizlilik (KVKK) | Demo ve testlerde yalnız sentetik veri; TCKN ve VKN tutulmaz; yüklenen fotoğrafların konum (EXIF GPS) bilgisi silinir; fotoğraflar yalnız yetkili personele ve ilgili müşteri linkine açılır | Veri seti incelemesi, birim testi |
| **NFR-13** | Taşınabilirlik | Uygulama README'deki komutlarla kurulup çalışır ve bulutta yayınlanır | Faz 4 devreye alma kaydı |
| **NFR-14** | Güvenlik · gizlilik ve bütünlük | Personel oturumu `HttpOnly`, `Secure` ve `SameSite=Strict` çerezle taşınır; durumu değiştiren her API isteği CSRF denetiminden geçer; kullanıcının girdiği metin ön yüzde HTML olarak yorumlanmaz | API testleri, tarayıcı testi, kod incelemesi |

Eşikler ekibin önerisidir; ders yönergesindeki zorunlu sayısal sınırlar değildir. NFR-09'un eşikleri henüz ölçülmedi; kullanılabilirlik testi Faz 4'te yapılacak.

## 7. Veri modeli · MVP kapsamı

Kavramsal model: [veri-modeli.md](../03-yapi/veri-modeli.md). MVP'de kullanılan varlıklar:

| Varlık | MVP'de | Not |
|---|---|---|
| Servis | Evet | Tek kayıt (K1) |
| Personel | Evet | Rol: yönetici, danışman, teknisyen; aktif/pasif alanı eklenecek |
| Kişi / Şirket | Kısmen | TCKN, VKN ve vergi dairesi yok (K6) |
| Araç | Evet | Araç tipi kataloğu yerine marka ve model metni (K4) |
| Plaka Kaydı, Sahiplik | Faz 3 kararı | Plaka ve sahiplik geçmişinin MVP'de tutulup tutulmayacağı |
| Kilometre Okuması | Evet | Son km denetimi (BR-08) |
| Araç Kabul Belgesi | Evet | İmza yerine ad ve beyan (K5) |
| Fotoğraf | Evet | Kabul ve bulgu fotoğrafları |
| İş Emri | Evet | Durum geçiş kaydı için yeni bir tablo eklenecek (FR-07) |
| Bulgu | Evet | Arıza kodu (DTC) isteğe bağlı |
| İşçilik Kalemi | Evet | İş kodu kataloğu yok; tek süre alanı |
| Parça Kalemi | Evet | Parça kataloğu yerine parça adı (K4) |
| Müşteri Onayı | Evet | İmza yerine ad ve beyan; IP adresi Faz 3 kararı |
| Müşteri Linki | Evet | BR-11 |
| Servis Fişi | Evet | Sonraki bakım alanları MVP dışı (S4) |
| Araç Tipi, Bakım Planı, Parça, Parça Uyumluluk | Hayır | K4 |
| Randevu | Hayır | S3 |
| Bildirim | Hayır | K2 |
| Fatura | Hayır | K3 |
| Tahsilat | Hayır | S2 |

Kalemlerdeki "ödeyen" alanı MVP'de her zaman araç sahibidir; sigorta ve garanti ödeyenleri Could hikâyesi C2 ile birlikte ele alınır. Giriş denemeleri v1'deki gibi ayrı bir tabloda tutulur.

## 8. Doğrulanmamış varsayımlar

- Personalar proto-persona'dır; gerçek kullanıcıyla görüşülmedi.
- Başarı ölçütleri ve NFR-09 eşikleri hipotezdir; kullanılabilirlik testi henüz yapılmadı.
- Kabul belgesi ve servis fişi alanlarındaki "Yönetmelik md. 11" notları board'dan geliyor; hangi yönetmelik olduğu ve zorunlu alanları kaynakçaya eklenmeden önce doğrulanmalı.
- KDV oranları (%0, %1, %10, %20) yazıldığı tarihteki bilgiye dayanır; teslimden önce güncel mevzuatla karşılaştırılmalı.

## 9. Terim sözlüğü

| Terim | Anlamı |
|---|---|
| Kabul belgesi | Aracın servise girişindeki km, şikâyet, fotoğraf ve beyan kaydı; kaydedildikten sonra değişmez. |
| İş emri | Bir kabulden açılan, kalemleri ve durumu olan servis işi. |
| Kalem | İş emrindeki tek bir işçilik ya da parça satırı. |
| Bulgu | Teknisyenin tespiti: renk, not, fotoğraf. |
| Ek iş | Teşhisten sonra önerilen, müşteri onayı gereken kalem. |
| Müşteri linki | Araç sahibinin giriş yapmadan ek işlere karar verdiği, tahmin edilemez anahtarlı bağlantı. |
| Servis fişi | Kapanışta onaylı kalemlerden üretilen, değişmeyen teslim belgesi. |
| Matrah | KDV hariç tutar. |
| İdempotent | Aynı işlem birden çok kez uygulansa da sonucun değişmemesi. |
| Anlık kopya | Bir değerin kayıt anındaki hâlinin ayrıca saklanması (ör. onaylanan toplam). |
| Proto-persona | Görüşmeyle doğrulanmamış, alan bilgisine dayanan varsayımsal kullanıcı. |
| MoSCoW | Must, Should, Could, Won't önceliklendirmesi. |

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 24.11.2026 | İlk taslak: kapsam kararları, BR-01–16, FR-01–15, NFR-01–13, MVP veri kapsamı |
| v0.2 | 25.11.2026 | Arayüz yığını FastAPI + React oldu: K5 gerekçesi, NFR-01–03 ölçümleri ön yüzü de kapsayacak biçimde güncellendi; tarayıcı oturumu, CSRF ve XSS için NFR-14 eklendi |
| v0.3 | 04.12.2026 | Karar tabloları KT-1 – KT-3 test planından BR-12'nin altına taşındı, çünkü davranışı tanımlarlar. Kural sütunları K1… yerine 1… diye numaralandı (kapsam kısıtlarıyla karışmasın diye). |
| v0.4 | 05.12.2026 | BR-04: plaka normalize edilirken tireler de kaldırılır. Arama `35-XYZ-99` yazımını kabul ediyordu, kayıt reddediyordu; iki yol aynı yazımları kabul eder (UC-02 doğrulama bulgusu). |
| v0.5 | 06.12.2026 | Tahsilat ve cari hesap K3'ten K8'e taşındı. Proje sorumlusunun kabul ettiği K3 yalnız e-Fatura ve e-Arşivi kapsıyordu; tahsilatın MVP dışı kalması K8'in önerisidir ve ekip kararını bekler. |
