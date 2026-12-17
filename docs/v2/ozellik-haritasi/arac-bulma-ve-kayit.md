# Araç bulma ve kayıt

> **Durum:** v0.9 taslak · 10.12.2026 · UC-02 eki: kart sekmeleri (plaka, sahiplik, km geçmişi), plaka ve sahip değişikliği, Yeni teklife ekle, Randevu ve Mesaj
>
> Danışman ve yönetici aracı plaka, şasi numarasının son 6 hanesi, telefon ya da müşteri adıyla arar (UC-02, FR-03). Her sonuç eşleşme nedenini yazar. Sonuç yoksa pencere yeni araç kaydını önerir; girdi plaka biçimindeyse plaka alanı dolu gelir. 50'den fazla araç eşleşirse pencere bunu yazar ve aramayı daraltmayı önerir. Hızlı kayıt aracı ve sahibini kaydeder (FR-04). Geçersiz alan kendi altında hata gösterir. Aynı plaka var olan araç kartına bağlantıyla reddedilir. Kayıttan sonra kabul formu bu araçla açılır (FR-04). Araç kartı aracı, sahibini, son km'yi ve servis geçmişini gösterir (FR-15). Teknisyen aramayı, kayıt formunu ve araç kartını açamaz (ADR-009).

## Alt özellikler

- `arama-plaka`: "34abc123", "34 ABC 123" ve "34 abc 123" aynı aracı bulur. Sonuç "eşleşen: plaka" yazar.
- `arama-sasi`: şasi numarasının son 6 hanesi aracı bulur ("eşleşen: şasi").
- `arama-telefon`: telefon müşterinin bütün araçlarını bulur ("eşleşen: telefon"). Kısmi numarada baştaki 0 numaranın başını gösterir: "0555" 555 ile başlayan numarayı bulur, "01234" "…1234" ile biten numarayı bulmaz.
- `arama-ad`: müşteri adı büyük ve küçük harfe ve Türkçe harfe duyarsız bulunur ("ELİF" ve "ELIF" → "Elif Örnek", "kilic" → "Kılıç", "eşleşen: müşteri adı").
- `arama-klavye`: Ctrl K pencereyi açar. Enter ilk sonucu açar. Esc pencereyi kapatır.
- `arama-bos-sonuc`: sonuç yoksa durum satırı bunu söyler. "Yeni araç olarak kaydet" bağlantısı plaka biçimindeki girdiyle ("35-XYZ-99" gibi tireli de) kayıt formunu açar. Türk plakası biçiminde olmayan, harf ve rakam içeren girdi yabancı plaka olarak önerilir; "Yabancı plaka" işaretli gelir. Form açıkken gelen öneri plaka alanındaki değerin yerine geçer.
- `arama-sinir`: en çok 50 araç listelenir; tam plaka, şasinin son 6 hanesi ve tam telefon eşleşmeleri önce gelir. Daha fazla araç eşleşirse durum satırı "İlk 50 araç gösteriliyor; daha fazla sonuç var." yazar ve aramayı daraltmayı önerir.
- `kayit-yeni-musteri`: plaka, marka, model ve yeni sahip (ad, telefon, tür, iletişim izni) ile kayıt. Kabul formu bu araçla açılır ([arac-kabulu](arac-kabulu.md)).
- `kayit-kayitli-musteri`: sahip, ad ya da telefonla bulunan kayıtlı müşteriden seçilir.
- `kayit-yabanci-plaka`: "Yabancı plaka" işaretlenince Türk plakası biçimi denetlenmez.
- `kayit-tireli-plaka`: aramanın kabul ettiği yazım kayıtta da geçer. "35-XYZ-99" `35XYZ99` olarak kaydedilir; kart "35 XYZ 99" gösterir (BR-04).
- `kayit-alan-hatasi`: geçersiz plaka, şasi ya da telefon alanın altında ve uyarıda hata gösterir. Kayıt yazılmaz. Plakada harf, rakam, boşluk ve tire dışında bir işaret varsa mesaj bunu söyler.
- `kayit-ayni-plaka`: aynı plaka reddedilir. Uyarı "Mevcut araç kartını aç" bağlantısını gösterir.
- `arac-karti`: plaka, araç, sahip, telefon, tür, iletişim izni, şasi, renk ve son km. "Servis geçmişi" ve "Ertelenen işler" ayrı bölümdür. "Kabul başlat" bağlantısı kabul formunu açar. Aracın açık iş emri varsa onun yerine "Açık iş emrini aç" görünür. Servis geçmişindeki iş emri numarası iş emri sayfasını açar ([arac-kabulu](arac-kabulu.md)).
- `danisman-erisimi`: danışman yönetici gibi arar, kayıt formunu ve araç kartını açar. "Ayarlar" bağlantısını görmez.
- `teknisyen-yetkisiz`: teknisyen arama düğmesini ve "Yeni araç kaydı" bağlantısını görmez; Ctrl K pencere açmaz. `/araclar/yeni` formu göstermez; "Araç kaydını yalnız danışman ve servis sahibi açabilir." yazar. `/araclar/<kimlik>` "Bu işlem için yetkiniz yok." yazar.

## Kullanıcı nasıl ulaşır

- Herhangi bir personel sayfasında Ctrl K tuşlarına bas.
- Üst çubukta "Plaka, şasi, telefon veya müşteri ara" düğmesini seç.
- Üst çubukta "Yeni kabul" düğmesini seç. Aynı arama penceresi açılır; kabul araç kartından başlar.
- Ana sayfada "Araç ara" düğmesini seç.
- Ana sayfada "Yeni araç kaydı" bağlantısını seç. Adres: `/araclar/yeni`.
- Arama penceresinde "Yeni araç olarak kaydet" bağlantısını seç. Adres: `/araclar/yeni?plaka=<plaka>`; yabancı plakada `&yabanci=1` eklenir.
- Arama sonucunu seç ya da aynı plaka uyarısında "Mevcut araç kartını aç" bağlantısını seç. Adres: `/araclar/<kimlik>`.

## Sürücüyle sürme

Ön koşullar:

- `npm run build` ön yüzü derledi.
- `npm run driver -- launch` yeni bir çalıştırma açtı. `doctor` 6 denetimin hepsinde `"ok": true` verdi.
- Veritabanı boştur. Araç ve müşteri yoktur.
- Git Bash'te `MSYS_NO_PATHCONV=1` ayarlıdır.

Her komut `npm run driver -- ` önekiyle çalışır. Önek aşağıda yazılmadı.

- **Giriş.** Komutlar: `manager --username yonetici --full-name "Deneme Yönetici" --password deneme-parola-2026`, `open /giris`, `fill --label "Kullanıcı adı" --value yonetici`, `fill --label Parola --value deneme-parola-2026`, `click --role button --name "Giriş yap"`, `wait-for --role button --name "Araç ara"`. `url` alanı `/` ile biter.
- **Ana sayfa kanıtı.** Komutlar: `snapshot --out ana-sayfa.aria.yml`, `screenshot --out ana-sayfa.png`. ARIA çıktısı `button "Plaka, şasi, telefon veya müşteri ara"`, `button "Yeni kabul"`, `heading "Atölye panosu"`, `button "Araç ara"` ve `link "Yeni araç kaydı"` satırlarını içerir. `click --role button --name "Yeni kabul"` ve `wait-for --role dialog --name "Genel arama"` arama penceresini açar; `press --key Escape` kapatır.
- **Boş sonuç.** Komutlar: `press --key Control+K`, `wait-for --role dialog --name "Genel arama"`, `fill --label "Araç ara" --value "34 abc 123"`, `text --role status`. `texts` alanı `["“34 abc 123” için kayıtlı araç yok. Yeni araç olarak kaydedebilirsiniz."]` verir. Kanıt: `snapshot --out arama-sonuc-yok.aria.yml`, `screenshot --out arama-sonuc-yok.png`.
- **Arama erişilebilirliği.** Pencere açıkken komutlar: `audit --width 1280 --out arama-audit-1280.json` ve `audit --width 360 --out arama-audit-360.json`. İkisi de `"violations": []` ve `"overflow": false` verir.
- **Plaka dolu kayıt formu.** Komutlar: `click --role link --name "Yeni araç olarak kaydet"`, `wait-for --role heading --name "Yeni araç kaydı"`, `snapshot --out kayit-bos.aria.yml`. `url` alanı `/araclar/yeni?plaka=34+ABC+123` ile biter. ARIA çıktısı `textbox "Plaka": 34 ABC 123` satırını içerir. `audit` 1280 ve 360 px'te ihlal ve taşma vermez.
- **Şasi hatası.** Komutlar: `fill --label Marka --value Fiat`, `fill --label Model --value Egea`, `fill --label "Şasi numarası (isteğe bağlı)" --value VF1RFB00I56123456`, `fill --label "Model yılı (isteğe bağlı)" --value 2019`, `fill --label "Renk (isteğe bağlı)" --value Beyaz`, `fill --label "Ad soyad" --value "Elif Örnek"`, `fill --label Telefon --value "0555 000 00 01"`, `click --role button --name Kaydet`, `text --role alert`. `texts` alanı `["Şasi numarası 17 karakter olmalı; I, O ve Q harflerini içermez."]` verir. `snapshot` çıktısında `textbox "Şasi numarası (isteğe bağlı)" [invalid]` ve altında aynı mesaj vardır.
- **Kayıt.** Formu yeniden aç ve doldur: `open "/araclar/yeni?plaka=34+ABC+123"`, yukarıdaki `fill` komutları; şasi `vf1rfb00x56123456`, telefon `"(0555) 000-00-01"`. Sonra `click --role checkbox --name "İletişim izni var"`, `click --role button --name Kaydet`, `wait-for --role heading --name "Araç kabulü"`. `url` alanı `/araclar/1/kabul` ile biter: kabul formu bu araçla açıldı (FR-04). Sonra `open /araclar/1`, `wait-for --role heading --name "Fiat Egea 2019"`.
- **Araç kartı kanıtı.** Komutlar: `snapshot --out arac-karti.aria.yml`, `screenshot --out arac-karti.png`, `audit --width 1280 --out kart-audit-1280.json`, `audit --width 360 --out kart-audit-360.json`. ARIA çıktısı `TR 34 ABC 123`, `link "Kabul başlat"`, Son km "Kayıt yok", Sonraki bakım "Girilmedi", Sahibi "Elif Örnek", Telefon "0555 000 00 01", Şasi numarası "VF1RFB00X56123456", "Bu aracın servis kaydı yok." ve "Ertelenen iş yok." satırlarını içerir. İki `audit` ihlal ve taşma vermez.
- **Kaydın veritabanı okuması.** Komut: `db --sql "SELECT v.plate_normalized, v.vin, v.model_year, c.full_name, c.phone, c.kind, c.contact_consent FROM vehicle v JOIN customer c ON c.id = v.customer_id"`. Tek satır gelir: `34ABC123`, `VF1RFB00X56123456`, `2019`, `Elif Örnek`, `5550000001`, `person`, `1`.
- **Farklı yazımlar.** Her girdi için: `open /`, `press --key Control+K`, `fill --label "Araç ara" --value <girdi>`, `text --role list --name "Arama sonuçları"`. `34abc123` ve `34 abc 123` "eşleşen: plaka", `123456` "eşleşen: şasi", `0555 000 00 01` "eşleşen: telefon", `ELİF` ve `ELIF` "eşleşen: müşteri adı" verir. Her sonuçta `34 ABC 123`, `Fiat Egea 2019` ve `Elif Örnek · 0555 *** ** 01` yazar.
- **Enter.** Sonuç listesi açıkken: `press --key Enter`, `wait-for --role heading --name "Fiat Egea 2019"`. `url` alanı `/araclar/1` ile biter.
- **Aynı plaka.** Komutlar: `open /araclar/yeni`, `fill --label Plaka --value 34abc123`, `fill --label Marka --value Ford`, `fill --label Model --value Focus`, `click --role radio --name "Kayıtlı müşteri"`, `fill --label "Müşteri ara" --value elif`, `click --role radio --name "Elif Örnek · 0555 *** ** 01 · Kişi"`, `click --role button --name Kaydet`, `text --role alert`. `texts` alanı "34 ABC 123 plakası zaten kayıtlı." ve "Mevcut araç kartını aç" verir. `click --role link --name "Mevcut araç kartını aç"` `/araclar/1` adresini açar.
- **Yabancı plaka ve kayıtlı müşteri.** Komutlar: `open /araclar/yeni`, `fill --label Plaka --value "B AB 1234"`, `click --role checkbox --name "Yabancı plaka"`, marka ve model, `click --role radio --name "Kayıtlı müşteri"`, `fill --label "Müşteri ara" --value "0555 000 00 01"`, müşteri radyosu, `click --role button --name Kaydet`, `wait-for --role heading --name "Araç kabulü"`. `url` alanı `/araclar/2/kabul` ile biter. `open /araclar/2`: kartta plaka `BAB1234`, şasi ve renk "Girilmedi" yazar.
- **İkinci aracın veritabanı okuması.** Komutlar: `db --sql "SELECT id, plate_normalized, plate_foreign, customer_id FROM vehicle ORDER BY id"` ve `db --sql "SELECT count(*) AS customers FROM customer"`. 2 araç gelir: ikincisi `BAB1234`, `plate_foreign` 1, `customer_id` 1. Müşteri sayısı 1'dir.
- **Telefonla bütün araçlar.** Komutlar: `open /`, `click --role button --name "Araç ara"`, `fill --label "Araç ara" --value 5550000001`, `text --role status`, `text --role list --name "Arama sonuçları"`. Durum "2 araç bulundu." yazar. Liste `34 ABC 123` ve `BAB1234` araçlarını "eşleşen: telefon" ile verir.
- **Esc.** Komutlar: `press --key Control+K`, `wait-for --role dialog --name "Genel arama"`, `press --key Escape`, `text --role dialog --timeout 2000`. Son komut zaman aşımıyla kalır: pencere kapanmıştır.
- **Plaka ve telefon hatası.** Komutlar: `open /araclar/yeni`, `fill --label Plaka --value "82 ABC 123"`, marka ve model, `fill --label "Ad soyad" --value "Ali Deneme"`, `fill --label Telefon --value 4550000002`, `click --role button --name Kaydet`, `text --role alert`. Mesaj "Plaka biçimi geçersiz: il kodu (01–81), 1–3 harf, 2–4 rakam olmalıdır." olur ve `textbox "Plaka" [invalid]` görünür. Plakayı `06 DEF 456` yap ve yeniden kaydet. Mesaj "Telefon 5 ile başlayan 10 haneli bir numara olmalıdır." olur ve `textbox "Telefon" [invalid]` görünür. `db --sql "SELECT count(*) AS vehicles FROM vehicle"` 2 verir: hatalı kayıt yazılmadı.
- **Ayraç hatası ve tireli plaka.** Önceki adımın formu açıkken komutlar: `fill --label Plaka --value "34.DEF.456"`, `fill --label Telefon --value "0555 000 00 02"`, `click --role button --name Kaydet`, `text --role alert`, `snapshot --out kayit-ayrac-hatasi.aria.yml`. Mesaj "Plaka yalnız Latin harf (A–Z), rakam, boşluk ve tire içerir." olur ve `textbox "Plaka" [invalid]` görünür. Sonra `fill --label Plaka --value "35-XYZ-99"`, `click --role button --name Kaydet`, `wait-for --role heading --name "Araç kabulü"`. `url` alanı `/araclar/3/kabul` ile biter. `snapshot` çıktısında `TR 35 XYZ 99` vardır. `db --sql "SELECT id, plate_normalized, plate_foreign FROM vehicle ORDER BY id"` 3 satır verir; üçüncüsü `35XYZ99`, `plate_foreign` 0.
- **Danışman ve teknisyen hesabı.** Komutlar: `open /ayarlar`, `click --role tab --name Personel`, `wait-for --role rowheader --name "Deneme Yönetici yonetici"`. Her hesap için: `click --role button --name "Personel ekle"`, `wait-for --role dialog --name "Personel ekle"`, `fill --label "Ad soyad" --value <ad>`, `fill --label "Kullanıcı adı" --value <kullanıcı adı>`, `click --role radio --name <rol>`, `fill --label "Geçici parola" --value gecici-parola-2026`, `click --role button --name "Personeli ekle"`, `wait-for --role rowheader --name "<ad> <kullanıcı adı>"`. Hesaplar: "Deneme Danışman", `danisman`, Danışman; "Deneme Teknisyen", `teknisyen`, Teknisyen. `db --sql "SELECT username, role FROM staff ORDER BY id"` `manager`, `advisor` ve `technician` satırlarını verir. Sonra `click --role button --name "Hesap: Deneme Yönetici, DY"`, `click --role button --name "Çıkış yap"`, `wait-for --role button --name "Giriş yap"`.
- **İlk giriş ve parola.** Her hesap için: `fill --label "Kullanıcı adı" --value <kullanıcı adı>`, `fill --label Parola --value gecici-parola-2026`, `click --role button --name "Giriş yap"`, `wait-for --role heading --name "Yeni parola belirleyin"`, `fill --label "Geçici parola" --value gecici-parola-2026`, `fill --label "Yeni parola" --value kalici-parola-2026`, `fill --label "Yeni parola (tekrar)" --value kalici-parola-2026`, `click --role button --name "Parolayı kaydet ve devam et"`. Sonra danışman için `wait-for --role button --name "Hesap: Deneme Danışman, DD"`, teknisyen için `wait-for --role button --name Profil` çalıştır. Önce `danisman` ile gir.
- **Danışman.** Komutlar: `text --role banner`, `text --role link`. Üst çubuk `["Atölye panosu\n\nPlaka, şasi, telefon veya müşteri ara\nCtrl K\nYeni kabul\nDD"]`, bağlantılar `["ServisFlow", "Atölye panosu", "Yeni araç kaydı"]` verir. Sonra `press --key Control+K`, `wait-for --role dialog --name "Genel arama"`, `fill --label "Araç ara" --value "35-xyz-99"`, `text --role list --name "Arama sonuçları"`, `press --key Enter`, `wait-for --role heading --name "Renault Clio"`. Liste `35 XYZ 99`, `Renault Clio` ve `Ali Deneme · 0555 *** ** 02 · eşleşen: plaka` verir. Kanıt: `snapshot --out arac-karti-danisman.aria.yml`, `screenshot --out arac-karti-danisman.png`, `audit` 1280 ve 360 px'te ihlal ve taşma vermez. Sonra `click --role link --name ServisFlow`, `click --role link --name "Yeni araç kaydı"`, `wait-for --role heading --name "Yeni araç kaydı"`, `text --role button`; düğmeler `["Plaka, şasi, telefon veya müşteri ara\nCtrl K", "Yeni kabul", "DD", "Kaydet"]` verir. Sonra `click --role button --name "Hesap: Deneme Danışman, DD"`, `click --role button --name "Çıkış yap"`, `wait-for --role button --name "Giriş yap"`.
- **Teknisyen.** `teknisyen` ile "İlk giriş ve parola" adımını sür. Komutlar: `text --role banner`, `text --role link`, `text --role button`. Başlık `["İşlerim"]`, bağlantılar `["İşlerim"]`, düğmeler `["Profil"]` verir. `press --key Control+K`, `text --role dialog --timeout 2000`: son komut zaman aşımıyla kalır; pencere açılmaz.
- **Teknisyen formu açamaz.** Komutlar: `open /araclar/yeni`, `text --role alert`, `snapshot --out yeni-arac-teknisyen.aria.yml`, `screenshot --out yeni-arac-teknisyen.png`, `audit --width 1280 --out yeni-arac-teknisyen-audit-1280.json`, `audit --width 360 --out yeni-arac-teknisyen-audit-360.json`. Mesaj "Araç kaydını yalnız danışman ve servis sahibi açabilir." olur. ARIA çıktısında `heading "Yeni araç kaydı"` ve uyarı vardır; `textbox "Plaka"` ve `button "Kaydet"` yoktur. Audit ihlal ve taşma vermez.
- **Teknisyen kartı açamaz.** Komutlar: `open /araclar/1`, `text --role alert`. Mesaj "Bu işlem için yetkiniz yok." olur. Sonra `click --role button --name Profil`, `click --role button --name "Çıkış yap"`.
- **Temizlik.** Komut: `stop`. `files` alanı kanıt dosyalarını listeler.

### Araç kartı ekleri (UC-02 eki, 10.12.2026)

Alt özellikler:

- `kart-dugmeleri`: başlıkta "Kabul başlat" (ya da "Açık iş emrini aç"), `link "Randevu"` (`/randevular`) ve `link "Mesaj"` (`https://wa.me/90<telefon>`).
- `kart-sekmeleri`: `tablist "Araç geçmişi"`: Servis geçmişi (iş emirleri), Plaka geçmişi (`list "Plaka geçmişi"`: plaka ve "<başlangıç> → <bitiş>" ya da "→ bugün"), Sahiplik (`table "Sahiplik geçmişi"`), Km geçmişi (`table "Km geçmişi"`: tarih, km, Kabul ya da Teslim, iş emri).
- `plaka-degistir`: Plaka geçmişi sekmesinde `form "Plakayı değiştir"`: "Yeni plaka", "Yabancı plaka", `button "Plakayı değiştir"`; eski plaka geçmişte kalır; kayıtlı plaka "<plaka> plakası zaten kayıtlı." alır (BR-04).
- `sahip-degistir`: Sahiplik sekmesinde `form "Sahibi değiştir"`: `radiogroup "Yeni sahip"` (Kayıtlı müşteri: müşteri arama; Yeni müşteri: ad, telefon, tür, iletişim izni) ve `button "Sahibi değiştir"`.
- `yeni-teklife-ekle`: "Ertelenen işler"de her kalemde `button "Yeni teklife ekle"`; açık iş emri yoksa kapalı ve "Yeni teklife eklemek için önce kabul açın."; basılınca kalem açık iş emrine önerildi kopyalanır ve iş emri açılır.

Sürüş (`demo_data` ve danışmanın dört aracı; Toyota 06 KLM 913 teslim edilmiş; masaüstü 1440 × 1000): `murat` ile Toyota'nın kartı: "Randevu" ve "Mesaj". Km geçmişi: "84.300 km Teslim 2026-0001 | 84.260 km Kabul 2026-0001". Plaka geçmişi, "06 TRK 245", "Plakayı değiştir": "06 TRK 245 … → bugün | 06 KLM 913 … → …"; başlıkta yeni plaka. "16 TNS 554": "16 TNS 554 plakası zaten kayıtlı.". Sahiplik, "Yeni müşteri", "Deniz Yeni", "0532 111 22 33", "Sahibi değiştir": "Deniz Yeni … → bugün | Aylin Er … → …". Erişilemedi: "Yeni teklife ekle" (demo verisinde ertelenen kalemli ve açık iş emirli araç yok); `VehicleHistory.test.tsx` ve `tests/test_vehicle_history.py` kapsar.

## Tuzaklar

- Arama 250 ms bekledikten sonra istek atar. `fill` sonrası sonucu `text` ile oku; `text` öğe görünene kadar bekler. Durum satırı arama sürerken "Aranıyor…" yazar.
- Arama penceresi açıkken sürücü pencerenin dışındaki öğeleri de bulur. Bu yüzden penceredeki bağlantının adı "Yeni araç olarak kaydet", ana sayfadakinin adı "Yeni araç kaydı"dır. Adları karıştırma.
- Arama en az 2 karakter ister. Telefonla arama en az 4 rakam, şasiyle arama en az 6 karakter ister.
- Müşteri adı karşılaştırılırken Türkçe harfler Latin karşılığına çevrilir: I, İ, ı ve i aynı harftir; ş s, ğ g, ü u, ö o, ç c olur. "ELIF" de "ELİF" de "Elif" ile eşleşir.
- Telefon kuralı yalnız boşluk, tire, parantez ve baştaki 0'ı temizler. "+90" ile başlayan numara reddedilir (BR-06). Aramada baştaki 0 yalnız tam numarada atılır.
- Sunucu bir seferde yalnız ilk hatalı alanı bildirir. Birden çok alan hatalıysa her düzeltmeden sonra yeniden kaydet.
- Kayıttan sonra ekran araç kartı değil kabul formudur. Kartı sürmek için `open /araclar/<kimlik>` kullan.
- "Çıkış yap" yönetici ve danışmanda hesap menüsündedir. Önce "Hesap: <ad>, <baş harfler>" düğmesini seç. Teknisyende önce "Profil" düğmesini seç. Menü kapalıyken `click` "Çıkış yap"ı bulamaz.
- Danışmanın üst çubuğunda ad ve rol yazmaz; hesap düğmesi yalnız baş harfleri ("DD") gösterir. Ayarlar ekranında "Ana sayfa" bağlantısı yoktur; yan menüyü kullan.
- Erişilemedi: 10.000 araçlık veride arama süresi (NFR-11). Neden: sürücü veri yükleyemez. Zamanlı test `tests/test_search_performance.py` bunu ölçer.

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 05.12.2026 | İlk sürüm: 12 alt özellik, giriş yolları ve boş veritabanından baştan sona sürme adımları; erişilemeyen 4 yol |
| v0.2 | 05.12.2026 | Doğrulama bulguları: ad araması Türkçe harfsiz yazımı da bulur; kısmi telefonda baştaki 0 numaranın başıdır; tireli ve yabancı plaka önerisi; `arama-sinir` alt özelliği (tam eşleşmeler önce, kesilen sonuç bildirilir) |
| v0.3 | 05.12.2026 | Doğrulama bulguları: kayıt tireli plakayı kabul eder (`kayit-tireli-plaka`), plaka mesajı gerçek sorunu söyler; teknisyen kayıt formunu açamaz. Danışman ve teknisyen hesabı UC-01'in personel ekranıyla açılıp sürüldü (`danisman-erisimi`, `teknisyen-yetkisiz`); bu "erişilemedi" satırı kaldırıldı |
| v0.4 | 05.12.2026 | UC-03: kayıttan sonra kabul formu açılır (FR-04); kartta "Kabul başlat" bağlantısı, açık iş emri bağlantısı, son km ve iş emri numarası bağlantısı. Sürme adımlarında kayıttan sonraki başlık "Araç kabulü" oldu; iki "erişilemedi" satırı kaldırıldı |
| v0.5 | 06.12.2026 | Tasarım PR'ı: personel sayfaları tasarım sistemi kabuklarına taşındı. Ana sayfa kanıtı (`heading "Atölye panosu"`, `button "Yeni kabul"`), danışman ve teknisyenin üst çubuk, bağlantı ve düğme listeleri ve çıkış komutları çalışan uygulamada yeniden sürüldü; "Yeni kabul" giriş yolu ve 2 tuzak satırı güncellendi |
| v0.6 | 07.12.2026 | UC-01 Figma PR'ı: danışman ve teknisyen hesabı "Personel" sekmesindeki "Personel ekle" penceresiyle açılır; ilk girişte "Yeni parola belirleyin" ekranı, "Geçici parola" alanı ve "Parolayı kaydet ve devam et" düğmesi kullanılır |
| v0.7 | 07.12.2026 | Rol etiketi "Servis sahibi": teknisyene kapalı kayıt formunun mesajı "Araç kaydını yalnız danışman ve servis sahibi açabilir." oldu |
| v0.8 | 07.12.2026 | UC-07 PR'ı: kartta "Sonraki bakım" (son teslimin fişinden; yoksa "Girilmedi"). Ertelenen kalem satırları ve teslimden sonraki son km [teslim-ve-kapanis](teslim-ve-kapanis.md)'te sürüldü |
| v0.9 | 10.12.2026 | UC-02 eki: araç kartı ekleri ve sürüşü çalışan uygulamadan (Chromium) yazıldı; erişilemeyen 1 yol |
