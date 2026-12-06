# İş emri ve atölye panosu

> **Durum:** v0.4 taslak · 06.12.2026 · tasarım kabukları: danışmanın çıkışı hesap menüsünde; teknisyenin düğme listesi alt menünün "Profil" düğmesiyle biter · UC-05 PR'ı: teknisyen iş ekranına gider, danışman bulguları görür; teknisyenin düğme listesi fotoğraf dosya alanını sayar. UC-04 PR'ı: pano, gecikme, atama, plan, kalemler, tutarlar, önerilen kalemi düzenleme ve silme, parça bekleme, iptal ve teknisyen görünümü sürülür; onaylı kalemi değiştirme denemesi ve eş zamanlı iki sekme erişilemedi
>
> Yönetici ve danışman girişten sonra atölye panosunu görür (FR-01, FR-08). Pano kapanmamış iş emirlerini altı durum kolonunda gösterir. Kartta plaka, araç, iş emri numarası, teknisyen ve söz verilen saat yazar. Söz verilen zaman geçince kart kırmızı kenarla ve "gecikti" metniyle yazılır (BR-15, NFR-10). Teslim edilen ve iptal edilen iş emri panoda yoktur. İş emri sayfasında danışman teknisyen atar ve söz verilen zamanı girer; iş emri Teşhis'e, "teşhis gerekmiyor" seçilirse İşlemde'ye geçer (BR-12). Danışman işçilik ve parça kalemi ekler. Açık iş emrine eklenen kalem onaylıdır (yüz yüze); sonra eklenen kalem önerildi başlar (BR-09). Yalnız önerilen kalem düzenlenir ve silinir (BR-10, BR-16). Ekran kalem tutarını, onaylı matrahı, KDV'yi ve iş emri toplamını gösterir; önerilen tutar toplama girmez (BR-03). Durum düğmeleri yalnız personelin yapabildiği geçişleri gösterir. Her geçiş zamanı ve yapanıyla "Durum geçmişi"nde görünür (FR-07).

## Alt özellikler

- `pano-ilk-ekran`: yönetici ve danışmanın ilk ekranı "Atölye panosu"dur. Kolonlar: Açık, Teşhis, Onay bekliyor, İşlemde, Parça bekliyor, Teslime hazır. Boş kolon "İş yok" yazar. Başlığın yanında "<n> açık iş · <m> gecikmede" yazar.
- `pano-kart`: kartta plaka, araç, `link "İş emri <numara>"`, teknisyen ya da "Teknisyen atanmadı", "Söz: <tarih saat>" ya da "Söz verilen zaman yok" vardır. Kartın her yeri iş emrini açar.
- `pano-gecikti`: söz verilen zamanı geçen kartta "Söz: <zaman> · gecikti" yazar ve kenar kırmızıdır. İş emri başlığında "Gecikti" işareti, "Söz verilen teslim" alanında "· gecikti" yazar.
- `pano-kapanan`: iptal edilen iş emri panodan çıkar.
- `atama`: "Teknisyen ata" bölümünde "Teknisyen" seçimi, "Söz verilen teslim zamanı" (İstanbul saati) ve "Teşhis gerekmiyor (periyodik bakım): doğrudan İşlemde'ye al" kutusu vardır. Atama iş emrini Teşhis'e ya da İşlemde'ye geçirir.
- `atama-eksik`: teknisyen ya da zaman seçilmeden istek gitmez; "Teknisyen seçin." ve "Söz verilen zamanı girin." yazar.
- `plan`: atanmış iş emrinde "Planı değiştir" formu eski değerlerle açılır. Teknisyen ya da söz verilen zaman değişir; durum değişmez.
- `plan-gecmis-zaman`: şu andan önceki zaman reddedilir: "Söz verilen teslim zamanı şu andan sonra olmalıdır." Alan geçersiz işaretlenir.
- `kalem-iscilik`: "Kalem türü" İşçilik; "Açıklama", "Süre (saat)", "Saat ücreti (TL)" (servis ayarından dolu) ve "KDV oranı" (servis ayarından). Ondalık virgülle yazılır: "1,25".
- `kalem-parca`: "Kalem türü" Parça; "Parça adı", "Miktar", "Birim", "Birim fiyat (TL)" ve "KDV oranı".
- `kalem-sinir`: aralık dışı tutar alanın altında yazar: "Tutar 1–1.000.000 TL arası tam TL olmalıdır." Kayıt yazılmaz.
- `kalem-onayli`: Açık iş emrine eklenen kalem "Onaylandı" yazar; düzenleme ve silme düğmesi yoktur.
- `kalem-onerildi`: atamadan sonra eklenen kalem "Önerildi" yazar. "Düzenle: <açıklama>" ve "Sil: <açıklama>" düğmeleri vardır.
- `tutarlar`: "Onaylı · matrah", "Onaylı · KDV", "İş emri toplamı"; önerilen kalem varsa "Önerilen (onay bekliyor, toplama girmez)". 1 saat × 1.500 TL işçilik ve 1 × 2.400 TL parça, %20 KDV ile toplam 4.680,00 ₺'dir (FR-06).
- `parca-bekliyor`: İşlemde iş emrinde "Parça bekliyor"; Parça bekliyor'da "Parça geldi".
- `iptal`: "İptal et" gerekçe alanını açar. Gerekçesiz "İptali onayla" reddedilir: "İptal için 1–200 karakter arası bir gerekçe yazın." Gerekçeyle iptal edilen iş emrinde "İptal gerekçesi" görünür; plan, durum ve kalem formu kalkar.
- `gecmis`: "Durum geçmişi" her geçişi zaman (İstanbul saati), "<kaynak> → <hedef>", yapan ve gerekçeyle yazar. İlk satır "Açık (iş emri açıldı)"dır.
- `teknisyen`: teknisyenin ilk ekranı "İşlerim"dir; pano yoktur. Teknisyen `/is-emirleri/<kimlik>` adresini açınca ekran fiyatsız iş ekranı `/islerim/<kimlik>` olur; plan, kalem formu, fiyat ve tutar yoktur. Başkasının iş emri "Bu işlem için yetkiniz yok." yazar. Ayrıntı: [teknisyen-isler-ve-bulgu](teknisyen-isler-ve-bulgu.md).
- `bulgular`: iş emri sayfasında "Bulgular" bölümü teknisyenin bulgularını (renk, not, fotoğraf) ve bulguya bağlı önerileri gösterir. Öneri "Kalem listesi"nde "× fiyatsız" yazar; danışman onu düzenleyip fiyatlar ya da siler. Bulgu yoksa "Bu iş emrinde bulgu yok." yazar.

## Kullanıcı nasıl ulaşır

- Yönetici ya da danışman olarak giriş yap. Pano `/` adresindedir.
- Panoda bir kartı seç. Adres: `/is-emirleri/<kimlik>`.
- Kabulden sonra ekran iş emri sayfasına geçer ([arac-kabulu](arac-kabulu.md)).
- Araç kartında "Açık iş emrini aç" bağlantısını ya da "Servis geçmişi" tablosunda iş emri numarasını seç.
- İş emri sayfasında "Atölye panosu" bağlantısı panoya döner.

## Sürücüyle sürme

Ön koşullar:

- `npm run build` ön yüzü derledi. `npm run driver -- launch` yeni bir çalıştırma açtı. `doctor` 6 denetimin hepsinde `"ok": true` verdi (`schema-version` 5).
- Yönetici açıldı. Yönetici Ayarlar ekranında servis bilgilerini kaydetti: saat ücreti `1500`, KDV `%20` ([giris-ve-personel](giris-ve-personel.md)). "Deneme Danışman" (`danisman`) ve "Deneme Teknisyen" (`teknisyen`) hesapları eklendi ve ikisi de ilk girişte parolasını değiştirdi.
- Danışman girişli. Sentetik fotoğraflar bir klasörde: `on.jpg`, `arka.jpg`, `sol.jpg`, `sag.jpg`. Kabuller [arac-kabulu](arac-kabulu.md) adımlarıyla açılır.
- Git Bash'te `MSYS_NO_PATHCONV=1` ayarlıdır. Söz verilen zamanı sürdüğün günün İstanbul saatiyle yaz; aşağıdaki `2026-12-05` tarihleri örnektir.

Her komut `npm run driver -- ` önekiyle çalışır. Önek aşağıda yazılmadı.

- **Boş pano.** Danışman girişinden sonra: `wait-for --role heading --name "Atölye panosu"`, `text --role region`, `snapshot --out pano-bos.aria.yml`, `audit --width 1280 --out pano-bos-1280.json`, `audit --width 360 --out pano-bos-360.json`. Altı kolonun her biri "0" ve "İş yok" yazar; başlık "0 açık iş · 0 gecikmede" yazar. İki `audit` ihlal ve taşma vermez.
- **Onaylı kalemler.** `34 ABC 123` (Fiat Egea 2019, "Elif Örnek", 84.260 km) için kabul aç; ekran "İş emri 2026-0001"dir. Komutlar: `snapshot --out kalem-formu.aria.yml`. ARIA çıktısında `region "Teknisyen ata"`, `combobox "Teknisyen"`, `textbox "Söz verilen teslim zamanı"`, `radio "İşçilik" [checked]`, `textbox "Saat ücreti (TL)": "1500"` ve `option "%20" [selected]` vardır. Sonra `fill --label "Açıklama" --value "Fren bakımı işçiliği"`, `fill --label "Süre (saat)" --value 1`, `click --role button --name "Kalemi ekle"`, `wait-for --role list --name "Kalem listesi"`.
- **Sınır dışı tutar.** Komutlar: `click --role radio --name "Parça"`, `fill --label "Parça adı" --value "Ön balata takımı"`, `fill --label "Miktar" --value 1`, `fill --label "Birim" --value takım`, `fill --label "Birim fiyat (TL)" --value 1000001`, `click --role button --name "Kalemi ekle"`, `snapshot --out kalem-sinir-disi.aria.yml`. ARIA çıktısında `textbox "Birim fiyat (TL)" [invalid]` ve "Tutar 1–1.000.000 TL arası tam TL olmalıdır." vardır.
- **Toplam 4.680,00 ₺.** Komutlar: `fill --label "Birim fiyat (TL)" --value 2400`, `click --role button --name "Kalemi ekle"`, `text --role list --name "Kalem listesi"`, `text --role definition`. Liste "1 saat × 1.500,00 ₺ · KDV %20", "1.800,00 ₺", "1 takım × 2.400,00 ₺ · KDV %20", "2.880,00 ₺" ve iki "Onaylandı" verir. Tutarlar "3.900,00 ₺", "780,00 ₺", "4.680,00 ₺" olur. `db --sql "SELECT kind, quantity_x100, unit, unit_price_kurus, vat_rate, approval_status, approval_channel FROM line_item ORDER BY id"`: `labor`, `100`, `saat`, `150000`, `20`, `approved`, `in_person` ve `part`, `100`, `takım`, `240000`, `20`, `approved`, `in_person`.
- **Eksik atama.** `06 DEF 456` (Renault Clio, "Ali Deneme", 50.000 km, şikâyet "Periyodik bakım.") için kabul aç; ekran "İş emri 2026-0002"dir. Komutlar: `click --role button --name "Teknisyen ata"`, `wait-for --role alert --name ""`, `text --role alert`. `texts` alanı `["Teknisyen seçin."]` verir.
- **Periyodik bakım ataması.** Komutlar: `select --label Teknisyen --value "Deneme Teknisyen"`, `fill --label "Söz verilen teslim zamanı" --value <birkaç dakika sonrası, ör. 2026-12-05T22:32>`, `click --role checkbox --name "Teşhis gerekmiyor (periyodik bakım): doğrudan İşlemde'ye al"`, `click --role button --name "Teknisyen ata"`, `wait-for --role button --name "Planı değiştir"`, `text --role definition`. Teknisyen "Deneme Teknisyen", söz verilen teslim girilen saattir; durum "İşlemde"dir.
- **Parça bekliyor ve geri.** Komutlar: `click --role button --name "Parça bekliyor"`, `wait-for --role button --name "Parça geldi"`, `click --role button --name "Parça geldi"`, `wait-for --role button --name "Parça bekliyor"`, `text --role region --name "Durum geçmişi"`, `snapshot --out is-emri-2-gecmis.aria.yml`. Geçmiş "Açık (iş emri açıldı)", "Açık → İşlemde", "İşlemde → Parça bekliyor", "Parça bekliyor → İşlemde" yazar; her satırda "Deneme Danışman" ve saat vardır. `db --sql "SELECT s.from_status, s.to_status, p.username, s.changed_at FROM status_change s LEFT JOIN staff p ON p.id = s.staff_id WHERE s.work_order_id = 2 ORDER BY s.id"` aynı 4 satırı `danisman` ve UTC zamanla verir.
- **Teşhise atama.** Komutlar: `open /is-emirleri/1`, `select --label Teknisyen --value "Deneme Teknisyen"`, `fill --label "Söz verilen teslim zamanı" --value <yarın 17:30>`, `click --role button --name "Teknisyen ata"`, `wait-for --role button --name "Planı değiştir"`. Durum "Teşhis"tir.
- **Önerilen kalem.** Komutlar: `fill --label "Açıklama" --value "Disk tornalama"`, `fill --label "Süre (saat)" --value "0,5"`, `click --role button --name "Kalemi ekle"`, `wait-for --role button --name "Düzenle: Disk tornalama"`, `snapshot --out kalem-onerildi.aria.yml`. Form notu "Eklenen kalem önerildi durumunda başlar; müşterinin onayı gerekir." olur; kalem "Önerildi" yazar. Onaylı kalemlerde `button "Düzenle: …"` yoktur.
- **Düzenleme.** Komutlar: `click --role button --name "Düzenle: Disk tornalama"`, `wait-for --role form --name "Kalemi düzenle"`, `fill --label "Süre (saat)" --value "1,25"`, `select --label "KDV oranı" --value "%10"`, `click --role button --name "Kaydet"`, `wait-for --role button --name "Kalemi ekle"`, `text --role list --name "Kalem listesi"`, `text --role definition`. Kalem "1,25 saat × 1.500,00 ₺ · KDV %10" ve "2.062,50 ₺" yazar. İş emri toplamı "4.680,00 ₺" kalır; "Önerilen" satırı "2.062,50 ₺" verir. `db --sql "SELECT quantity_x100, vat_rate, approval_status, approval_channel FROM line_item WHERE description = 'Disk tornalama'"`: `125`, `10`, `proposed`, boş.
- **Detay kanıtı.** Komutlar: `screenshot --out is-emri-1-kalemler.png`, `audit --width 1280 --out is-emri-1-1280.json`, `audit --width 360 --out is-emri-1-360.json`. İki `audit` ihlal ve taşma vermez.
- **Silme.** Komutlar: `click --role button --name "Sil: Disk tornalama"`, `wait-for --role button --name "Kalemi ekle"`, `text --role list --name "Kalem listesi"`, `db --sql "SELECT count(*) AS kalem FROM line_item WHERE work_order_id = 1"`. Liste iki onaylı kalemi verir; `kalem` 2'dir.
- **İptal.** `35 GHI 789` (Ford Focus, "Ayşe Deneme", 120.000 km) için kabul aç; ekran "İş emri 2026-0003"tür. Komutlar: `click --role button --name "İptal et"`, `click --role button --name "İptali onayla"`, `wait-for --role alert --name ""`, `text --role alert`. Mesaj "İptal için 1–200 karakter arası bir gerekçe yazın." olur. Sonra `fill --label "İptal gerekçesi" --value "Müşteri vazgeçti, araç iade edildi."`, `click --role button --name "İptali onayla"`, `text --role region --name "Durum geçmişi"`, `snapshot --out is-emri-iptal.aria.yml`. Geçmişte "Açık → İptal" ve "Gerekçe: Müşteri vazgeçti, araç iade edildi." vardır. `db --sql "SELECT status, cancel_reason, closed_at IS NOT NULL AS kapandi FROM work_order WHERE id = 3"`: `cancelled`, gerekçe, `1`.
- **Geçmiş zaman.** Komutlar: `open /is-emirleri/1`, `click --role button --name "Planı değiştir"`, `fill --label "Söz verilen teslim zamanı" --value 2026-12-01T09:00`, `click --role button --name "Planı kaydet"`, `snapshot --out plan-gecmis-zaman.aria.yml`. ARIA çıktısında `textbox "Söz verilen teslim zamanı" [invalid]` ve "Söz verilen teslim zamanı şu andan sonra olmalıdır." vardır. `db` ile `promised_at` değişmemiştir. `click --role button --name "Vazgeç"`.
- **Plan değişimi.** Komutlar: `open /is-emirleri/2`, `click --role button --name "Planı değiştir"`, `fill --label "Söz verilen teslim zamanı" --value <yarın 12:00>`, `click --role button --name "Planı kaydet"`, `wait-for --role button --name "Planı değiştir"`, `text --role definition`. Söz verilen teslim yeni saattir; durum "İşlemde" kalır. `db --sql "SELECT status, promised_at FROM work_order WHERE id = 2"` `in_progress` ve yeni zamanın UTC'sini verir.
- **Dolu pano ve gecikme.** 2026-0001'in planını birkaç dakika sonraya al ve o zaman geçince: `open /`, `wait-for --role link --name "İş emri 2026-0001"`, `text --role paragraph`, `text --role region --name "Teşhis 1"`, `snapshot --out pano-gecikti.aria.yml`, `screenshot --out pano-gecikti.png`, `audit --width 1280 --out pano-dolu-1280.json`, `audit --width 360 --out pano-dolu-360.json`. Başlık "3 açık iş · 1 gecikmede" yazar. Teşhis kolonu "34 ABC 123", "Fiat Egea 2019", "İş emri 2026-0001", "Deneme Teknisyen" ve "Söz: <zaman> · gecikti" verir. Açık kolonunda "İş emri 2026-0004" ("Teknisyen atanmadı", "Söz verilen zaman yok"), İşlemde kolonunda "İş emri 2026-0002" vardır. İptal edilen 2026-0003 yoktur. İki `audit` ihlal ve taşma vermez.
- **Geciken iş emri.** Komutlar: `click --role link --name "İş emri 2026-0001"`, `text --role definition`, `snapshot --out is-emri-gecikti.aria.yml`. "Söz verilen teslim" "<zaman> · gecikti" yazar; başlıkta "Gecikti" vardır.
- **Teknisyen.** `click --role button --name "Hesap: Deneme Danışman, DD"`, `click --role button --name "Çıkış yap"`, `teknisyen` ile gir ve geçici parolayı değiştir. Komutlar: `wait-for --role heading --name "İşlerim"`, `open /is-emirleri/2`, `wait-for --role heading --name "Bulgu ekle"`, `text --role button`. Adres `/islerim/2` olur; düğmeler `["Parça bekliyor", "İşler bitti", "", "Bulguyu kaydet", "Profil"]` verir. "Profil" teknisyenin alt menüsündedir. Boş öğe fotoğraf dosya alanıdır: ARIA çıktısında `button "Bulgu fotoğrafı"` adını taşır. Teknisyenin ekranları ve başkasının iş emri [teknisyen-isler-ve-bulgu](teknisyen-isler-ve-bulgu.md) dosyasındadır.
- **Temizlik.** Komut: `stop`.

## Tuzaklar

- "Söz verilen teslim zamanı" tarayıcının tarih ve saat alanıdır. `fill` değeri `YYYY-MM-DDTHH:MM` biçimindedir ve İstanbul saatidir. Sunucu şu andan önceki zamanı reddeder; örnekteki tarihleri sürdüğün güne göre değiştir.
- Gecikmeyi görmek için söz verilen zaman geçmelidir. Geçmiş zaman girilemez; zamanı birkaç dakika sonraya al ve bekle. Pano zamanı sayfa açılırken okur; bekledikten sonra `open /` ile yenile.
- Alan hatası (`kalem-sinir`, `plan-gecmis-zaman`) `alert` değil, alanın altındaki paragraftır; `snapshot` ile oku. `atama-eksik` teknisyen hatası `alert`'tir.
- Kalem formu düzenleme sırasında gizlenir; aynı etiketli iki form olmaz. Düzenlemeden sonra `wait-for --role button --name "Kalemi ekle"` ile bekle.
- `text --role definition` iş emri alanlarını, tutarları ve kabul belgesini sırayla verir. Kayıt zamanları sürücüde sabit değildir; zamanı iki görünümün eşitliğiyle karşılaştır.
- `audit` görünüm genişliğini değiştirir. Ekran görüntüsünü `audit`'ten önce al.
- "Çıkış yap" danışmanda hesap menüsünde, teknisyende "Profil" penceresindedir. Önce hesap düğmesini ya da "Profil"i seç.
- Erişilemedi: onaylı kalemi değiştirme isteği. Neden: ekran onaylı ve ertelenen kalemde düzenleme ve silme düğmesi göstermez. API ve servis testleri onaylı ve ertelenen kalemi değiştirme ve silme isteğinin 409 aldığını gösterir.
- Erişilemedi: Onay bekliyor ve ertelenen kalem. Neden: onay isteme UC-06'dadır. Teslime hazır'a teknisyen "İşler bitti" ile geçirir ([teknisyen-isler-ve-bulgu](teknisyen-isler-ve-bulgu.md)). Bu durumlar ve kolonlar servis, API ve bileşen testlerinde denetlenir. BR-12 tablosunun her hücresi üç rolle API testindedir.
- Erişilemedi: iki sekmeden aynı anda geçiş. Neden: sürücü tek sekme sürer. Servis testi iki oturumla tek koşullu güncellemeyi gösterir.

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 05.12.2026 | İlk sürüm: 18 alt özellik, giriş yolları ve sürme adımları çalışan uygulamadan yazıldı; erişilemeyen 3 yol |
| v0.2 | 06.12.2026 | UC-05: `teknisyen` alt özelliği ve "Teknisyen" adımı çalışan uygulamadan yeniden yazıldı (ilk ekran İşlerim; fiyatlı detay yerine iş ekranı); `bulgular` alt özelliği eklendi; Teslime hazır erişilemeyenlerden çıktı |
| v0.3 | 06.12.2026 | "Teknisyen" adımının düğme listesi fotoğraf dosya alanını (`text` çıktısında boş öğe) sayar. Çalışan uygulamada sürüldü |
| v0.4 | 06.12.2026 | Tasarım PR'ı: personel sayfaları tasarım sistemi kabuklarına taşındı. "Teknisyen" adımında danışman hesap menüsünden çıkar; düğme listesinde "Çıkış yap" yok, sonda "Profil" var. Çalışan uygulamada sürüldü. Tuzaklar'a çıkış satırı eklendi |
