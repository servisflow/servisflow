# Araç kabulü

> **Durum:** v0.5 taslak · 07.12.2026 · teknisyenin kabul uyarısı "servis sahibi" der · tasarım kabukları: danışmanın çıkışı hesap menüsünde · UC-04 PR'ı: iptalden sonra düşük km gerekçesi sürülür; iş emri sayfasında kabul belgesinin üstünde iş emri bölümleri var; eş zamanlı ikinci kabul erişilemedi
>
> Danışman ve yönetici aracı dijital olarak teslim alır (UC-03, FR-05). Formda giriş km'si, müşterinin şikâyeti, ön, arka, sol ve sağ fotoğrafları, isteğe bağlı hasar fotoğrafları, teslim edenin adı ve kabul beyanı vardır. Km aracın son okumasından düşükse gerekçe alanı açılır (BR-08). Kaydedince sistem teslim zamanını atar, kabul belgesini kilitler ve iş emrini **Açık** durumunda açar. Ekran iş emri sayfasına geçer: numara, durum, kilitli kabul belgesi ve fotoğraflar. Fotoğraflar konum bilgisi olmadan saklanır (NFR-12). Aracın açık iş emri varsa yeni kabul başlatılamaz; ekran açık iş emrine bağlantı verir. Teknisyen kabul açamaz.

## Alt özellikler

- `kabul-kayittan`: hızlı kayıttan sonra kabul formu bu araçla açılır (FR-04).
- `kabul-karttan`: araç kartındaki "Kabul başlat" bağlantısı kabul formunu açar.
- `kabul-form`: araç (plaka, marka, model, sahip), "Giriş km", "Şikâyet", 4 zorunlu fotoğraf kutusu, "Hasar (isteğe bağlı)" kutusu, "Teslim edenin adı" (araç sahibinin adıyla dolu), beyan metni ve "Beyanı okudum, onaylıyorum" kutusu. Km alanının altında son okuma ya da "Bu aracın km kaydı yok." yazar.
- `kabul-fotograf`: kutu dokununca tablette kamerayı açar, masaüstünde dosya seçtirir. Seçilen fotoğraf kutuda önizlenir; durum "Seçildi" ya da "2 fotoğraf seçildi" yazar. "Hasar fotoğraflarını kaldır" hasar seçimini boşaltır.
- `kabul-eksik-aci`: zorunlu açı eksikse istek gitmez. Uyarı eksik açıları yazar: "Zorunlu fotoğraflar eksik: sol, sağ."
- `kabul-dosya-turu`: fotoğraf olmayan dosya (`.jpg` uzantılı da) reddedilir. Hata o açının kutusunda ve uyarıda görünür. Kayıt yazılmaz. Yeni fotoğraf seçilince hata kalkar.
- `kabul-beyan`: beyan işaretlenmeden kaydedilmez: "Teslim eden kabul beyanını onaylamalıdır."
- `kabul-kayit`: kabul, fotoğraflar, km okuması ve Açık iş emri birlikte yazılır. İş emri numarası yıl ve sıradır: `2026-0001`.
- `is-emri-sayfasi`: "İş emri 2026-0001" başlığı, "Açık" durumu, araç, "Müşterinin şikâyeti" kartı; "Geçmiş" sekmesinde "Kabul belgesi" ve "Kilitli" işareti, giriş km'si, teslim eden, teslim zamanı (İstanbul saati), teslim alan ve beyan; "Fotoğraflar" sekmesinde fotoğraflar. Kabul belgesini değiştiren düğme yoktur. Atama, kalemler ve durum aynı sayfadadır ([is-emri-ve-pano](is-emri-ve-pano.md)). "Araç kartı" bağlantısı karta döner.
- `kart-acik-is-emri`: kabulden sonra araç kartında "Kabul başlat" yerine "Açık iş emrini aç" ve "Açık iş emri 2026-0001 varken yeni kabul başlatılamaz." görünür. "Son km" alanı yeni okumayı, "Servis geçmişi" iş emrini gösterir.
- `ikinci-kabul`: açık iş emri olan aracın kabul adresi formu göstermez. Uyarı açık iş emrini adıyla yazar ve "Açık iş emrini aç" bağlantısını verir.
- `dusuk-km`: km son okumadan düşükse "Düşük km gerekçesi" alanı açılır ve gerekçe zorunludur.
- `teknisyen-yetkisiz`: teknisyen kabul formunu açamaz. Kendisine atanmamış iş emrinin sayfası "Bu işlem için yetkiniz yok." yazar.

## Kullanıcı nasıl ulaşır

- Hızlı araç kaydında "Kaydet" düğmesini seç. Adres: `/araclar/<kimlik>/kabul`.
- Araç kartında "Kabul başlat" bağlantısını seç. Adres: `/araclar/<kimlik>/kabul`.
- Kabulden sonra ekran iş emri sayfasına geçer. Adres: `/is-emirleri/<kimlik>`.
- Araç kartında "Açık iş emrini aç" bağlantısını ya da "Servis geçmişi" tablosunda iş emri numarasını seç.
- Açık iş emri olan aracın kabul adresinde "Açık iş emrini aç" bağlantısını seç.

## Sürücüyle sürme

Ön koşullar:

- `npm run build` ön yüzü derledi.
- `npm run driver -- launch` yeni bir çalıştırma açtı. `doctor` 6 denetimin hepsinde `"ok": true` verdi.
- Yönetici açıldı ve "Deneme Danışman" (`danisman`) ile "Deneme Teknisyen" (`teknisyen`) hesapları Ayarlar ekranında eklendi ([arac-bulma-ve-kayit](arac-bulma-ve-kayit.md), "Danışman ve teknisyen hesabı" adımı). Danışman ilk girişte parolasını değiştirdi ve oturum açık.
- Sentetik fotoğraflar bir klasörde: `on.jpg`, `arka.jpg`, `sol.jpg`, `sag.jpg`, `hasar-1.jpg` (EXIF'inde GPS konumu olan JPEG), `hasar-2.png` ve fotoğraf olmayan `sahte.jpg` (içerik `%PDF-1.7 ...`). Aşağıda `<klasör>` bu klasördür.
- Git Bash'te `MSYS_NO_PATHCONV=1` ayarlıdır.

Her komut `npm run driver -- ` önekiyle çalışır. Önek aşağıda yazılmadı.

- **Kayıttan kabule.** Komutlar: `open "/araclar/yeni?plaka=34+ABC+123"`, `fill --label Marka --value Fiat`, `fill --label Model --value Egea`, `fill --label "Model yılı (isteğe bağlı)" --value 2019`, `fill --label "Ad soyad" --value "Elif Örnek"`, `fill --label Telefon --value "0555 000 00 01"`, `click --role button --name Kaydet`, `wait-for --role heading --name "Araç kabulü"`. `url` alanı `/araclar/1/kabul` ile biter.
- **Boş form kanıtı.** Komutlar: `snapshot --out kabul-bos.aria.yml`, `screenshot --out kabul-bos.png`, `audit --width 1280 --out kabul-bos-audit-1280.json`, `audit --width 360 --out kabul-bos-audit-360.json`. ARIA çıktısı `TR 34 ABC 123`, "Fiat Egea 2019", `spinbutton "Giriş km"` ve altında "Bu aracın km kaydı yok.", `textbox "Şikâyet"`, dosya alanları `button "Ön fotoğrafı"`, `button "Arka fotoğrafı"`, `button "Sol fotoğrafı"`, `button "Sağ fotoğrafı"` ve `button "Hasar fotoğrafları"`, `textbox "Teslim edenin adı": Elif Örnek`, `checkbox "Beyanı okudum, onaylıyorum"` ve `button "Kabul et ve iş emri aç"` satırlarını içerir. İki `audit` ihlal ve taşma vermez.
- **Eksik açı.** Komutlar: `fill --label "Giriş km" --value 84260`, `fill --label "Şikâyet" --value "<iki satır şikâyet>"`, `upload --label "Ön fotoğrafı" --file <klasör>/on.jpg`, `upload --label "Arka fotoğrafı" --file <klasör>/arka.jpg`, `click --role checkbox --name "Beyanı okudum, onaylıyorum"`, `click --role button --name "Kabul et ve iş emri aç"`, `text --role alert`. `texts` alanı `["Zorunlu fotoğraflar eksik: sol, sağ."]` verir. `db --sql "SELECT (SELECT count(*) FROM intake) AS intakes, (SELECT count(*) FROM work_order) AS work_orders, (SELECT count(*) FROM photo) AS photos"` üçünde de 0 verir.
- **Fotoğraf olmayan dosya.** Komutlar: `upload --label "Sol fotoğrafı" --file <klasör>/sahte.jpg`, `upload --label "Sağ fotoğrafı" --file <klasör>/sag.jpg`, `click --role button --name "Kabul et ve iş emri aç"`, `wait-for --role alert --name ""`, `text --role alert`, `snapshot --out kabul-sahte-dosya.aria.yml`. Mesaj "Dosya bir JPEG ya da PNG fotoğraf değil." olur. Sol kutusunun durumu aynı mesajdır; diğer üç kutu "Seçildi" yazar. `db` sayımı yine 0 verir.
- **Kabul.** Komutlar: `upload --label "Sol fotoğrafı" --file <klasör>/sol.jpg`, `text --role alert --timeout 2000`. Son komut zaman aşımıyla kalır: yeni fotoğraf seçilince uyarı kalkar ve Sol kutusu "Seçildi" yazar. Sonra `upload --label "Hasar fotoğrafları" --file <klasör>/hasar-1.jpg --file <klasör>/hasar-2.png`, `snapshot --out kabul-dolu.aria.yml`, `click --role button --name "Kabul et ve iş emri aç"`, `wait-for --role heading --name "İş emri 2026-0001"`. `url` alanı `/is-emirleri/1` ile biter. Hasar kutusu kayıttan önce "2 fotoğraf seçildi" yazar.
- **İş emri sayfası kanıtı.** Komutlar: `snapshot --out is-emri.aria.yml`, `screenshot --out is-emri.png`, `click --role tab --name "Fotoğraflar 6"`, `text --role list --name "Kabul fotoğrafları"`, `click --role tab --name "Geçmiş"`, `snapshot --out is-emri-kabul-belgesi.aria.yml`, `audit --width 360 --out is-emri-audit-360.json`, `audit --width 1280 --out is-emri-audit-1280.json`. İlk `snapshot` "Açık" ve şikâyet metnini, son `snapshot` "Kabul belgesi" ve "Kilitli" işaretini içerir. Kabul belgesinde Giriş km "84.260 km", Teslim eden "Elif Örnek", Teslim zamanı (İstanbul saati), Teslim alan "Deneme Danışman", Kabul beyanı "Onaylandı", ve `img "Ön fotoğrafı"` … `img "Hasar 2 fotoğrafı"` satırları Fotoğraflar sekmesinde, iki satırlık şikâyet şikâyet kartındadır. Liste `["Ön\nArka\nSol\nSağ\nHasar 1\nHasar 2"]` verir. İki `audit` ihlal ve taşma vermez.
- **Veritabanından ikinci görünüm.** Komutlar ve sonuçlar:
  - `db --sql "SELECT vehicle_id, received_by_id, plate_snapshot, km_in, km_reason, complaint, handed_over_by, declaration_accepted, handed_over_at FROM intake"`: 1 satır; `34ABC123`, `84260`, `km_reason` boş, `handed_over_by` "Elif Örnek", beyan 1, `handed_over_at` kaydın UTC zamanı.
  - `db --sql "SELECT number, intake_id, vehicle_id, advisor_id, status, opened_at, closed_at FROM work_order"`: `2026-0001`, `open`, `opened_at` teslim zamanıyla aynı, `closed_at` boş.
  - `db --sql "SELECT angle, size_bytes, hex(substr(data, 1, 2)) AS soi, instr(data, X'45786966') AS exif_at FROM photo ORDER BY id"`: 6 satır (`front`, `rear`, `left`, `right`, `damage`, `damage`); her satırda `soi` `FFD8` (JPEG, PNG de JPEG olur) ve `exif_at` 0 (EXIF ve konum yok).
  - `db --sql "SELECT vehicle_id, work_order_id, km, source FROM odometer_reading"`: `1`, `1`, `84260`, `intake`.
  - `db --sql "SELECT work_order_id, from_status, to_status, staff_id FROM status_change"`: `1`, boş, `open`, danışmanın kimliği.
- **Kartta açık iş emri.** Komutlar: `open /araclar/1`, `wait-for --role link --name "Açık iş emrini aç"`, `text --role table`, `snapshot --out arac-karti-acik-is-emri.aria.yml`, `audit` 360 ve 1280 px. Tablo `05.12.2026`, `2026-0001`, `84.260 km`, şikâyet ve "Açık" verir. ARIA çıktısında `link "Kabul başlat"` yoktur; "Açık iş emri 2026-0001 varken yeni kabul başlatılamaz." ve Son km "84.260 km (<tarih>)" vardır. `click --role link --name "2026-0001"` iş emri sayfasını açar.
- **İkinci kabul.** Komutlar: `open /araclar/1/kabul`, `text --role alert`. Mesaj "Bu aracın açık iş emri var (2026-0001). Açık iş emri teslim edilmeden ya da iptal edilmeden yeni kabul başlatılamaz." ve "Açık iş emrini aç" olur. Form yoktur. `click --role link --name "Açık iş emrini aç"` `/is-emirleri/1` adresini açar.
- **Fotoğraf adresi.** Komutlar: `open /api/photos/1`, `screenshot --out foto-1.png`. Görüntü ön fotoğraftır.
- **Karttan kabul ve beyan.** Komutlar: `open "/araclar/yeni?plaka=06+DEF+456"`, marka `Renault`, model `Clio`, sahip "Ali Deneme", telefon `0555 000 00 02`, `click --role button --name Kaydet`, `wait-for --role heading --name "Araç kabulü"`. Sonra `open /araclar/2`, `click --role link --name "Kabul başlat"`, `wait-for --role heading --name "Araç kabulü"`. `fill --label "Giriş km" --value 0`, `fill --label "Şikâyet" --value "Periyodik bakım."`, 4 zorunlu `upload`, `fill --label "Teslim edenin adı" --value "Veli Deneme"`, `click --role button --name "Kabul et ve iş emri aç"`, `wait-for --role alert --name ""`, `text --role alert`. Mesaj "Teslim eden kabul beyanını onaylamalıdır." olur. Sonra `click --role checkbox --name "Beyanı okudum, onaylıyorum"`, yeniden kaydet, `wait-for --role heading --name "İş emri 2026-0002"`. `db --sql "SELECT w.number, w.vehicle_id, i.km_in, i.handed_over_by FROM work_order w JOIN intake i ON i.id = w.intake_id ORDER BY w.id"` ikinci satırda `2026-0002`, `2`, `0`, "Veli Deneme" verir.
- **Teknisyen.** `click --role button --name "Hesap: Deneme Danışman, DD"`, `click --role button --name "Çıkış yap"`. `teknisyen` ile gir ve geçici parolayı değiştir. Komutlar: `open /araclar/1/kabul`, `text --role alert`; mesaj "Araç kabulünü yalnız danışman ve servis sahibi yapabilir." olur. `open /is-emirleri/1`, `text --role alert`; mesaj "Bu işlem için yetkiniz yok." olur.
- **Düşük km.** Önce aracın açık iş emrini gerekçeyle iptal et ([is-emri-ve-pano](is-emri-ve-pano.md), "İptal" adımı; araç 120.000 km ile kabul edildi). Danışmanla: `open /araclar/<kimlik>/kabul`, `fill --label "Giriş km" --value 119000`, şikâyet, 4 zorunlu `upload`, beyan, `click --role button --name "Kabul et ve iş emri aç"`, `wait-for --role textbox --name "Düşük km gerekçesi"`, `text --role alert`. Mesaj "Giriş km'si son okumadan (120.000 km) düşük. Gerekçeyi yazın (en fazla 200 karakter), örneğin gösterge değişimi." olur. Sonra `fill --label "Düşük km gerekçesi" --value "Gösterge değişti."`, yeniden kaydet, `wait-for --role heading --name "İş emri <sonraki numara>"`. `click --role tab --name "Geçmiş"` sonrası kabul belgesinde "Düşük km gerekçesi" "Gösterge değişti." yazar. `db --sql "SELECT km_in, km_reason FROM intake WHERE vehicle_id = <kimlik> ORDER BY id"` `120000`, boş ve `119000`, "Gösterge değişti." verir.
- **Temizlik.** Komut: `stop`. `files` alanı kanıt dosyalarını listeler.

## Tuzaklar

- Fotoğraf alanları görünmez ve kutunun içindedir. `click` ile değil, `upload --label "<açı> fotoğrafı" --file <yol>` ile doldur. Birden çok hasar fotoğrafı için `--file` seçeneğini tekrarla.
- `upload` aynı alanı yeniden doldurunca önceki seçimin yerine geçer. Hasar fotoğrafları da yeniden seçilince eklenmez, değişir.
- Eksik açı denetimi istek göndermeden önce ekranda yapılır. Bu yüzden veritabanında ve sunucu günlüğünde iz yoktur; sunucu kuralı ayrıca servis ve API testlerinde denetlenir.
- Sunucu bir seferde yalnız ilk hatalı alanı bildirir. Sıra: km, şikâyet, açılar, teslim eden, beyan, fotoğrafların içeriği.
- "Çıkış yap" hesap menüsündedir. Önce "Hesap: <ad>, <baş harfler>" düğmesini seç.
- `click` sonucu beklemez. Hatalı kayıttan sonra `wait-for --role alert --name ""` ile uyarıyı bekle.
- Teslim zamanı veritabanında UTC'dir; ekran İstanbul saatini gösterir. Sürücüde saat sabit değildir; zamanı değerle değil iki görünümün eşitliğiyle karşılaştır.
- `audit` görünüm genişliğini değiştirir. Ekran görüntüsünü `audit`'ten önce al ya da son `audit`'i 1280 px ile çalıştır.
- Erişilemedi: aynı araca eş zamanlı iki kabul. Neden: sürücü tek sekme sürer. Veritabanındaki kısmi tekil dizin ikinci yazmayı durdurur; servis testi iki oturumla bunu gösterir ve ekran 409 yanıtında açık iş emrine bağlantı verir (bileşen testi).
- Erişilemedi: gerçek tablette kamera. Neden: sürücü masaüstü Chromium'dur. Dosya alanı `capture="environment"` ve `accept="image/jpeg,image/png"` taşır (bileşen testi); 360 px `audit` taşma vermez.
- Erişilemedi: 10 MB'tan büyük fotoğraf. Neden: sürücü kanıt klasörüne büyük dosya yazmaz. API testi sınırın 1 bayt fazlasını 400 ve alan adıyla reddeder.

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 05.12.2026 | İlk sürüm: 13 alt özellik, giriş yolları ve boş veritabanından sürme adımları; erişilemeyen 4 yol |
| v0.2 | 05.12.2026 | UC-04'ün iptaliyle `dusuk-km` sürüldü ve "erişilemedi" satırı kaldırıldı; iş emri sayfasında birden çok liste olduğu için fotoğraf listesi adıyla okunur |
| v0.3 | 06.12.2026 | Tasarım PR'ı: personel sayfaları tasarım sistemi kabuklarına taşındı. "Teknisyen" adımında danışman hesap menüsünden çıkar; çalışan uygulamada sürüldü. Tuzaklar'a hesap menüsü satırı eklendi |
| v0.4 | 07.12.2026 | Rol etiketi "Servis sahibi": teknisyenin kabul uyarısı "Araç kabulünü yalnız danışman ve servis sahibi yapabilir." oldu |
| v0.5 | 07.12.2026 | Ekran tasarımı PR'ı: iş emri sayfasında kabul belgesi "Geçmiş" sekmesine, fotoğraflar "Fotoğraflar" sekmesine, şikâyet ayrı karta geçti; `is-emri-sayfasi` ile "İş emri sayfası kanıtı" ve "Düşük km" adımları buna göre yazıldı. Çalışan uygulamada sürülmedi: yalnız sekme tıklaması eklendi, metinler bileşen testleriyle denetlendi |
