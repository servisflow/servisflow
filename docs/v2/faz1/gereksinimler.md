# Faz 1 · Kapsam ve gereksinimler

> **Durum:** v0.11 taslak · 10.12.2026 · UC-04 eki: rol matrisi ve FR-08'de teknisyenin salt okunur, fiyatsız panosu; FR-24'te gün süzgecinin tanımı · ekip incelemesi bekliyor
>
> **Dayandığı belgeler:** [problem ve değer](../02-tanimlama/problem-ve-deger.md) · [personalar](../02-tanimlama/personalar.md) · [kullanıcı hikâyeleri](../02-tanimlama/kullanici-hikayeleri.md) · [veri modeli](../03-yapi/veri-modeli.md) · [iş emri durumları](../03-yapi/is-emri-durumlari.md) · [ekran envanteri](../03-yapi/ekran-envanteri.md)
>
> Bu belgedeki UC, FR, BR ve NFR numaraları v2'ye aittir; v1 raporlarındaki aynı numaralarla karıştırılmamalıdır.

## 1. Problem ve çözüm

**Problem.** Bağımsız servislerde araç kabulü, ek iş onayı ve müşteri bilgilendirmesi telefonla ve kâğıtla yürüyor. Danışman müşteriye ulaşmaya çalışırken usta onay beklerken duruyor; araç sahibi görmediği işe para ödediğini düşünüyor; sözlü onay sonradan tartışma çıkarıyor.

**Çözüm.** ServisFlow v2, aracı plakayla bulup fotoğraflı, imzalı ve kilitli bir kabul belgesiyle teslim alan, teknisyenin bulgularını renk ve fotoğrafla kaydeden ve ek işleri müşteriye bir linkle kalem kalem onaylatan bir servis yönetim uygulamasıdır. Uygulama randevuyu, tahsilatı, faturayı ve servis sahibinin raporlarını da tutar.

**v1'den farkı.** v1 tek kullanıcılı bir iş takibiydi (ustalar sisteme girmiyordu). v2'de üç personel rolü (servis sahibi, danışman, teknisyen) ve giriş yapmadan link üzerinden karar veren araç sahibi var. v1'de doğrulanmış kararlar korunur: tamsayı kuruş, UTC saklama ve İstanbul günü, plaka normalizasyonu, tek koşullu güncellemeyle idempotent işlemler, CAPTCHA'lı giriş, genel hata mesajları.

### Örnek senaryo (veriler sentetiktir)

1. Elif Hanım, 34 ABC 123 plakalı aracını frenlerden ses geldiği için getirir.
2. Danışman Murat plakayla aracı bulur, giriş km'sini (84.200), şikâyeti ve altı açı fotoğrafını kaydeder; Elif Hanım kabul beyanını onaylar ve imzalar. Kabul belgesi kilitlenir, iş emri **Açık** durumunda açılır.
3. Murat söz verilen teslim saatini girer ve teknisyen Hasan'ı atar; iş emri **Teşhis**'e geçer.
4. Hasan telefonundan iki bulgu girer: ön balata **kırmızı** (fotoğraflı), arka balata **sarı** (fotoğraflı). Her birine işçilik ve parça kalemi önerir.
5. Murat önerilen kalemleri fiyatlandırır: ön balata 1 saat × 1.500 TL işçilik + 1 takım × 2.400 TL parça = 3.900,00 TL + %20 KDV 780,00 TL = **4.680,00 TL**; arka balata 1 saat × 1.500 TL + 1 takım × 1.900 TL = 3.400,00 TL + 680,00 TL KDV = **4.080,00 TL**. "Onay iste" der; sistem linki ve mesaj metnini üretir, iş emri **Onay bekliyor**'a geçer. Murat WhatsApp düğmesiyle metni WhatsApp'ta açar ve gönderir.
6. Elif Hanım linki açar, fotoğrafları görür, ön balatayı **onaylar**, arkayı **"Şimdilik değil"** der, adını yazar, imzalar ve gönderir. Onaylanan toplam 4.680,00 TL olarak kaydedilir; iş emri **İşlemde**'ye geçer.
7. Hasan işi bitirir, **Teslime hazır** der. Murat çıkış km'sini ve sonraki bakımı (99.200 km) girer. Elif Hanım teslim beyanını onaylar ve imzalar. Sistem servis fişini üretir, iş emri **Teslim edildi** olur. Linkte onay kapanır; teslim özeti ve fatura 30 gün açık kalır. Arka balata, araç kartında "ertelenen işler" arasında kalır.
8. Elif Hanım 4.680,00 TL'yi kartla öder; bakiye 0,00 TL olur. Elif Hanım GİB'in kayıtlı kullanıcı listesinde değildir. Sistem e-Arşiv faturasını UBL-TR ve PDF olarak üretir ve test modunda gönderir.

## 2. Kapsam

### 2.1. MVP kapsamı

Kapsam, Figma tasarım dosyasındaki ekranlardır: S1–S10 ve S11–S22 (K9). Must hikâyeleri (M1–M11) ve Should hikâyeleri (S1–S5) kapsamdadır. Could hikâyeleri yalnız bir Figma ekranında görünen kısımlarıyla kapsamdadır (Bölüm 2.3).

- Rol bazlı giriş, CAPTCHA ve parola değişimi; servis ve fatura bilgileri, personel yönetimi (M11; S17, S18, S18b, S18c)
- Plaka, şasi, telefon ve adla genel arama; hızlı araç kaydı; araç kartı ve geçmiş sekmeleri (M1, M2; S2, S3, S19)
- Fotoğraflı, imzalı ve kilitli dijital araç kabulü (M3; S4)
- İş emri, işçilik ve parça kalemleri, hazır paketler, KDV'li tutar hesabı (M4; S5)
- İş emri durum yaşam döngüsü, atölye panosu ve TV modu (M9; S1)
- Teknisyenin iş listesi, iş sayacı, renkli ve fotoğraflı bulgu kaydı, çevrimdışı çalışma (M5, M6; S7, S8, S20, S21–S21e)
- Müşteri linkiyle kalem bazlı ek iş onayı ve imza (M7, M8; S9, S9b)
- Kontrol listeli ve imzalı teslim, servis fişi, sonraki bakım (M10 ve S4 hikâyesi; S6)
- Tahsilat; e-Fatura ya da e-Arşiv faturası, test modunda gönderim (M10 ve S2 hikâyesi; S13)
- Müşteri durum sayfası, teslim özeti ve fatura (S1 hikâyesi; S10, S22, S22b, S22c)
- Randevu takvimi (S3 hikâyesi; S11)
- Raporlar ve yönetici panosu (S5 hikâyesi; S12, S12m)
- İş emri, araç ve müşteri listeleri; müşteri kartı (S14, S15, S16, S16b)
- Uygulama içi bildirim listesi (üst çubuktaki zil; ayrıntılı tasarım bekliyor)

Not: S1–S22 ekran kodlarıdır; Should hikâyelerinin S1–S5 kodlarıyla karıştırılmamalıdır. Hikâye kodu yazılınca yanına "hikâyesi" eklenir.

### 2.2. Kapsam kararları

| No | Karar | Gerekçe | Durum |
|---|---|---|---|
| K1 | **Tek servis kurulumu.** Uygulama bir servis için kurulur; çok kiracılı kayıt (servislerin kendi kendine üye olması) yok. İlk yönetici hesabı kurulum betiğiyle açılır. `servisId` alanı modelde ileriye dönük kalır. | Kiracılar arası veri yalıtımı ayrı ve büyük bir güvenlik yükü; MVP'nin değerini değiştirmiyor. | Öneri |
| K2 | **Mesaj gönderimi yok.** Sistem link ve hazır mesaj metnini üretir. WhatsApp düğmesi WhatsApp'ı bu metinle açar; danışman metni kendisi gönderir. "Metni kopyala" düğmesi de vardır. Sistem hatırlatma göndermez. | Mesaj servisi entegrasyonu (WhatsApp ya da SMS API'si) ücretli ve dış bağımlılık. | Kabul edildi |
| K3 | ~~e-Fatura / e-Arşiv yok.~~ Fatura kapsamdadır. Gönderim, test modunda çalışan bir entegratör bağdaştırıcısıyla yapılır (BR-21, ADR-020). | Proje sorumlusunun 06.12.2026 kararı (K9). Gerçek gönderim bir özel entegratör sözleşmesi ister; ekibin sözleşmesi yok. | Kaldırıldı (06.12.2026) |
| K4 | **Stok ve katalog yok.** Parça kalemi serbest metinle (ad, miktar, birim, birim fiyat) girilir. Araç tipi, parça ve bakım planı katalogları (TecDoc vb.) yok. Hazır paket (BR-25) servisin kendi tanımladığı kalem listesidir; katalog değildir. | Katalog verisi lisanslı; stok ayrı bir ürün alanı. | Stok: kabul edildi · Katalog: öneri |
| K5 | ~~İmza yerine beyan.~~ Kabulde, link onayında ve teslimde kişi adını yazar, beyanı onaylar ve imzasını çizer (BR-22, ADR-021). | Proje sorumlusunun 06.12.2026 kararı (K9). Tasarımda imza alanı var (S4, S6, S9b). | Kaldırıldı (06.12.2026) |
| K6 | ~~TCKN ve VKN tutulmaz.~~ Müşterinin TCKN'si ya da VKN'si yalnız fatura için saklanır ve ekranda maskelenir (BR-07, BR-20). | Fatura, alıcının kimlik ya da vergi numarasını ister (K3 kalktı). KVKK'nın amaçla sınırlılık ilkesi. | Kaldırıldı (06.12.2026) |
| K7 | **Çoklu şube yok.** ~~Çevrimdışı çalışma yok.~~ Teknisyen telefonu çevrimdışı çalışır (BR-23, ADR-019). | Çoklu şube kapsamı genişletir. Çevrimdışı çalışma proje sorumlusunun 06.12.2026 kararıdır (S21–S21e). | Çoklu şube: kabul edildi · Çevrimdışı: kaldırıldı (06.12.2026) |
| K8 | ~~Should ve Could hikâyeler MVP dışı.~~ Should hikâyeleri (S1–S5) kapsamdadır. Could hikâyeleri yalnız Figma ekranında görünen kısımlarıyla kapsamdadır. | Proje sorumlusunun 06.12.2026 kararı (K9). | Kaldırıldı (06.12.2026) |
| K9 | **Kapsam Figma tasarımıdır.** Tasarım dosyasındaki S1–S22 ekranlarının her biri yapılır. Kapsam dışı kalanlar Bölüm 2.3'tedir. | Proje sorumlusunun 06.12.2026 kararı. | Kabul edildi |

"Kabul edildi" kararlar proje sorumlusuyla netleşti; "Öneri" olanlar ekip incelemesinde kesinleşecek. Kaldırılan kararların eski metni üstü çizili kalır.

### 2.3. Kapsam dışı

- Mesaj gönderimi (WhatsApp ya da SMS API'si) ve otomatik hatırlatma (K2)
- Gerçek e-Fatura ve e-Arşiv gönderimi: entegratör sözleşmesi yok; bağdaştırıcı yalnız test modunda çalışır (K3)
- Fatura iptali ve iade faturası: Figma'da ekranı yok
- İYS'ye izin bildirimi: kampanya izni uygulamada kaydedilir; İYS'ye gönderim bir entegrasyon ister (K2)
- Stok, parça siparişi, parça ve araç katalogları, bakım planları (K4)
- Could hikâyeleri C1 (ruhsat okuma), C2 (sigorta ve hasar dosyası) ve C4 (muhasebeci erişimi): Figma'da ekranları yok
- C3'teki hatırlatma mesajı (K2). Ertelenen işler araç kartında görünür ve yeni teklife eklenir (FR-26).
- Kurulum sihirbazı (yeni servis kaydı): Figma'da ekranı yok. İlk yönetici kurulum betiğiyle açılır (K1); servis bilgileri Ayarlar'dadır (S17).
- Çok kiracılı kayıt, çoklu şube, koyu tema, mağazadan kurulan mobil uygulama (uygulama mobil web olarak çalışır)
- Pano üzerinde sürükle-bırak ile durum değiştirme (durum iş emri ekranından değişir)

## 3. Aktörler ve roller

| Aktör | Sistemdeki rolü | Ne yapar |
|---|---|---|
| Servis sahibi | `yönetici` | Servis ve fatura ayarları, personel, hazır paketler, raporlar; danışmanın yapabildiği her şey |
| Servis danışmanı | `danışman` | Arama, araç kaydı, randevu, kabul, iş emri, fiyatlandırma, onay isteme, kapanış, tahsilat, fatura |
| Teknisyen | `teknisyen` | Kendisine atanan iş emirleri, bulgu ve kalem önerisi, iş sayacı, iş durumunu ilerletme; çevrimdışı çalışma |
| Araç sahibi | — (giriş yok) | Yalnız kendisine gönderilen linkten ek işlere karar verir; aracın durumunu, teslim özetini ve faturayı görür |
| Sistem | — | Zaman damgası, link üretimi, tutar ve bakiye hesabı, durum geçişi denetimi, fatura üretimi, bildirim |

### Rol ve yetki matrisi

| Eylem | Yönetici | Danışman | Teknisyen | Araç sahibi (link) |
|---|---|---|---|---|
| Personel ekleme, rol değiştirme, pasifleştirme | Evet | — | — | — |
| Servis ve fatura bilgileri, varsayılanlar (saat ücreti, KDV) | Evet | — | — | — |
| Hazır paketler ve kontrol maddeleri | Evet | — | — | — |
| Arama, araç ve müşteri kaydı, araç kartı, müşteri kartı, listeler | Evet | Evet | — | — |
| Plaka ve sahip değiştirme (eski değer geçmişte kalır) | Evet | Evet | — | — |
| Randevu ekleme, değiştirme, "Gelmedi" işaretleme | Evet | Evet | — | — |
| Araç kabulü | Evet | Evet | — | — |
| İş emri: teknisyen atama, kalem ve paket ekleme, fiyatlandırma | Evet | Evet | — | — |
| Bulgu ekleme ve fiyatsız kalem önerme | Evet | Evet | Yalnız atandığı iş emrinde | — |
| İş sayacı, onaylı kalemi "yapıldı" işaretleme | — | — | Yalnız atandığı iş emrinde | — |
| Onay isteme; telefonla alınan kararı kaydetme | Evet | Evet | — | — |
| Kalem kararı (Onayla / Şimdilik değil) | — | — | — | Yalnız kendi linkinde |
| Durum geçişi | BR-12'ye göre | BR-12'ye göre | BR-12'ye göre, atandığı iş emrinde | Dolaylı (karar gönderince) |
| Atölye panosu, bildirim listesi | Evet | Evet | Panoyu salt okunur ve fiyatsız görür; bildirim yok | — |
| Teslim ve kapanış | Evet | Evet | — | — |
| Tahsilat alma | Evet | Evet | — | — |
| Tahsilatın ters kaydı | Evet | — | — | — |
| Fatura oluşturma ve gönderme | Evet | Evet | — | — |
| Raporlar ve yönetici panosu | Evet | — | — | — |
| Durum sayfası, teslim özeti ve fatura | — | — | — | Yalnız kendi linkinde |

Hiçbir rol ekranda TCKN ya da VKN'nin maskesiz hâlini görmez (BR-20). Teknisyen hiçbir ekranda fiyat, tutar, tahsilat ya da fatura görmez.

## 4. İş kuralları (BR)

| Kod | Kural |
|---|---|
| **BR-01** | Tutarlar TL'dir ve **kuruş cinsinden tamsayı** saklanır; hesaplarda `float` kullanılmaz. |
| **BR-02** | Birim fiyat ve saat ücreti **tam TL** girilir, 1–1.000.000 TL arasında olmalıdır. Miktar 0,01–1.000, işçilik süresi 0,01–100 saat arasıdır ve en fazla 2 ondalık içerir. |
| **BR-03** | Kalem matrahı = miktar × birim fiyat (işçilikte süre × saat ücreti); kuruşa **yarım yukarı** yuvarlanır. KDV = matrah × oran; kalem bazında kuruşa yarım yukarı yuvarlanır. Oranlar %0, %1, %10, %20; varsayılan servis ayarından gelir. İş emri toplamı saklanmaz, onaylı kalemlerden her seferinde hesaplanır. Örnek: 0,33 × 1.001 TL = 330,33 TL; %20 KDV 66,066 → 66,07 TL. |
| **BR-04** | Plaka boşluklar ve tireler kaldırılıp Latin büyük harfe çevrilerek normalize edilir. Türk plakası: il kodu 01–81, 1–3 harf (Ç, Ğ, İ, Ö, Ş, Ü hariç), 2–4 rakam (v1 kuralı). "Yabancı plaka" işaretlenirse biçim denetimi yerine 2–12 harf ve rakam kuralı uygulanır. Normalize plaka sistemde tekildir. Plaka değişince eski plaka, plaka geçmişinde kalır. |
| **BR-05** | Şasi numarası (VIN) isteğe bağlıdır; girilirse 17 karakterdir, I, O ve Q içermez ve tekildir. |
| **BR-06** | Müşteri telefonu zorunludur. Boşluk, tire ve parantez temizlenir, baştaki 0 atılır; sonuç 5 ile başlayan 10 haneli sayı olmalıdır (v1 kuralı). |
| **BR-07** | Müşteriden ad, telefon, tür (kişi/şirket), iletişim izni ve kampanya izni (İYS) alınır. İzinlerin zamanı saklanır. TCKN, VKN ve vergi dairesi yalnız fatura için alınır (BR-20). |
| **BR-08** | Giriş km'si 0–2.000.000 arası tamsayıdır; aracın son kaydedilen km'sinden düşükse gerekçe zorunludur. Altı açı fotoğrafı zorunludur: ön, arka, sol, sağ, gösterge ve iç mekân. Hasar fotoğrafı isteğe bağlıdır. Teslim eden "araç sahibi" ya da "başka biri"dir; başka biriyse adı zorunludur. Kaydedilen kabul belgesi değiştirilemez. Taslak, kabul belgesi değildir: kilitlenmez, iş emri açmaz ve silinebilir. Bir aracın aynı anda en fazla bir açık (teslim edilmemiş ve iptal edilmemiş) iş emri olabilir. |
| **BR-09** | İş emri **Açık** durumundayken eklenen kalemler müşterinin kabulde istediği işlerdir ve onaylı başlar (kanal: yüz yüze). Sonra eklenen her kalem **önerildi** başlar ve müşteri kararı ister: Onayla → onaylandı, Şimdilik değil → ertelendi. Onaylı olmayan kalem yapılmaz, toplama ve servis fişine girmez; önerilen ve ertelenen kalemler ayrıca gösterilir. |
| **BR-10** | Fiyatı eksik kalem onaya gönderilemez. Müşteri gösterilen her kalem için karar vermeden gönderemez. Verilen karar kesindir; değişiklik için danışman yeni kalem önerir. Onay kaydındaki tutar o anın **anlık kopyasıdır**. Onaylı kalemin fiyatı ve miktarı değiştirilemez. Aynı kararlar ikinci kez gönderilirse hiçbir şey değişmez (idempotent). Karar, karar verenin gördüğü teklif içindir: onay isteği geri çekilip yeniden istenirse önceki sayfanın ya da pencerenin kararı kaydedilmez ve karar veren sayfayı yeniler. |
| **BR-11** | Her iş emrinin en fazla bir müşteri linki vardır; sonraki onay isteklerinde aynı link kullanılır. Link anahtarı (token) en az 128 bit kriptografik rastgeleliktedir. İş emri **Teslim edildi** olunca linkteki onay eylemleri kapanır. Link teslimden sonra 30 gün yalnız teslim özetini ve faturayı gösterir; sonra geçersizleşir (ADR-022). İş emri **İptal** olunca link hemen geçersizleşir. Geçersiz linkte yalnız genel bir mesaj ve servis telefonu gösterilir. Sistem linkin ilk ve son açılma zamanını kaydeder. |
| **BR-12** | Durum geçişleri yalnız [iş emri durumları](../03-yapi/is-emri-durumlari.md) tablosundakilerdir; diğerleri reddedilir. Her geçişin zamanı ve yapanı kaydedilir. Kimin tetiklediği aşağıdaki tablodadır. Durum geçişi çevrimdışı yapılamaz (BR-23). |
| **BR-13** | Bulgunun rengi zorunludur: yeşil "sorun yok", sarı "yakında", kırmızı "hemen". Sarı ve kırmızı bulguda not ve en az bir fotoğraf zorunludur. Renk hiçbir yerde tek başına kullanılmaz, yanında metni yazar. |
| **BR-14** | Kapanış yalnız **Teslime hazır** durumunda, önerildi durumunda kalem yokken, çıkış km'si giriş km'sinden küçük değilken ve teslim alanın adı, beyanı ve imzası alınmışken yapılır. Servis fişi onaylı kalemlerden üretilir; kapanıştan sonra iş emri, kalemler ve fiş değiştirilemez. Açık bakiye kapanışı engellemez; bakiye müşteri kartında ve raporda görünür. |
| **BR-15** | Zamanlar UTC saklanır, `Europe/Istanbul` saatiyle gösterilir. Kayıt zamanlarını sistem atar, kullanıcı giremez. Söz verilen teslim zamanı geçmiş ve iş emri teslim edilmemişse iş emri "gecikti" metniyle gösterilir. Çevrimdışı öğenin telefondaki zamanı ayrıca saklanır; kayıt zamanı sunucunun alış zamanıdır (ADR-019). |
| **BR-16** | Araç, müşteri, kabul belgesi, iş emri, onay kaydı, servis fişi, imza, tahsilat, fatura, plaka kaydı ve sahiplik kaydı silinmez. Yalnız önerildi durumundaki kalem, kabul taslağı ve başlamamış randevu silinebilir. Personel silinmez, pasifleştirilir; sistemde en az bir aktif yönetici kalır. Pasif personel yeniden etkinleştirilebilir; etkinleştirme oturum açmaz, personel yeniden giriş yapar. |
| **BR-17** | Tahsilat yöntemi nakit, kart, havale ya da çek/senettir. Çek/senette vade tarihi zorunludur. Tahsilat tutarı tam kuruştur, 0'dan büyüktür ve tahsilat anındaki bakiyeyi aşamaz. Kısmi tahsilat yapılabilir. Bakiye = onaylı toplam − net tahsilat. Ödeme durumu KT-4'tedir. İptal edilmiş iş emrine tahsilat alınmaz. |
| **BR-18** | Kaydedilen tahsilat silinmez ve değiştirilmez. Yanlış tahsilat ters kayıtla düzeltilir. Ters kayıt ilk kayda bağlıdır, tutarı ilk kaydın tutarıdır ve gerekçesi zorunludur. Bir tahsilatın en çok bir ters kaydı vardır; ters kaydın ters kaydı yapılmaz. |
| **BR-19** | Randevu kayıtlı bir araç için alınır ve 30 dakikalık bir dilimi kaplar. Başlangıç saati İstanbul saatiyle :00 ya da :30'dur ve geçmişte olamaz. Bir dilimde birden çok randevu olabilir. Saklanan durumlar: Bekleniyor, Geldi, Gelmedi. Başlangıç saati geçmiş ve Bekleniyor durumundaki randevu "Gecikti" metniyle gösterilir; bu durum saklanmaz. "Geldi · Kabul başlat" randevuyu Geldi yapar ve kabulü randevuya bağlar. Danışman randevuyu yalnız başlangıç saatinden sonra Gelmedi yapar. Aynı araç için aynı günde ikinci Bekleniyor randevu alınamaz; var olan randevu gösterilir (S11 Durumlar). |
| **BR-20** | TCKN 11, VKN 10 hanedir ve resmî denetim basamağı algoritmasına uyar. Bu numaralar yalnız fatura için saklanır. Ekranlarda maskeli gösterilir: ilk hane ve son iki hane açık, diğerleri • (örnek: `1•••••••••24`). Numaralar sunucu günlüğüne yazılmaz. Maskesiz değer yalnız UBL-TR belgesinde ve fatura PDF'indedir. Servisin kendi VKN'si de aynı denetimden geçer; ayarlar ekranında ve API yanıtında maskelidir. |
| **BR-21** | Fatura yalnız **Teslim edildi** durumundaki iş emrinin onaylı kalemlerinden üretilir. Alıcının VKN'si ya da TCKN'si GİB'in kayıtlı kullanıcı listesindeyse tür e-Fatura, değilse e-Arşiv'dir. Fatura UBL-TR biçiminde ve PDF olarak üretilir. Durumlar: Taslak, Gönderildi (test), Hata. Hata durumundaki fatura düzeltilip yeniden gönderilir. Gönderilmiş fatura değiştirilemez. Bir iş emrinin en çok bir faturası vardır. |
| **BR-22** | Kabulde (teslim eden), link onayında (araç sahibi) ve teslimde (teslim alan) ad, beyan ve çizilen imza zorunludur. Telefonla işlenen kararda imza alınmaz; kanal "telefon" olarak kalır. Kaydedilen imza değiştirilemez (ADR-021). |
| **BR-23** | Teknisyen telefonu çevrimdışıyken yalnız şunları yapar: bulgu ve fotoğraf ekleme, iş sayacını başlatma ve duraklatma, onaylı kalemi "yapıldı" işaretleme. Durum geçişi sunucu ister. Bekleyen öğe sunucuya gönderilene kadar telefonda kalır; uygulama hiçbir öğeyi kendiliğinden silmez. Sunucu son karar vericidir; sonuç KT-5'tedir. Aynı öğe birden çok kez gelirse tek etki oluşur (ADR-019). |
| **BR-24** | Teknisyen iş sayacını yalnız atandığı iş emrinde başlatır. Bir teknisyenin aynı anda en çok 1 çalışan sayacı olur; yeni sayaç başlarsa çalışan sayaç duraklar. Çalışma süresi, başlatma ile duraklatma arasındaki sürelerin toplamıdır. Sayaç tutarı değiştirmez; işçilik tutarı kalemdeki süreden gelir (BR-03). İş emri başka teknisyene geçince, iptal edilince ya da Teşhis, İşlemde ve Onay bekliyor dışında bir duruma geçince sunucu çalışan sayacı kendisi duraklatır. Bu duraklatmanın zamanı sunucunun zamanıdır. |
| **BR-25** | Hazır paket, servisin tanımladığı adlı bir kalem listesidir. Paket iş emrine eklenince her kalemi ayrı bir kalem olur ve BR-09'a uyar: Açık durumunda onaylı, sonra önerildi başlar. Paketin sonradan değişmesi eklenmiş kalemleri değiştirmez. |
| **BR-26** | Sonraki bakım km'si ve tarihi teslimde girilir ve isteğe bağlıdır. Km, çıkış km'sinden büyüktür; tarih teslim gününden sonradır. Sonraki bakım servis fişinde, araç kartında ve durum sayfasında görünür. Sistem hatırlatma göndermez (K2). |
| **BR-27** | Ciro, teslim edilmiş iş emirlerinin onaylı kalemlerinin KDV dahil toplamıdır ve teslim gününe yazılır. Ortalama teslim süresi, kabul zamanından teslim zamanına kadar geçen sürenin ortalamasıdır. Ek iş onay oranı, müşteri kararı verilmiş kalemlerde onaylanan kalemlerin oranıdır. Açık bakiye, teslim edilmiş iş emirlerinin 0'dan büyük bakiyelerinin toplamıdır. Raporda yalnız kayıtlı veriden hesaplanan sayılar gösterilir. |
| **BR-28** | Teslim sözü varsayılanı ayarlarda seçilir: Yok, Aynı gün 18:00, Ertesi gün 12:00 ya da Ertesi gün 18:00 (İstanbul saati). Kabulde açılan iş emrinin söz verilen teslim zamanı bu seçimle doldurulur; hesaplanan zaman kabul anından önce ya da ona eşitse bir gün sonrası alınır. Danışman zamanı iş emrinde değiştirebilir. Varsayılan "Yok"tur. |
| **BR-29** | Fatura seri öneki 3 karakterdir: büyük harf (A–Z) ya da rakam. Fatura numarası önek, yıl ve 9 haneli sıradır (GİB e-Arşiv biçimi, ör. `SFA2026000000001`). Önek girilmemişse fatura oluşturulamaz (UC-09, 4b). |

**BR-12 · Durum geçişlerini kim tetikler**

| Geçiş | Tetikleyen |
|---|---|
| (başlangıç) → Açık | Sistem: kabul kaydedilince iş emri açılır |
| Açık → Teşhis | Danışman: teknisyen atayınca |
| Açık → İşlemde | Danışman: teknisyen atayıp "teşhis gerekmiyor" seçince (periyodik bakım) |
| Teşhis → İşlemde | Teknisyen: "ek iş yok" |
| Teşhis → Onay bekliyor, İşlemde → Onay bekliyor | Sistem: danışman onay isteyince |
| Onay bekliyor → İşlemde | Sistem: gösterilen tüm kalemler yanıtlanınca ve en az bir onaylı kalem varsa |
| Onay bekliyor → Teşhis | Danışman ya da servis sahibi: onay isteğini geri çeker. Müşteri hepsini erteledi ve onaylı kalem yoksa (KT-1 sütun 4) ya da müşteri karar vermeden istek düzeltilecekse (ör. yanlış fiyat) kullanılır. Önerilen ve ertelenen kalemler olduğu gibi kalır; linkteki karar eylemleri kapanır. |
| İşlemde → Parça bekliyor, Parça bekliyor → İşlemde | Danışman ya da teknisyen |
| İşlemde → Teslime hazır | Teknisyen: "işler bitti" |
| Teslime hazır → Teslim edildi | Danışman: kapanış (BR-14) |
| Açık → İptal, Teşhis → İptal | Danışman: müşteri vazgeçti; gerekçe zorunlu |
| Onay bekliyor → İptal | Danışman: hiç onaylı kalem yoksa; gerekçe zorunlu |

**Karar tabloları**

Aşağıdaki tablolar BR-12, BR-13, BR-14, BR-17 ve BR-23'ün koşul birleşimlerini tanımlar. Testler girdilerini bu tablolardan alır ([doğrulama çerçevesi](../faz2/dogrulama-cercevesi.md), Bölüm 3.3). E: evet, H: hayır.

**KT-1 · Müşteri kararından sonra iş emri durumu (BR-12, UC-06)**

| Koşul | 1 | 2 | 3 | 4 |
|---|:---:|:---:|:---:|:---:|
| İş emrinde daha önce onaylanmış kalem var mı? | E | E | H | H |
| Bu gönderimde en az bir kalem onaylandı mı? | E | H | E | H |
| **Sonuç** | İşlemde | İşlemde | İşlemde | Onay bekliyor kalır; danışman onay isteğini geri çekip (Teşhis) yeni öneri yapar ya da İptal'e alır |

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
| Teslim alanın adı, beyanı ve imzası alındı mı? | E | E | E | E | H |
| **Sonuç** | Kapanır, fiş üretilir | Red | Red | Red | Red |

Her red durumunda eksik madde kullanıcıya gösterilir.

**KT-4 · Ödeme durumu (BR-17, UC-09)**

Net tahsilat = tahsilatlar − ters kayıtlar.

| Koşul | 1 | 2 | 3 | 4 |
|---|:---:|:---:|:---:|:---:|
| Onaylı toplam > 0 mı? | H | E | E | E |
| Net tahsilat > 0 mı? | – | H | E | E |
| Net tahsilat < onaylı toplam mı? | – | – | E | H |
| **Sonuç** | Tutar yok; tahsilat alınmaz | Ödenmedi | Kısmi ödendi | Ödendi |

Net tahsilat onaylı toplamı aşamaz. Tahsilat bakiyeyi aşamaz (BR-17) ve onaylı kalemin tutarı değişmez (BR-10).

**KT-5 · Çevrimdışı öğenin sunucudaki sonucu (BR-23, UC-14)**

| Koşul | 1 | 2 | 3 | 4 | 5 |
|---|:---:|:---:|:---:|:---:|:---:|
| Aynı anahtarlı öğe sunucuda kaydedilmiş mi? | E | H | H | H | H |
| Öğedeki atama iş emrinin güncel ataması mı? | – | H | E | E | E |
| İş emrinin durumu bu işleme izin veriyor mu? | – | – | H | E | E |
| Öğe iş kurallarına uyuyor mu (ör. KT-2)? | – | – | – | H | E |
| **Sonuç** | Başarılı; değişiklik yok | Red: iş başka teknisyende | Red: iş emrinin yeni durumu yazılır | Red: kuralın mesajı | Kaydedilir |

Reddedilmiş bir anahtar yeniden gelirse sunucu öğeyi yeniden değerlendirir (sütun 2 – 5). Sunucu reddedilmiş bir öğe için "Başarılı" döndürmez. Red hiçbir etki yazmadığı için yeniden değerlendirme güvenlidir.

Her öğe, telefonun öğeyi eklerken gördüğü atamanın kimliğini taşır. Atama her değiştiğinde yeni kimlik alır. Bu yüzden iş başka teknisyene geçip aynı teknisyene dönerse eski öğe sütun 2'de reddedilir.

Sunucuya ulaşılamazsa öğe kuyrukta bekler. Reddedilen öğe, red nedeniyle telefonda kalır. Teknisyen "Danışmanı ara", "Yeniden dene" ya da "Telefondan sil" seçer; silme onay ister. "Yeniden dene", önce iş listesini yeniler, sonra öğeye telefonun güncel atama kimliğini yazar ve öğeyi kuyruğun sonuna alır.

**KT-5a · Öğe türüne göre izin veren durumlar (KT-5 sütun 3) · Öneri, ekip kararı**

| Öğe | İzin veren durumlar |
|---|---|
| Bulgu (fotoğraflarıyla) | Teşhis, İşlemde, Onay bekliyor |
| Sayaç başlat | Teşhis, İşlemde, Onay bekliyor |
| Sayaç duraklat | Her durum; sayaç çalışmıyorsa değişiklik olmaz |
| "Yapıldı" işareti | İşlemde, Onay bekliyor |

Bu tablo çevrimdışı modelle denetlenen öneridir. Kodlanmış UC-05 bulguyu yalnız Teşhis ve İşlemde'de kabul eder; Onay bekliyor için Faz 1 incelemesindeki YN-03 ekip kararını bekler; danışman onay isteğini geri çekince (Onay bekliyor → Teşhis) teknisyen yeniden bulgu ekler. Parça bekliyor modelde yoktur; ekip bu durumu da karara bağlar.

## 5. Fonksiyonel gereksinimler (FR)

| Kod | Gereksinim | Kabul ölçütü |
|---|---|---|
| **FR-01** | Personel kullanıcı adı ve parolayla giriş yapar; parolalar Argon2id ile özetlenir. Girişten sonra rolüne göre ilk ekran açılır (yönetici ve danışman: atölye panosu, teknisyen: işlerim). 3 ardışık hatalı girişten sonra uygulamanın kendi ürettiği CAPTCHA istenir (S18b). Giriş yapılmadan hiçbir personel ekranı açılmaz. | Yanlış parola genel mesajla reddedilir; veritabanında düz metin parola yoktur; 3. hatalı denemeden sonra CAPTCHA istenir; pasif personel giriş yapamaz; teknisyen fiyatlandırma işlemini çalıştıramaz. |
| **FR-02** | Yönetici servis bilgilerini (ad, telefon, il ve ilçe, adres), fatura bilgilerini (unvan, VKN, vergi dairesi, fatura seri öneki) ve varsayılanları (saat ücreti, KDV oranı, teslim sözü) düzenler (S17 Servis ve fatura). Ekran sıradaki iş emri numarasını salt okunur gösterir; ayarları son kaydeden personelin adı ve zamanı saklanır ve görünür. Personel ekler (ad, kullanıcı adı, rol, teknisyende isteğe bağlı uzmanlık, geçici parola), rolünü ve teknisyenin uzmanlığını değiştirir, pasifleştirir ve yeniden etkinleştirir (S17 Personel). Listede durum (Aktif, Parola değişmeli, Pasif) ve son giriş zamanı görünür. Personel ilk girişte parolasını değiştirir (S18c). | Aynı kullanıcı adı ikinci kez eklenemez; pasifleştirilen teknisyen atama listesinden çıkar ve giriş yapamaz; etkinleştirilen personel yeniden giriş yapar; son aktif yönetici pasifleştirilemez; danışman personel ekranını açamaz; geçersiz VKN reddedilir ve VKN maskeli görünür; 3 karakter olmayan seri öneki reddedilir; teknisyen olmayan personelin uzmanlığı yoktur. |
| **FR-03** | Genel arama: plaka, şasi numarasının son 6 hanesi, müşteri telefonu ya da müşteri adı. Sonuçlar eşleşme nedeniyle ("plaka", "telefon" …) listelenir. | "34abc123", "34 ABC 123" ve "34 abc 123" aynı aracı bulur; telefonla aramada müşterinin tüm araçları gelir; sonuç yoksa plaka alanı dolu "Yeni araç kaydı" önerilir. |
| **FR-04** | Hızlı araç kaydı (S19): plaka (Türk ya da yabancı), marka, model zorunlu; şasi numarası, model yılı ve renk isteğe bağlı. Sahip, kayıtlı müşteriler arasından seçilir ya da yeni müşteri (ad, telefon, tür, iletişim izni) olarak girilir. | Aynı plaka ikinci kez reddedilir ve mevcut araca bağlantı gösterilir; geçersiz Türk plakası reddedilir; yabancı plaka işaretlenince biçim denetimi atlanır; kayıttan sonra kabul formu bu araçla açılır. |
| **FR-05** | Dijital araç kabulü (S4): giriş km, şikâyet (hazır şikâyet çipleri ve serbest metin), altı açı fotoğrafı (ön, arka, sol, sağ, gösterge, iç mekân; hasar isteğe bağlı), teslim eden (araç sahibi ya da başka biri ve adı), kampanya izni, kabul beyanı ve imza. "Taslak kaydet" formu kilitlemeden saklar. Kaydedilince teslim zamanı atanır, belge kilitlenir ve iş emri **Açık** durumunda açılır. Randevudan başlayan kabul randevuya bağlanır. | Eksik açıyla ya da imzasız kaydedilemez; kayıttan sonra km değiştirilemez; son km'den düşük km için gerekçe istenir; açık iş emri olan araca ikinci kabul başlatılamaz; taslak iş emri açmaz ve sonra sürdürülür. |
| **FR-06** | İş emrinde söz verilen teslim zamanı girilir ve teknisyen atanır. İşçilik kalemi (açıklama, süre, saat ücreti, KDV oranı) ve parça kalemi (ad, miktar, birim, birim fiyat, KDV oranı) eklenir. Kalem matrahı, KDV'si ve iş emri toplamı anlık gösterilir. | 1 saat × 1.500 TL işçilik + 1 × 2.400 TL parça, %20 KDV ile 4.680,00 TL eder; 0,33 × 1.001 TL kalemin KDV'si 66,07 TL'dir; onaylı kalemin fiyatını değiştirme reddedilir. |
| **FR-07** | İş emri durumları BR-12'ye göre değişir; her geçişin zamanı ve yapan personel iş emrinde listelenir. | Açık → Teslim edildi denemesi reddedilir; teknisyen kendi iş emrinde Teşhis → İşlemde yapabilir; geçiş geçmişi sırasıyla görünür. |
| **FR-08** | Atölye panosu, kapanmamış iş emirlerini durum kolonlarında gösterir (Açık, Teşhis, Onay bekliyor, İşlemde, Parça bekliyor, Teslime hazır). Kartta plaka, araç, teknisyen ve söz verilen saat yazar. Teknisyen panoyu salt okunur ve fiyatsız görür; yalnız kendi işini açar (proje sorumlusunun 07.12.2026 kararı). | Söz verilen zamanı geçmiş kart "gecikti" metniyle görünür; teslim edilen ya da iptal edilen iş emri panodan çıkar; teknisyenin panosunda tutar, ödeme ve müşteri yoktur. |
| **FR-09** | Teknisyen "İşlerim" ekranında kendisine atanmış, kapanmamış iş emirlerini söz verilen saate göre sıralı görür; iş emrinde şikâyeti ve kabul fotoğraflarını açar. | Başka teknisyenin iş emri listede görünmez ve doğrudan bağlantı ya da kimlikle de açılamaz; ekran 360 px genişlikte yatay kaydırmasız kullanılır. |
| **FR-10** | Teknisyen bulgu ekler (renk, not, fotoğraf) ve bulguya bağlı kalem önerir: işçilik (açıklama, tahmini süre) ya da parça (ad, miktar, birim). Teknisyen fiyat girmez; önerilen kalem **önerildi** durumunda oluşur. | Kırmızı ya da sarı bulgu notsuz veya fotoğrafsız kaydedilemez; yeşil bulgu not ve fotoğraf olmadan kaydedilir; önerilen kalem danışmanın iş emrinde fiyatsız görünür. |
| **FR-11** | Danışman önerilen kalemleri fiyatlandırıp "Onay iste" der. Sistem iş emrinin müşteri linkini (yoksa) üretir, servis adı, plaka ve linkten oluşan hazır mesaj metnini gösterir ve iş emrini **Onay bekliyor**'a alır. "WhatsApp'ta aç" düğmesi WhatsApp'ı müşterinin numarası ve bu metinle açar; "Metni kopyala" metni panoya alır. | Fiyatı eksik kalemle ya da önerilen kalem yokken onay istenemez; ikinci onay isteğinde aynı link kullanılır; link anahtarı en az 128 bit rastgeledir; sistem mesaj göndermez. |
| **FR-12** | Müşteri onay sayfası (S9, S9b) giriş istemez. Servis adı ve telefonu, plaka ve araç, şikâyet, bulgular (renk metni ve fotoğraflarla) ve bulgulara bağlı önerilen kalemler fiyatlarıyla görünür. Her kalem için "Onayla" ya da "Şimdilik değil" seçilir, onaylanan toplam gösterilir. Müşteri adını yazar, beyanı onaylar, imzasını çizer ve gönderir. Sistem kararları, imzayı ve onay kaydını (zaman, ad, kanal, onaylanan toplam) tek işlemde kaydeder. | Ön balata onay, arka erteleme: ön onaylandı, arka ertelendi, onay tutarı 4.680,00 TL; karar verilmemiş kalem varken ya da imzasız gönderilemez; ikinci gönderim hiçbir şeyi değiştirmez ve "kararınız alındı" der; geçersiz ya da kapanmış linkte iş emri bilgisi görünmez. |
| **FR-13** | Müşteri kararını telefonda verirse danışman kararları kalem bazında işler; onay kaydının kanalı "telefon" olur ve kaydeden danışman saklanır. | Telefonla işlenen kararlar FR-12 ile aynı kurallara uyar; imza istenmez; onay kaydında kanal ve danışman görünür. |
| **FR-14** | Teslim ve kapanış (S6): kontrol listesi (önerilen kalem kalmadı, durum Teslime hazır, çıkış km, teslim alanın adı, beyanı ve imzası) tamamlanınca danışman iş emrini kapatır. Sistem servis fişini onaylı kalemlerden üretir (yapılan işler, matrah, KDV, toplam, giriş ve çıkış km, sonraki bakım, teslim zamanı), iş emrini **Teslim edildi**'ye alır, iş emrini ve fişi kilitler, linkteki onay eylemlerini kapatır. Fiş tarayıcıdan yazdırılabilir. | Önerilen kalem varken ya da imzasız kapanış reddedilir; çıkış km < giriş km reddedilir; kapanıştan sonra kalem düzenleme reddedilir; fiş toplamı onaylı kalemlerin toplamına eşittir; ertelenen kalem fişe girmez. |
| **FR-15** | Araç kartı: araç bilgisi, sahibi, geçmiş iş emirleri (tarih sırasıyla) ve ertelenen kalemler. Kartta "Kabul başlat" eylemi bulunur. | Ertelenen arka balata kalemi araç kartında görünür; eski iş emirlerinin kalemleri yenisiyle karışmaz. |
| **FR-16** | Randevu takvimi (S11): gün ve hafta görünümü, 30 dakikalık dilimler. Danışman kayıtlı araç için randevu ekler (S11 Yeni randevu: araç, başlangıç, talep notu), değiştirir ve siler. Randevu durumları S11 Durumlar'daki gibi gösterilir (BR-19). "Geldi · Kabul başlat" kabul formunu randevuya bağlı açar. Kayıt sonrası müşteriye gidecek hazır metin K2'ye göre gösterilir. | 10:15 başlangıç reddedilir; geçmiş saat reddedilir; başlangıcı geçmiş Bekleniyor randevu "Gecikti" yazar; Geldi'den sonra açılan kabul belgesinde randevu bağı vardır; bir randevu ikinci kez kabule bağlanamaz. |
| **FR-17** | Tahsilat (S13 Tahsilat al, S6): danışman iş emrine yöntem, tutar ve (çek/senette) vade tarihiyle tahsilat ekler. Sistem net tahsilatı, bakiyeyi ve ödeme durumunu (KT-4) gösterir. Yönetici yanlış tahsilatı gerekçeyle ters kayda alır (BR-18). | 4.680,00 TL'lik iş emrinde 2.000,00 TL nakit sonrası bakiye 2.680,00 TL ve durum "Kısmi ödendi"dir; bakiyeyi aşan tutar reddedilir; tahsilat silinemez; ters kayıttan sonra bakiye geri artar; aynı tahsilatın ikinci ters kaydı reddedilir; danışman ters kayıt yapamaz. |
| **FR-18** | Fatura (S13 Fatura detayı): danışman teslim edilmiş iş emrinden fatura oluşturur. Sistem alıcının TCKN'sini ya da VKN'sini ister, türü (e-Fatura ya da e-Arşiv) bağdaştırıcının kayıtlı kullanıcı sorgusuyla seçer ve UBL-TR belgesiyle PDF'i üretir. "Gönder" faturayı test modundaki bağdaştırıcıya verir. Durum Taslak, Gönderildi (test) ya da Hata olur (BR-21). | Fatura toplamı servis fişi toplamına eşittir; teslim edilmemiş iş emrine fatura oluşturulamaz; aynı iş emrine ikinci fatura oluşturulamaz; UBL-TR belgesi şema denetiminden geçer; test modunda gerçek gönderim yapılmaz ve ekranda "test" yazar; Hata'daki fatura düzeltilip yeniden gönderilir. |
| **FR-19** | İmza alanı (S4, S6, S9b): kişi parmağıyla ya da fareyle imzasını çizer; "Temizle" alanı boşaltır. İmza adla ve beyanla birlikte kaydedilir (BR-22). Kayıtlı imza kabul belgesinde, onay kaydında ve servis fişinde görünür. | Boş imza alanıyla kaydedilemez; kayıtlı imza değiştirilemez; imza dosyasında meta veri yoktur; boyut sınırını aşan imza reddedilir. |
| **FR-20** | Raporlar ve yönetici panosu (S12, telefonda S12m): seçilen tarih aralığında ciro, açık ve geciken iş emri sayısı, ortalama teslim süresi, ek iş onay oranı, teknisyen başına açık iş ve kayıtlı çalışma süresi, açık bakiye (BR-27). | Senaryodaki iş emri teslim gününde 4.680,00 TL ciro yazar; ertelenen kalem ciroya girmez; teslim edilmemiş iş emri ciroya girmez; onay oranı 1 onay ve 1 ertelemede %50'dir; danışman ve teknisyen raporu açamaz; S12m 360 px'te yatay kaydırmasızdır. |
| **FR-21** | Listeler (S14 İş emirleri, S15 Araçlar, S16 Müşteriler): sayfalı tablo, arama ve süzme. İş emri listesi durum, tarih ve ödeme durumuna göre süzülür. Satır ilgili detayı açar. | Teslim edilmiş ve iptal edilmiş iş emirleri de listelenir; süzgeç ve sayfa değişince sonuç sayısı doğrudur; teknisyen listeleri açamaz. |
| **FR-22** | Müşteri kartı (S16b): müşteri bilgisi (TCKN ya da VKN maskeli), araçları, iş emirleri, toplam bakiye, iletişim ve kampanya izni ve izin zamanı. | Müşterinin iki aracı ve iş emirleri kartta görünür; bakiye, iş emirlerinin bakiyelerinin toplamıdır; TCKN `1•••••••••24` biçiminde görünür. |
| **FR-23** | Hazır paketler ve kontrol maddeleri (S17 Paketler ve kontrol maddeleri): yönetici paket ekler, düzenler ve pasifleştirir (ad ve kalem listesi). Yönetici kontrol maddelerini ve her maddenin hazır notlarını düzenler. Danışman paketi iş emrine ekler (BR-25). Teknisyen bulgu eklerken kontrol maddesini ve hazır notu seçer. | 3 kalemli paket Açık iş emrine 3 onaylı kalem ekler; Teşhis'teki iş emrine 3 önerildi kalem ekler; paketi değiştirmek eklenmiş kalemleri değiştirmez; danışman paket tanımını değiştiremez. |
| **FR-24** | Atölye panosu ekleri (S1): plaka, teknisyen ve "bugün" ya da "bu hafta" süzgeci (bugün: söz verilen zaman bugün ya da geçmiş; bu hafta: haftanın pazarına kadar; söz verilen zamanı olmayan kart gün süzgecinde görünmez); TV modu; kartta onaylı toplam, ödeme durumu ve linkin son açılma zamanı. TV modu salt okunurdur, tutar göstermez ve kendiliğinden yenilenir. | Plaka süzgeci yalnız o aracın kartını bırakır; TV modunda düğme ve tutar yoktur; müşteri linki açtıktan sonra kartta açılma zamanı görünür. |
| **FR-25** | İş emri detayı ekleri (S5): durum adımları, sekmeler, özet kartı (toplam, bakiye, ödeme durumu), hazır paket ekleme. Link açıldıysa ve karar gelmediyse "Müşteri linki açtı" bildirimi açılma zamanıyla görünür. "Hatırlatma gönder" hazır hatırlatma metnini K2'ye göre WhatsApp düğmesiyle ve "Metni kopyala" ile verir. | Karar gelince "Müşteri linki açtı" bildirimi kalkar; hatırlatma sistemden mesaj göndermez; özet kartının toplamı ve bakiyesi KT-4 ile tutarlıdır. |
| **FR-26** | Araç kartı ekleri (S3): servis geçmişi, plaka geçmişi, sahiplik geçmişi ve km geçmişi sekmeleri; sonraki bakım; ertelenen kalemler ve "Yeni teklife ekle". Danışman plakayı ya da sahibi değiştirir; eski değer geçmişte başlangıç ve bitiş tarihiyle kalır. "Yeni teklife ekle", ertelenen kalemi aracın açık iş emrine yeni bir önerildi kalem olarak kopyalar. | Plaka değişince eski plaka geçmişte başlangıç ve bitiş tarihiyle görünür; yeni plaka BR-04'e göre tekildir; ertelenen kalem açık iş emri yokken eklenemez; kopyalanan kalem önerildi başlar, ertelenen kalem ertelendi kalır. |
| **FR-27** | Teknisyen ekleri (S7, S8, S20): "Bugün" ya da "Tümü" süzgeci, iş başına ilerleme (yapıldı işaretli onaylı kalem / onaylı kalem), alt menü, iş sayacı (başlat, duraklat, toplam süre; BR-24), onaylı kalemi "yapıldı" işaretleme, bulguda kontrol maddesi seçici ve hazır notlar. Hiçbir teknisyen ekranında fiyat yoktur. | İkinci işte sayaç başlayınca ilk işin sayacı durur; ilerleme 2 kalemden 1'i yapıldığında %50'dir; teknisyen yanıtlarında fiyat ve tutar alanı yoktur. |
| **FR-28** | Çevrimdışı çalışma (S21–S21e): bağlantı yokken telefon bunu bir göstergeyle bildirir ve BR-23'teki işlemleri kuyruğa alır. Bağlantı gelince kuyruk sırayla gönderilir. Bekleyen ve reddedilen öğeler bir listede görünür; reddedilen öğede neden ve üç eylem vardır (KT-5). Durum geçişi düğmeleri çevrimdışıyken kapalıdır. | Uçak modunda eklenen bulgu ve fotoğraf, bağlantı gelince bir kez kaydedilir; aynı öğe iki kez gönderilince bir bulgu oluşur; iş başka teknisyene atandıysa öğe nedenle reddedilir ve telefonda kalır; "Telefondan sil" onay ister; uygulama yeniden açılınca kuyruk durur. |
| **FR-29** | Müşteri durum sayfası (S10): linkte iş emrinin durumu adımlarla, söz verilen teslim zamanı, servis adı ve telefonu, sonraki bakım. Onay bekleyen kalem varsa sayfa onay bölümüne yönlendirir. Danışman linki onay istemeden de üretir ("Durum linki") ve K2'ye göre gönderir; bu, BR-11'deki tek linktir. | Durum değişince sayfa yeni durumu gösterir; sayfada müşteri telefonu ve fiyatlı iç not yoktur. |
| **FR-30** | Teslim özeti ve fatura (S22, S22b, S22c): teslimden sonra link 30 gün yapılan işleri, toplamı, ödeme durumunu, sonraki bakımı ve fatura PDF'ini gösterir. Onay düğmeleri yoktur (BR-11). | Teslimden 29 gün sonra özet açılır, 31 gün sonra genel mesaj görünür; teslimden sonra karar gönderimi reddedilir; iptal edilmiş iş emrinin linki hemen genel mesaj verir. |
| **FR-31** | Bildirim listesi: üst çubuktaki zil yönetici ve danışmana olay listesini açar. Olaylar: müşteri kararı geldi, müşteri linki açıldı, randevudaki araç geldi. Her olay iş emrine ya da randevuya bağlantı verir; okunmamış sayı zilde görünür. Ayrıntılı tasarım bekliyor. | Müşteri kararından sonra listede bir olay oluşur; olay açılınca okundu sayılır; teknisyen zili görmez. |
| **FR-32** | Sonraki bakım (S6): danışman teslimde sonraki bakım km'sini ve tarihini girer (BR-26). | Çıkış km'sinden küçük ya da eşit km reddedilir; sonraki bakım fişte, araç kartında ve durum sayfasında görünür. |

## 6. Fonksiyonel olmayan gereksinimler (NFR) · ISO/IEC 25010

| Kod | ISO/IEC 25010 özelliği | Ölçülebilir hedef | Ölçüm |
|---|---|---|---|
| **NFR-01** | Bakım yapılabilirlik | Fonksiyon başına McCabe karmaşıklığı ≤ 10 | Python'da `radon` ve `xenon`, TypeScript'te ESLint `complexity` kuralı (CI) |
| **NFR-02** | Bakım yapılabilirlik · test edilebilirlik | Python arka ucunda (`api`, `services`, `repository`) satır ve dal kapsaması ≥ %80; ön yüzde ≥ %70 | `pytest-cov`, Vitest (CI) |
| **NFR-03** | Güvenlik · özgünlük | Parolalar Argon2id; `bandit` yüksek önemli bulgu 0; `pip-audit` ve `npm audit` yüksek önemli açık 0 | CI |
| **NFR-04** | Güvenlik · gizlilik ve bütünlük | Her servis fonksiyonu rolü ve kaydın sahipliğini denetler; rol ve yetki matrisindeki her izinsiz eylem reddedilir (teknisyenin başka teknisyenin iş emrine erişimi dahil) | Rol × eylem testleri |
| **NFR-05** | Güvenlik · gizlilik | Müşteri linki anahtarı ≥ 128 bit kriptografik rastgele; geçersiz, kapanmış, süresi geçmiş ve hiç var olmamış anahtar aynı genel mesajı alır; sayfa yalnız ilgili iş emrini gösterir, müşterinin telefonunu göstermez | Birim testleri, kod incelemesi |
| **NFR-06** | Güvenlik | Hata durumunda kullanıcıya genel mesaj gösterilir; yığın izi ve iç yapı bilgisi arayüze yansımaz | Hata senaryosu testi |
| **NFR-07** | Güvenilirlik | Müşteri kararı, durum geçişi, kapanış, tahsilat ve ters kayıt tek veritabanı işleminde yapılır; aynı istek iki kez gelirse tek etki oluşur | Tekrar istek testleri |
| **NFR-08** | Fonksiyonel uygunluk · doğruluk | Para hesabında yuvarlama hatası 0 (tamsayı kuruş, BR-03); bakiye, fatura ve rapor toplamları onaylı kalemlerden aynı fonksiyonla hesaplanır | Birim testleri, özellik tabanlı test |
| **NFR-09** | Kullanılabilirlik | [Kullanılabilirlik testi](../05-dogrulama/kullanilabilirlik-testi-plani.md) eşikleri: araç kabulü < 3 dk; görev 3'te 5 katılımcıdan en az 4'ü kalem kararını doğru verir; bulgu kaydı < 1 dk; görevlerin %80'i yardımsız; ortalama SEQ ≥ 5,5 | Kullanılabilirlik testi (Faz 4) |
| **NFR-10** | Kullanılabilirlik · erişilebilirlik | Metin kontrastı ≥ 4,5:1, arayüz bileşenleri ≥ 3:1 (WCAG 2.2 AA); durum, bulgu, ödeme durumu ve gecikme metinle de yazılır; müşteri, teknisyen ve S12m ekranları 360 px genişlikte yatay kaydırmasız; imza alanının yanında metin beyanı vardır | Kontrast ölçümü, ekran kontrolü |
| **NFR-11** | Performans verimliliği | 10.000 araçlık sentetik veride genel arama ≤ 1 sn (yerel ortam) | Zamanlı test |
| **NFR-12** | Güvenlik · gizlilik (KVKK) | Demo ve testlerde yalnız sentetik veri; yüklenen fotoğrafların ve imzaların bütün meta verisi silinir; fotoğraflar ve imzalar yalnız yetkili personele ve ilgili müşteri linkine açılır | Veri seti incelemesi, birim testi |
| **NFR-13** | Taşınabilirlik | Uygulama README'deki komutlarla kurulup çalışır ve bulutta yayınlanır | Faz 4 devreye alma kaydı |
| **NFR-14** | Güvenlik · gizlilik ve bütünlük | Personel oturumu `HttpOnly`, `Secure` ve `SameSite=Strict` çerezle taşınır; durumu değiştiren her API isteği CSRF denetiminden geçer; kullanıcının girdiği metin ön yüzde HTML olarak yorumlanmaz | API testleri, tarayıcı testi, kod incelemesi |
| **NFR-15** | Güvenilirlik · kurtarılabilirlik | Çevrimdışı kuyruktaki öğe tarayıcı kapanıp açılınca da durur; bağlantı gelince her öğe en çok bir kez etki eder; uygulama hiçbir öğeyi kendiliğinden silmez | Sürücüyle çevrimdışı senaryo; tekrar gönderim testi; TLA+ modeli (ADR-019) |
| **NFR-16** | Fonksiyonel uygunluk · doğruluk ve güvenlik | Her UBL-TR belgesi GİB şemasından geçer; fatura toplamı servis fişi toplamına eşittir; test modunda bağdaştırıcı gerçek bir adrese bağlanamaz | Şema doğrulama testi; bağdaştırıcı birim testi |
| **NFR-17** | Güvenlik · gizlilik (KVKK) | TCKN ve VKN yalnız fatura alıcısı tablosunda (servisin kendi VKN'si servis ayarında) durur; ekranda, API yanıtında ve müşteri sayfasında maskelidir; sunucu günlüğünde yoktur | Şema testi, API yanıt testi, günlük taraması |

Eşikler ekibin önerisidir; ders yönergesindeki zorunlu sayısal sınırlar değildir. NFR-09'un eşikleri henüz ölçülmedi; kullanılabilirlik testi Faz 4'te yapılacak.

## 7. Veri modeli · MVP kapsamı

Kavramsal model: [veri-modeli.md](../03-yapi/veri-modeli.md). MVP'de kullanılan varlıklar:

| Varlık | MVP'de | Not |
|---|---|---|
| Servis | Evet | Tek kayıt (K1); il ve ilçe, fatura bilgileri (unvan, VKN, vergi dairesi, seri öneki), teslim sözü varsayılanı, son kaydeden ve zamanı |
| Personel | Evet | Rol: yönetici, danışman, teknisyen; aktif/pasif; teknisyende uzmanlık; son giriş zamanı |
| Kişi / Şirket | Evet | TCKN, VKN ve vergi dairesi yalnız fatura alıcısı bilgisi olarak, ayrı tabloda (BR-20); kampanya izni ve izin zamanı |
| Araç | Evet | Araç tipi kataloğu yerine marka ve model metni (K4) |
| Plaka Kaydı, Sahiplik | Evet | Plaka ve sahiplik geçmişi (FR-26); güncel değer araçta da durur |
| Kilometre Okuması | Evet | Son km denetimi (BR-08); km geçmişi sekmesi |
| Araç Kabul Belgesi | Evet | Ad, beyan ve imza (BR-22); altı açı; randevu bağı; taslak durumu |
| Fotoğraf | Evet | Kabul ve bulgu fotoğrafları |
| İmza | Evet | Kabul, onay ve teslim imzaları; değişmez (ADR-021) |
| İş Emri | Evet | Durum geçiş kaydı (FR-07) |
| Bulgu | Evet | Kontrol maddesine bağlanabilir; arıza kodu (DTC) isteğe bağlı |
| İşçilik Kalemi, Parça Kalemi | Evet | Tek tabloda; "yapıldı" işareti eklenir (FR-27) |
| Müşteri Onayı | Evet | Ad, beyan ve imza (link kanalı); IP adresi Faz 3 kararı |
| Müşteri Linki | Evet | BR-11; ilk ve son açılma zamanı |
| Servis Fişi | Evet | Sonraki bakım km ve tarihi (BR-26) |
| Randevu | Evet | 30 dakikalık dilim; süre alanı yok (BR-19) |
| Tahsilat | Evet | Ters kayıt aynı tabloda, ilk kayda bağlı (BR-18) |
| Fatura | Evet | UBL-TR, PDF, tür, durum, test modu (BR-21) |
| Bildirim | Evet | Yalnız uygulama içi olay; kanal yok (K2, FR-31) |
| Hazır Paket, Paket Kalemi | Evet | BR-25 |
| Kontrol Maddesi | Evet | Hazır notlarıyla (FR-23) |
| Zaman Kaydı | Evet | İş sayacı aralıkları (BR-24) |
| Çevrimdışı öğe kaydı | Evet | Sunucuda işlenen anahtarlar ve sonuçları (ADR-019) |
| Araç Tipi, Bakım Planı, Parça, Parça Uyumluluk | Hayır | K4 |

Kalemlerdeki "ödeyen" alanı MVP'de her zaman araç sahibidir; sigorta ve garanti ödeyenleri Could hikâyesi C2 ile kapsam dışıdır. Giriş denemeleri v1'deki gibi ayrı bir tabloda tutulur.

## 8. Doğrulanmamış varsayımlar

- Personalar proto-persona'dır; gerçek kullanıcıyla görüşülmedi.
- Başarı ölçütleri ve NFR-09 eşikleri hipotezdir; kullanılabilirlik testi henüz yapılmadı.
- Kabul belgesi ve servis fişi alanlarındaki "Yönetmelik md. 11" notları board'dan geliyor; hangi yönetmelik olduğu ve zorunlu alanları kaynakçaya eklenmeden önce doğrulanmalı.
- KDV oranları (%0, %1, %10, %20) yazıldığı tarihteki bilgiye dayanır; teslimden önce güncel mevzuatla karşılaştırılmalı.
- e-Fatura ve e-Arşiv kuralları (UBL-TR sürümü, fatura numarası biçimi, alıcının TCKN'si bilinmeyen e-Arşiv faturası) yazıldığı tarihteki bilgiye dayanır. GİB'in güncel teknik kılavuzlarıyla karşılaştırılmalı.
- Kayıtlı kullanıcı sorgusu ve gönderim, test modunda örnek bir listeyle çalışır. Gerçek bir entegratörün arayüzü bu bağdaştırıcıya uymayabilir.
- Çizilen imzanın hukuki kanıt değeri ıslak ya da elektronik imzayla aynı değildir; ekip bu sınırı raporda yazar.
- Telefon tarayıcısı, uzun süre açılmayan sitenin yerel verisini silebilir. "Uygulama öğeyi kendiliğinden silmez" kuralı tarayıcının bu davranışını engellemez (ADR-019).
- Kapsam genişlemesi süreyi aşabilir (proje riski P-01); use case sırası ekip kararıdır.

## 9. Terim sözlüğü

| Terim | Anlamı |
|---|---|
| Kabul belgesi | Aracın servise girişindeki km, şikâyet, fotoğraf, beyan ve imza kaydı; kaydedildikten sonra değişmez. |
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
| Tahsilat | Müşteriden alınan ödemenin kaydı. |
| Ters kayıt | Yanlış tahsilatı silmeden etkisizleştiren, ilk kayda bağlı kayıt. |
| Bakiye | Onaylı toplamdan net tahsilatın çıkarılmasıyla kalan tutar. |
| e-Fatura | GİB'in kayıtlı kullanıcı listesindeki alıcıya kesilen elektronik fatura. |
| e-Arşiv | Kayıtlı kullanıcı olmayan alıcıya kesilen elektronik fatura. |
| UBL-TR | GİB'in elektronik fatura için kullandığı XML biçimi. |
| ETTN | Her elektronik faturanın evrensel tekil kimliği (UUID). |
| Entegratör | Elektronik faturayı GİB'e ileten yetkili aracı firma. |
| Test modu | Bağdaştırıcının faturayı üretip gerçek alıcıya ve GİB'e göndermediği çalışma biçimi. |
| Hazır paket | Servisin tanımladığı, iş emrine tek seçimle eklenen kalem listesi. |
| Kontrol maddesi | Teknisyenin bulguda seçtiği denetim konusu (ör. ön balata). |
| Çevrimdışı kuyruk | Bağlantı yokken teknisyen telefonunda bekleyen işlemler. |
| Randevu dilimi | Takvimdeki 30 dakikalık zaman aralığı. |

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 24.11.2026 | İlk taslak: kapsam kararları, BR-01–16, FR-01–15, NFR-01–13, MVP veri kapsamı |
| v0.2 | 25.11.2026 | Arayüz yığını FastAPI + React oldu: K5 gerekçesi, NFR-01–03 ölçümleri ön yüzü de kapsayacak biçimde güncellendi; tarayıcı oturumu, CSRF ve XSS için NFR-14 eklendi |
| v0.3 | 04.12.2026 | Karar tabloları KT-1 – KT-3 test planından BR-12'nin altına taşındı, çünkü davranışı tanımlarlar. Kural sütunları K1… yerine 1… diye numaralandı (kapsam kısıtlarıyla karışmasın diye). |
| v0.4 | 05.12.2026 | BR-04: plaka normalize edilirken tireler de kaldırılır. Arama `35-XYZ-99` yazımını kabul ediyordu, kayıt reddediyordu; iki yol aynı yazımları kabul eder (UC-02 doğrulama bulgusu). |
| v0.5 | 06.12.2026 | Tahsilat ve cari hesap K3'ten K8'e taşındı. Proje sorumlusunun kabul ettiği K3 yalnız e-Fatura ve e-Arşivi kapsıyordu; tahsilatın MVP dışı kalması K8'in önerisidir ve ekip kararını bekler. |
| v0.6 | 06.12.2026 | Proje sorumlusunun kararı: Figma tasarımındaki her ekran (S1–S22) yapılır (K9). K3, K5, K6 ve K8 kaldırıldı; K7'de yalnız çoklu şube kaldı; K2 ve K4'e açıklama eklendi. Kapsam ve kapsam dışı listeleri, rol ve yetki matrisi yeniden yazıldı. BR-04, BR-07, BR-08, BR-11, BR-12, BR-14, BR-15 ve BR-16 değişti: kabulde altı açı ve imza, link teslimden sonra 30 gün açık, TCKN ve VKN yalnız fatura için. BR-17 – BR-27, KT-4, KT-5, FR-16 – FR-32, NFR-15 – NFR-17 eklendi. FR-02, FR-05, FR-11, FR-12, FR-14, NFR-05, NFR-07, NFR-08, NFR-10 ve NFR-12 değişti. Veri kapsamı, varsayımlar ve terimler güncellendi. Kural tablosundaki "Müşteri kaydında TCKN ve VKN alanı yoktur" satırı ve testi fatura use case'i (UC-09) kodlanınca değişir. |
| v0.7 | 06.12.2026 | ADR-019'un depo dışındaki biçimsel modeli üç boşluk buldu. KT-5'in 1. koşulu "kaydedilmiş mi" oldu: önceki metin reddedilmiş anahtara da "Başarılı" diyordu ve öğe sessizce kayboluyordu. 2. koşul öğedeki atama kimliğini sorar: önceki metin iş aynı teknisyene dönünce bayat öğeyi kabul ediyordu. BR-24'e sunucunun çalışan sayacı duraklatması eklendi: önceki metinde sayaç başkasının işinde çalışmaya devam ediyordu. KT-5a öneri olarak eklendi. "Yeniden dene" öğeyi kuyruğun sonuna alır. |
| v0.8 | 07.12.2026 | Proje sorumlusunun K9 kararıyla UC-01'in Figma öğeleri belgelere işlendi: FR-02'ye il ve ilçe, teslim sözü varsayılanı, salt okunur sıradaki iş emri numarası, ayarları son kaydeden, teknisyenin uzmanlığı, son giriş ve yeniden etkinleştirme eklendi. BR-16'ya etkinleştirme, BR-20'ye servisin kendi VKN'si eklendi. BR-28 (teslim sözü varsayılanı) ve BR-29 (fatura seri öneki) yeni. NFR-17 ve veri kapsamı güncellendi |
| v0.9 | 07.12.2026 | UC-06: BR-12 tablosuna Onay bekliyor → Teşhis eklendi (danışman ya da servis sahibi onay isteğini geri çeker). Önceki metinde müşteri hepsini erteleyince iş emri Onay bekliyor'da kalıyordu ve danışman yeni öneri yapamıyordu; KT-1'in 4. sütunu bu yolu yazar. BR-10'a karar turu eklendi: geri çekilip yeniden istenen teklifte eski sayfanın kararı kaydedilmez (biçimsel modelde D6). FR-11: önerilen kalem yokken onay istenemez |
| v0.10 | 10.12.2026 | UC-08: BR-19'a Figma S11 Durumlar'daki kayıt hatası kural olarak yazıldı: aynı araç için aynı günde ikinci Bekleniyor randevu alınamaz, var olan randevu gösterilir |
| v0.11 | 10.12.2026 | UC-04 eki: proje sorumlusunun 07.12.2026 kararıyla teknisyen panoyu salt okunur ve fiyatsız görür (rol matrisi, FR-08); FR-24'te "bugün" ve "bu hafta" süzgecinin tanımı yazıldı |
