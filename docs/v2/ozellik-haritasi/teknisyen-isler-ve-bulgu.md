# Teknisyen: işlerim ve bulgu kaydı

> **Durum:** v0.3 taslak · 06.12.2026 · alan değişince alanın hatası kalkar; düğme listeleri fotoğraf dosya alanını ve "Kalem öner" düğmelerini sayar · UC-05 PR'ı: işlerim, iş detayı, bulgu, KT-2 hataları, fiyatsız öneri, danışmanın görünümü, teknisyenin geçişleri ve başka teknisyenin işi sürülür; gerçek telefon kamerası ve Onay bekliyor erişilemedi
>
> Teknisyenin ilk ekranı "İşlerim"dir (FR-09). Ekran, teknisyene atanmış ve kapanmamış iş emirlerini söz verilen zamana göre sıralı gösterir. Başka teknisyenin işi listede yoktur ve kimlikle de açılmaz. İş ekranında teknisyen şikâyeti ve kabul fotoğraflarını görür, bulgu ekler ve bulguya kalem önerir (FR-10). Bulgu rengi zorunludur. Sarı ve kırmızı bulguda not ve en az bir fotoğraf zorunludur (BR-13, KT-2). Renk her yerde adıyla ve anlamıyla yazar. Önerilen kalemin fiyatı yoktur ve "Önerildi" başlar. Teknisyen ekranında fiyat, tutar ve KDV yoktur. Öneri danışmanın iş emrinde "fiyatsız" görünür. Teknisyen kendi geçişlerini yapar: "Ek iş yok, işleme al", "Parça bekliyor", "Parça geldi", "İşler bitti" (BR-12). Önerilen kalem varken "Ek iş yok" ve "İşler bitti" reddedilir.

## Alt özellikler

- `islerim`: teknisyenin ilk ekranında `heading "İşlerim"` ve "<n> iş · <m> gecikmede" vardır. `list "İş listesi"` kartları söz verilen zamana göre sıralar. Kartta plaka, araç, `link "İş emri <numara>"`, durum ve "Söz: <tarih saat>" yazar. İş yoksa "Size atanmış açık iş yok." yazar.
- `islerim-baskasi`: başka teknisyene atanmış iş emri listede yoktur. `/islerim/<kimlik>` "Bu işlem için yetkiniz yok." yazar.
- `is-detay`: `/islerim/<kimlik>` başlığı, plakayı, aracı, "Danışman" ve "Söz verilen teslim" alanlarını, "Durumu değiştir", "Bulgular", "Bulgu ekle", "Kabul belgesi" (şikâyet ve fotoğraflar) ve "Durum geçmişi" bölümlerini gösterir. Fiyat, tutar ve KDV yoktur.
- `is-detay-yonlendirme`: teknisyen `/is-emirleri/<kimlik>` adresini açınca ekran `/islerim/<kimlik>` olur.
- `bulgu-renk`: `group "Renk"` içinde `radio "Yeşil · sorun yok"`, `radio "Sarı · yakında"`, `radio "Kırmızı · hemen"` vardır.
- `bulgu-kt2`: kırmızı ya da sarı bulguda not yoksa "Not" alanı geçersiz işaretlenir: "Sarı ve kırmızı bulguda not zorunludur (en fazla 500 karakter)." Fotoğraf yoksa fotoğraf kutusunun altında "Sarı ve kırmızı bulguda en az bir fotoğraf zorunludur." yazar. Kayıt yazılmaz.
- `bulgu-sahte-dosya`: fotoğraf olmayan dosya "Dosya bir JPEG ya da PNG fotoğraf değil." alır.
- `bulgu-kayit`: kaydedilen bulgu `listitem "Bulgu <n>"` olur: renk, not, kaydeden ve zaman, fotoğraflar. Form altında "Bulgu kaydedildi." yazar. Yeşil bulgu not ve fotoğraf olmadan kaydedilir.
- `oneri`: `button "Kalem öner: Bulgu <n>"` formu açar. İşçilikte "Açıklama" ve "Tahmini süre (saat)", parçada "Parça adı", "Miktar" ve "Birim" vardır. Fiyat alanı yoktur. Okunan sayı kaydetmeden önce alanın altında yazar: "Okunan süre: 1,5 saat", "Okunan miktar: 1.500". Belirsiz sayı ("1.5", "0.500") alan hatası alır: "Binlik için nokta (1.000), ondalık için virgül (1,5) kullanın." Kullanıcı alanı değiştirince hata kalkar, alan geçersiz işaretli olmaz ve okunan sayı yeniden yazar. Kayıt alanı yeniden denetler. Kaydedilen öneri bulgunun altında "Önerildi" yazar.
- `oneri-danisman`: danışmanın iş emrinde "Bulgular" bölümü bulguyu ve önerileri gösterir. "Kalem listesi" öneriyi "× fiyatsız" ve "—" ile yazar; "Fiyatı girilmemiş öneri" "<n> kalem" verir. Danışman öneriyi düzenler ya da siler.
- `ek-is-yok-red`: önerilen kalem varken "Ek iş yok, işleme al" uyarı verir: "Önerilen kalem var. Önce onay isteyin ya da öneriyi geri çekin." Durum değişmez.
- `ek-is-yok`: önerilen kalem yoksa iş emri Teşhis'ten İşlemde'ye geçer. Durum düğmeleri "Parça bekliyor" ve "İşler bitti" olur.
- `parca`: "Parça bekliyor" ve "Parça geldi" geçişleri geçmişte teknisyenin adıyla yazar. Parça bekliyor'da "Bulgu ekle" ve "Kalem öner" yoktur.
- `isler-bitti-red`: İşlemde iş emrinde önerilen kalem varken "İşler bitti" aynı uyarıyı verir (UC-05 5b).
- `isler-bitti`: önerilen kalem yoksa iş emri Teslime hazır olur. Durum düğmesi kalmaz. İşlerim kartı "Teslime hazır" yazar.

## Kullanıcı nasıl ulaşır

- Teknisyen olarak giriş yap. "İşlerim" `/` adresindedir.
- İşlerim'de bir kartı seç. Adres: `/islerim/<kimlik>`.
- İş ekranında "İşlerim" bağlantısı listeye döner.
- Danışman bulguyu ve öneriyi iş emri sayfasında görür ([is-emri-ve-pano](is-emri-ve-pano.md)).

## Sürücüyle sürme

Ön koşullar:

- `npm run build` ön yüzü derledi. `npm run driver -- launch` yeni bir çalıştırma açtı. `doctor` 6 denetimin hepsinde `"ok": true` verdi (`schema-version` 5).
- Yönetici açıldı. Servis ayarı kaydedildi: saat ücreti `1500`, KDV `%20`. "Deneme Danışman" (`danisman`), "Deneme Teknisyen" (`teknisyen`) ve "Deneme Teknisyen İki" (`teknisyen2`) hesapları eklendi ve parolalarını değiştirdi ([giris-ve-personel](giris-ve-personel.md)).
- Danışman 3 kabul açtı ([arac-kabulu](arac-kabulu.md)): 2026-0001 `34 ABC 123` (Fiat Egea 2019, şikâyet "Frenlerden ses geliyor."), 2026-0002 `06 DEF 456` (Renault Clio), 2026-0003 `35 GHI 789` (Ford Focus). Atamalar ([is-emri-ve-pano](is-emri-ve-pano.md)): 2026-0001 Deneme Teknisyen'e, Teşhis, söz 5 saat sonra; 2026-0002 Deneme Teknisyen'e, "Teşhis gerekmiyor", söz 2 saat sonra; 2026-0003 Deneme Teknisyen İki'ye.
- Sentetik fotoğraflar bir klasörde: `balata.jpg`, `disk.jpg` ve fotoğraf olmayan `sahte.jpg` (PDF metni, `.jpg` uzantılı).
- Git Bash'te `MSYS_NO_PATHCONV=1` ayarlıdır.

Her komut `npm run driver -- ` önekiyle çalışır. Önek aşağıda yazılmadı.

- **İşlerim.** `teknisyen` ile gir. Komutlar: `wait-for --role heading --name "İşlerim"`, `text --role paragraph`, `text --role list --name "İş listesi"`, `snapshot --out islerim.aria.yml`, `screenshot --out islerim.png`, `audit --width 1280 --out islerim-1280.json`, `audit --width 360 --out islerim-360.json`. Paragraf "2 iş · 0 gecikmede" verir. Liste önce "İş emri 2026-0002" (İşlemde), sonra "İş emri 2026-0001" (Teşhis) verir. 2026-0003 yoktur. İki `audit` ihlal ve taşma vermez.
- **İş detayı.** Komutlar: `click --role link --name "İş emri 2026-0001"`, `wait-for --role heading --name "Bulgu ekle"`, `text --role button`, `text --role definition`, `snapshot --out is-detay.aria.yml`, `audit --width 1280 --out is-detay-1280.json`, `audit --width 360 --out is-detay-360.json`. `text --role button` `["Çıkış yap", "Ek iş yok, işleme al", "", "Bulguyu kaydet"]` verir. Boş öğe fotoğraf dosya alanıdır: ARIA çıktısında `button "Bulgu fotoğrafı"` adını taşır. Alanlar danışmanı, söz verilen zamanı ve kabul belgesini verir; tutar yoktur.
- **Notsuz kırmızı bulgu.** Komutlar: `click --role radio --name "Kırmızı · hemen"`, `click --role button --name "Bulguyu kaydet"`, `wait-for --role textbox --name "Not"`, `snapshot --out bulgu-notsuz.aria.yml`. ARIA çıktısında `textbox "Not" [invalid]` ve "Sarı ve kırmızı bulguda not zorunludur (en fazla 500 karakter)." vardır.
- **Fotoğrafsız kırmızı bulgu.** Komutlar: `fill --label "Not" --value "Ön balatalar 2 mm kaldı, disk çizik."`, `click --role button --name "Bulguyu kaydet"`, `snapshot --out bulgu-fotografsiz.aria.yml`. ARIA çıktısında "Sarı ve kırmızı bulguda en az bir fotoğraf zorunludur." vardır.
- **Fotoğraf olmayan dosya.** Komutlar: `upload --label "Bulgu fotoğrafı" --file <klasör>/sahte.jpg`, `click --role button --name "Bulguyu kaydet"`, `text --role paragraph`. Paragraflarda "Dosya bir JPEG ya da PNG fotoğraf değil." vardır.
- **Kırmızı bulgu.** Komutlar: `click --role button --name "Fotoğrafları kaldır"`, `upload --label "Bulgu fotoğrafı" --file <klasör>/balata.jpg`, `upload --label "Bulgu fotoğrafı" --file <klasör>/disk.jpg`, `click --role button --name "Bulguyu kaydet"`, `wait-for --role status --name ""`, `text --role status`, `text --role listitem --name "Bulgu 1"`. Durum "Bulgu kaydedildi." verir. Bulgu "Kırmızı · hemen", notu ve "Deneme Teknisyen · <zaman>" yazar. `db --sql "SELECT f.color, f.note, s.username, count(p.id) AS foto FROM finding f JOIN staff s ON s.id = f.technician_id LEFT JOIN photo p ON p.finding_id = f.id GROUP BY f.id"`: `urgent`, not, `teknisyen`, `2`.
- **Yeşil bulgu.** Komutlar: `click --role radio --name "Yeşil · sorun yok"`, `click --role button --name "Bulguyu kaydet"`, `wait-for --role listitem --name "Bulgu 2"`, `text --role listitem --name "Bulgu 2"`. Bulgu "Yeşil · sorun yok" yazar; not ve fotoğraf yoktur. `db` ile `note` boştur.
- **İşçilik önerisi.** Komutlar: `click --role button --name "Kalem öner: Bulgu 1"`, `wait-for --role form --name "Kalem öner: Bulgu 1"`, `snapshot --out oneri-formu.aria.yml`, `fill --label "Açıklama" --value "Fren diski ve balata değişimi"`, `fill --label "Tahmini süre (saat)" --value "1.5"`, `click --role button --name "Öneriyi kaydet"`, `snapshot --out oneri-belirsiz-sayi.aria.yml`. ARIA çıktısında fiyat alanı yoktur; `textbox "Tahmini süre (saat)" [invalid]` ve "Binlik için nokta (1.000), ondalık için virgül (1,5) kullanın." vardır. Sonra `fill --label "Tahmini süre (saat)" --value "1,5"`, `snapshot --out oneri-duzeltilen-sayi.aria.yml`. Kaydetmeden önce ARIA çıktısında `textbox "Tahmini süre (saat)": 1,5` geçersiz işaretli değildir ve altında "Okunan süre: 1,5 saat" vardır; eski hata yoktur. Sonra `click --role button --name "Öneriyi kaydet"`, `wait-for --role list --name "Bulgu 1 kalemleri"`.
- **Parça önerisi.** Komutlar: `click --role button --name "Kalem öner: Bulgu 1"`, `click --role radio --name "Parça"`, `fill --label "Parça adı" --value "Ön fren diski"`, `fill --label "Miktar" --value 2`, `fill --label "Birim" --value adet`, `click --role button --name "Öneriyi kaydet"`, `wait-for --role button --name "Kalem öner: Bulgu 1"`, `text --role list --name "Bulgu 1 kalemleri"`, `screenshot --out is-detay-bulgular.png`, `audit --width 1280 --out is-detay-bulgular-1280.json`, `audit --width 360 --out is-detay-bulgular-360.json`. Liste "İşçilik · 1,5 saat", "Parça · 2 adet" ve iki "Önerildi" verir. `db --sql "SELECT finding_id, kind, quantity_x100, unit, unit_price_kurus, vat_rate, approval_status FROM line_item ORDER BY id"`: `1`, `labor`, `150`, `saat`, boş, `20`, `proposed` ve `1`, `part`, `200`, `adet`, boş, `20`, `proposed`. İki `audit` ihlal ve taşma vermez.
- **Önerili "Ek iş yok".** Komutlar: `click --role button --name "Ek iş yok, işleme al"`, `wait-for --role alert --name ""`, `text --role alert`, `db --sql "SELECT status FROM work_order WHERE id = 1"`. Uyarı "Önerilen kalem var. Önce onay isteyin ya da öneriyi geri çekin." verir; durum `diagnosis` kalır.
- **Yönlendirme ve başkasının işi.** Komutlar: `open /is-emirleri/1`, `wait-for --role heading --name "Bulgu ekle"`. Adres `/islerim/1` olur. Sonra `open /islerim/3`, `text --role alert`. Mesaj "Bu işlem için yetkiniz yok." olur.
- **Danışmanın görünümü.** Çıkış yap ve `danisman` ile gir. Komutlar: `open /is-emirleri/1`, `wait-for --role listitem --name "Bulgu 1"`, `text --role listitem --name "Bulgu 1"`, `text --role list --name "Kalem listesi"`, `text --role definition`, `snapshot --out danisman-bulgular.aria.yml`, `audit --width 1280 --out danisman-bulgular-1280.json`, `audit --width 360 --out danisman-bulgular-360.json`. Bulgu iki öneriyi "Önerildi" ile verir. Kalem listesi "İşçilik · 1,5 saat × fiyatsız · KDV %20" ve "—" verir. Tutarlar "0,00 ₺" ve "2 kalem" (fiyatı girilmemiş öneri) verir.
- **Önerileri silme.** Komutlar: `click --role button --name "Sil: Fren diski ve balata değişimi"`, `wait-for --role button --name "Kalemi ekle"`, `click --role button --name "Sil: Ön fren diski"`, `wait-for --role button --name "Kalemi ekle"`, `db --sql "SELECT count(*) AS kalem FROM line_item WHERE work_order_id = 1"`. `kalem` 0'dır.
- **Ek iş yok.** Çıkış yap ve `teknisyen` ile gir. Komutlar: `open /islerim/1`, `click --role button --name "Ek iş yok, işleme al"`, `wait-for --role button --name "İşler bitti"`, `text --role button`. Çıktı `["Çıkış yap", "Parça bekliyor", "İşler bitti", "Kalem öner", "Kalem öner", "", "Bulguyu kaydet"]` verir. 2026-0001'in iki bulgusu vardır; ARIA çıktısında iki "Kalem öner" düğmesinin adı "Kalem öner: Bulgu 1" ve "Kalem öner: Bulgu 2"dir. Boş öğe fotoğraf dosya alanıdır.
- **Parça bekliyor ve geri.** Komutlar: `open /islerim/2`, `wait-for --role button --name "Parça bekliyor"`, `text --role button`, `click --role button --name "Parça bekliyor"`, `wait-for --role button --name "Parça geldi"`, `text --role button`, `click --role button --name "Parça geldi"`, `wait-for --role button --name "İşler bitti"`. İlk çıktı `["Çıkış yap", "Parça bekliyor", "İşler bitti", "", "Bulguyu kaydet"]`, ikinci çıktı `["Çıkış yap", "Parça geldi"]` verir: Parça bekliyor'da "Bulgu ekle" bölümü ve fotoğraf dosya alanı yoktur.
- **Önerili "İşler bitti".** Komutlar: `click --role radio --name "Sarı · yakında"`, `fill --label "Not" --value "Silecek lastikleri sertleşmiş."`, `upload --label "Bulgu fotoğrafı" --file <klasör>/disk.jpg`, `click --role button --name "Bulguyu kaydet"`, `click --role button --name "Kalem öner: Bulgu 1"`, `click --role radio --name "Parça"`, `fill --label "Parça adı" --value "Silecek takımı"`, `fill --label "Miktar" --value 1`, `fill --label "Birim" --value takım`, `click --role button --name "Öneriyi kaydet"`, `wait-for --role list --name "Bulgu 1 kalemleri"`, `click --role button --name "İşler bitti"`, `text --role alert`, `db --sql "SELECT status FROM work_order WHERE id = 2"`. Uyarı "Önerilen kalem var. …" verir; durum `in_progress` kalır.
- **Geçmiş.** Komutlar: `text --role region --name "Durum geçmişi"`, `db --sql "SELECT s.from_status, s.to_status, p.username FROM status_change s LEFT JOIN staff p ON p.id = s.staff_id WHERE s.work_order_id = 2 ORDER BY s.id"`. Geçmiş "İşlemde → Parça bekliyor" ve "Parça bekliyor → İşlemde" satırlarını "Deneme Teknisyen" ile verir; `db` aynı satırları `teknisyen` ile verir.
- **İşler bitti.** Komutlar: `open /islerim/1`, `click --role button --name "İşler bitti"`, `wait-for --role region --name "Durum geçmişi"`, `text --role button`, `db --sql "SELECT status FROM work_order WHERE id = 1"`, `open /`, `text --role list --name "İş listesi"`. Düğme olarak yalnız "Çıkış yap" kalır; durum `ready`'dir; kart "Teslime hazır" yazar.
- **Taşan kimlik.** Komutlar: `open /islerim/99999999999999999999`, `text --role alert`. Mesaj "İstekteki bilgiler eksik ya da hatalı." olur.
- **Temizlik.** Komut: `stop`.

## Tuzaklar

- Fotoğraf kutusu her seçimi listeye ekler. Hatalı dosyadan sonra önce "Fotoğrafları kaldır"ı seç.
- Alan hatası `alert` değil, alanın altındaki paragraftır; `snapshot` ya da `text --role paragraph` ile oku. Genel hata (ör. önerili geçiş) `alert`'tir.
- `text --role button` öğenin görünen metnini verir, erişilebilir adını vermez. Fotoğraf dosya alanı boş öğe, "Kalem öner: Bulgu <n>" düğmesi "Kalem öner" olarak çıkar. Adları `snapshot` ile oku.
- Öneri formu bulgunun altında açılır. Aynı anda tek öneri formu açık olsun; etiketler ("Açıklama", "Miktar") formlar arasında tekrar eder.
- Bölüm görünmüyorsa `text --role region` 10 sn bekler ve `"ok": false` verir. Parça bekliyor'da "Bulgu ekle" için bu beklenen sonuçtur.
- Kayıt zamanları sürücüde sabit değildir; zamanı iki görünümün eşitliğiyle karşılaştır.
- Uygulama kaynak koddan değil kurulu paketten çalışıyorsa yeni yollar 404 verir. Worktree'de sürerken `launch`'tan önce `PYTHONPATH` depodaki `src` klasörünü göstersin.
- Erişilemedi: gerçek telefon kamerası. Neden: sürücü masaüstü Chromium'dur ve `upload` dosya seçer. 360 px düzeni `audit` ile denetlendi. Dosya alanı `capture="environment"` taşır.
- Erişilemedi: Onay bekliyor'da bulgu ve öneri. Neden: onay isteme UC-06'dadır. Servis ve API testleri bulgunun ve önerinin yalnız Teşhis ve İşlemde'de kabul edildiğini gösterir.
- Erişilemedi: teknisyenin fiyat göndermesi. Neden: ekranda fiyat alanı yoktur. API testi fiyat alanlı öneriyi 400 ile reddeder ve teknisyen yanıtlarında fiyat anahtarı olmadığını denetler.

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 06.12.2026 | İlk sürüm: 15 alt özellik, giriş yolları ve sürme adımları çalışan uygulamadan yazıldı; erişilemeyen 3 yol |
| v0.2 | 06.12.2026 | `oneri`: okunan süre ve miktar alanın altında yazar; 0 ile başlayan binlik grubu ("0.500") belirsizdir. Çalışan uygulamada sürüldü |
| v0.3 | 06.12.2026 | `oneri`: alan değişince hata kalkar ve okunan sayı yeniden yazar. "İş detayı", "Ek iş yok" ve "Parça bekliyor ve geri" adımlarının düğme listeleri fotoğraf dosya alanını ve "Kalem öner" düğmelerini sayar; `text` çıktısının görünen metni verdiği Tuzaklar'a eklendi. Çalışan uygulamada sürüldü |
