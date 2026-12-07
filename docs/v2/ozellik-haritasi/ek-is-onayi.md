# Ek iş onayı

> **Durum:** v0.1 taslak · 07.12.2026 · UC-06 PR'ı: Onay iste, hazır mesaj ve "Metni kopyala", müşteri onay sayfası (S9), imza alt sayfası (S9b), karar ve teşekkür, onay kayıtları, telefonla karar, hepsi ertelenince Onay bekliyor, geçersiz ve iptal edilmiş link sürülür; "WhatsApp'ta aç" bağlantısının hedefi okunur, bağlantı açılmaz
>
> Danışman önerilen kalemleri fiyatlandırır ve iş emri sayfasının Özet kartında "Onay iste (WhatsApp)" der (FR-11). Fiyatı girilmemiş önerilen kalem varken düğme kapalıdır (UC-06 2a). Sistem iş emrinin tek linkini üretir, servis adı, plaka ve linkten oluşan hazır mesajı gösterir ve iş emrini Onay bekliyor'a alır. Sistem mesaj göndermez; danışman metni WhatsApp'ta açar ya da kopyalar (K2). Araç sahibi linki giriş yapmadan açar (S9): şikâyeti, bulguları renk metni ve fotoğraflarıyla, bulguya bağlı kalemleri KDV dahil fiyatlarıyla görür. Her kalem için "Onayla" ya da "Şimdilik değil" seçer; sayfa onaylanan toplamı gösterir. Adını yazar, imzasını çizer, beyanı onaylar ve gönderir (S9b). Kararlar, imza ve onay kaydı tek işlemde yazılır; onaylı kalem varsa iş emri İşlemde'ye geçer (FR-12, KT-1). Geçersiz ya da kapanmış linkte yalnız genel mesaj ve servis telefonu görünür (UC-06 4a, NFR-05).

## Alt özellikler

- `onay-iste-kapali`: önerilen kalemlerin fiyatı girilmeden Özet kartında `button "Onay iste (WhatsApp)"` kapalıdır ve "Fiyatı girilmemiş <n> kalem var. Önce fiyatları girin." yazar (2a).
- `onay-iste`: fiyatlar girilince düğme açılır. Düğme "Onay iste" penceresini açar: hazır mesaj ("Merhaba, <servis> olarak <plaka> plakalı aracınızı inceledik. Ek iş önerilerimizi fotoğraflarıyla görüp karar vermek için: <link>"), "Onay linki", `button "Metni kopyala"` ve `link "WhatsApp'ta aç"` (`https://wa.me/90<telefon>?text=<mesaj>`). İş emri Onay bekliyor'a geçer; durum geçmişine "Teşhis → Onay bekliyor · Sistem" yazar. Link `/l/<anahtar>` biçimindedir.
- `metni-kopyala`: "Metni kopyala" pencereyi kapatır; `region "Bildirimler"` "Mesaj metni kopyalandı." yazar (S5c). "WhatsApp'ta aç" yeni sekmede WhatsApp'ı açar ve "Onay mesajı WhatsApp'ta açıldı. Göndermeyi siz yapın." bildirimi gelir (bileşen testinde denetlenir; sürülmedi, bkz. Tuzaklar).
- `ayni-link`: Onay bekliyor'da ya da sonraki ek işte "Onay iste" aynı linki verir (BR-11, 2b).
- `musteri-sayfasi`: `/l/<anahtar>` giriş istemez. Üstte servis adı, "<ilçe> · ServisFlow ile", `link "Servisi ara"` ve `link "Servise mesaj yaz"`; `heading "Merhaba <ad>,"`, plaka ve araç, "Sizin şikâyetiniz", her bulgu için `region "Bulgu <n>"` (renk metni, toplam, not, fotoğraflar, kalemler ve fiyatları). Müşterinin telefonu ve birim fiyat yoktur.
- `kalem-karari`: her kalemde `group "<kalem> için karar"` ve iki aç/kapa düğmesi: `button "Onayla: <kalem>"`, `button "Şimdilik değil: <kalem>"`. Eylem çubuğu "Onaylanan toplam", "<n> onaylı · <m> ertelendi" ve tutarı (`status "Onaylanan toplam"`) yazar.
- `karar-eksik`: karar verilmemiş kalem varken `button "Onayla ve imzala"` kapalıdır ve "Karar bekleyen <n> kalem var. Her kalem için Onayla ya da Şimdilik değil seçin." yazar (5a).
- `imza`: "Onayla ve imzala" `dialog "Onayınızı imzalayın"` alt sayfasını açar: "Adınız soyadınız", `img "İmza alanı: parmağınızla, kalemle ya da fareyle imzalayın"`, "İmzalayan: <ad>", `button "Temizle"`, beyan kutusu ve `button "Onayla ve gönder"`. Ad, imza ya da beyan eksikse düğme kapalıdır ve eksik adımlar yazar (6b).
- `karar-alindi`: gönderimden sonra sayfa "Kararınız alındı" yazar; kalemler "Onaylandı" ya da "Ertelendi" rozetiyle görünür ve karar düğmeleri kalkar.
- `onay-kaydi`: danışmanın iş emrinde Özet tutarları değişir. Geçmiş sekmesinde `region "Onay kayıtları"` zamanı, "Link · <ad>", "Onaylanan: <tutar>" ve "İmzalı" yazar. Durum geçmişi "Onay bekliyor → İşlemde · Sistem" yazar.
- `telefon-karari`: Onay bekliyor'da Özet kartında `button "Telefonla karar gir"` `dialog "Telefonla karar gir"`i açar: her kalem için "Onayla" ve "Şimdilik değil" seçimi, "Kararı veren" (araç sahibinin adıyla dolu) ve `button "Kararları kaydet"`. Kayıttan sonra bildirim "Telefon kararı kaydedildi." yazar; kanal "telefon", imza yok, kaydeden danışman saklanır (3a, FR-13).
- `hepsi-ertelendi`: bütün kalemler ertelenir ve onaylı kalem yoksa iş emri Onay bekliyor'da kalır (7a).
- `gecersiz-link`: bilinmeyen anahtar ve iptal edilmiş iş emrinin linki aynı sayfayı verir: "Bu bağlantı geçerli değil ya da süresi doldu. Bilgi için servisi arayın." ve "Servisin telefonu: <telefon>". İş emri bilgisi yoktur (4a).

## Kullanıcı nasıl ulaşır

- Danışman: panoda bir kartı seç; iş emri sayfasının Özet kartında "Onay iste (WhatsApp)".
- Araç sahibi: danışmanın gönderdiği mesajdaki `/l/<anahtar>` linki.
- Danışman sonucu aynı iş emrinin Özet kartında, Kalemler tablosunda ve Geçmiş sekmesinde görür.

## Sürücüyle sürme

Ön koşullar:

- `npm run build`, `npm run driver -- launch`. `doctor` 6 denetimin hepsinde `"ok": true` verir (`schema-version` 7). Yönetici açıldı.
- Servis ayarı: ad "Deneme Oto Servis", telefon `2165550101`, il ve ilçe "Kadıköy", saat ücreti `1500`, KDV `%20`. "Deneme Danışman" (`danisman`) ve "Deneme Teknisyen" (`teknisyen`) parolalarını değiştirdi ([giris-ve-personel](giris-ve-personel.md)).
- İş emri 2026-0001: `34 ABC 123` (Renault Megane, "Elif Örnek", şikâyet "Frenlerden ses geliyor, özellikle dururken."), Teşhis'te, teknisyeni "Deneme Teknisyen". Teknisyenin kırmızı bulgusu (fotoğraflı) "Ön balata değişimi" (işçilik, 1 saat) ve "Ön fren balatası takımı" (parça, 1 takım) önerir; sarı bulgusu "Arka fren balatası takımı" (parça) önerir ([arac-kabulu](arac-kabulu.md), [teknisyen-isler-ve-bulgu](teknisyen-isler-ve-bulgu.md)).
- İş emri 2026-0002: `06 DEF 456` (Fiat Egea, "Ali Deneme"), Teşhis'te; sarı bulgu "Silecek takımı" önerir.
- Danışman girişli. Git Bash'te `MSYS_NO_PATHCONV=1` ayarlıdır.

Her komut `npm run driver -- ` önekiyle çalışır.

- **Fiyatsız öneri (2a).** `open /is-emirleri/1`, `text --role region --name "Özet"`. "Fiyatı girilmemiş öneri 3 kalem", "Onay iste (WhatsApp)" ve "Fiyatı girilmemiş 3 kalem var. Önce fiyatları girin." yazar; `snapshot` düğmeyi `[disabled]` gösterir.
- **Fiyatlandırma.** Her öneri için `click --role button --name "Düzenle: <açıklama>"`, `wait-for --role form --name "Kalemi düzenle"`; "Ön balata değişimi" için `fill --label "Saat ücreti (TL)" --value 1500`, "Ön fren balatası takımı" için `fill --label "Birim fiyat (TL)" --value 2400`, "Arka fren balatası takımı" için `1700`; `click --role button --name "Kaydet"`, `wait-for --role button --name "Kalemi ekle"`. `text --role region --name "Özet"`: "Önerilen (onay bekliyor, toplama girmez) 6.720,00 ₺", "Hepsi onaylanırsa 6.720,00 ₺". `screenshot --out s5-onay-iste.png --width 1440`.
- **Onay iste.** `click --role button --name "Onay iste (WhatsApp)"`, `wait-for --role dialog --name "Onay iste"`, `text --role dialog --name "Onay iste"`, `snapshot --out s5-onay-iste-pencere.aria.yml`. Mesajda "Deneme Oto Servis", "34 ABC 123" ve link vardır; ARIA çıktısında `link "WhatsApp'ta aç"` `/url: https://wa.me/905550000101?text=Merhaba%2C%20Deneme...` taşır. `db --sql "SELECT status FROM work_order WHERE id = 1"`: `awaiting_approval`. `db --sql "SELECT work_order_id, length(token_hash) AS ozet, length(token_seed) AS tohum, first_opened_at FROM approval_link"`: `1`, `64`, `43`, boş (anahtarın kendisi veritabanında yoktur).
- **Metni kopyala (S5c).** `click --role button --name "Metni kopyala"`, `text --role region --name "Bildirimler"`: "Başarılı: Mesaj metni kopyalandı.". `screenshot --out s5c-bildirim.png --width 1440`.
- **Müşteri sayfası (S9).** Penceredeki linki aç: `open /l/<anahtar>`, `wait-for --role heading --name "Merhaba Elif,"`, `snapshot --out s9-acilis.aria.yml`. ARIA çıktısında `link "Servisi ara"` (`tel:2165550101`), `region "Bulgu 1"` ("Kırmızı · hemen 4.680,00 ₺", iki kalem, `img "Bulgu 1 fotoğraf 1"`), `region "Bulgu 2"` ("Sarı · yakında 2.040,00 ₺") ve `button "Onayla ve imzala" [disabled]` vardır. `db --sql "SELECT first_opened_at, last_opened_at FROM approval_link"`: iki zaman dolu.
- **Kararlar.** `click --role button --name "Onayla: Ön balata değişimi"`, `click --role button --name "Onayla: Ön fren balatası takımı"`, `text --role paragraph`: "Karar bekleyen 1 kalem var. …" (5a). `click --role button --name "Şimdilik değil: Arka fren balatası takımı"`, `text --role status --name "Onaylanan toplam"`: "4.680,00 ₺" (FR-12). `screenshot --out s9-musteri-360.png --width 360`, `audit --width 360 --out s9-360.json`, `audit --width 1280 --out s9-1280.json`: ihlal ve taşma yok.
- **İmza (S9b).** `click --role button --name "Onayla ve imzala"`, `wait-for --role dialog --name "Onayınızı imzalayın"`, `text --role dialog --name "Onayınızı imzalayın"`: "Göndermek için adınızı yazın, imzanızı atın, beyanı onaylayın.". `fill --label "Adınız soyadınız" --value "Elif Örnek"`, `draw --role img --name "İmza alanı: parmağınızla, kalemle ya da fareyle imzalayın"`, `screenshot --out s9b-imza-360.png --width 360`, `audit --width 360 --out s9b-360.json` (ihlal yok). `click --role checkbox --name "Yukarıdaki kararları verdiğimi ve onayladığım işlerin ücretini ödeyeceğimi kabul ediyorum."`, `click --role button --name "Onayla ve gönder"`.
- **Kararınız alındı.** `text --role main`: "Başarılı: Kararınız alındı", iki "Onaylandı" ve bir "Ertelendi". `db --sql "SELECT id, description, approval_status, approval_channel, approval_id FROM line_item ORDER BY id"`: ilk iki kalem `approved`, üçüncüsü `deferred`; kanal `link`, `approval_id` `1`. `db --sql "SELECT a.channel, a.approver_name, a.declaration_accepted, a.approved_total_kurus, a.recorded_by_id, s.signer_role, s.size_bytes, length(s.sha256) AS ozet FROM approval a JOIN signature s ON s.id = a.signature_id"`: `link`, "Elif Örnek", `1`, `468000`, boş, `vehicle_owner`, birkaç KB, `64`. `db --sql "SELECT status FROM work_order WHERE id = 1"`: `in_progress`.
- **Onay kaydı.** `open /is-emirleri/1`, `text --role region --name "Özet"`: "İş emri toplamı 4.680,00 ₺", "Ertelenen (toplama girmez) 2.040,00 ₺". `click --role tab --name "Geçmiş"`, `text --role region --name "Onay kayıtları"`: "<zaman> Link · Elif Örnek Onaylanan: 4.680,00 ₺ İmzalı". `text --role region --name "Durum geçmişi"`: "Teşhis → Onay bekliyor · Sistem" ve "Onay bekliyor → İşlemde · Sistem". `audit --width 1280 --out s5-1280.json`, `audit --width 360 --out s5-360.json`: ihlal ve taşma yok.
- **Telefonla karar ve 7a.** `open /is-emirleri/2`, "Silecek takımı"nı `400` TL ile fiyatla, `click --role button --name "Onay iste (WhatsApp)"`, linki not et, `press --key Escape`. `click --role button --name "Telefonla karar gir"`, `wait-for --role dialog --name "Telefonla karar gir"`; "Kararı veren" "Ali Deneme" ile doludur. `click --role radio --name "Şimdilik değil"`, `click --role button --name "Kararları kaydet"`, `text --role region --name "Bildirimler"`: "Telefon kararı kaydedildi.". `db --sql "SELECT w.status, l.approval_status, l.approval_channel, a.channel, a.approver_name, a.recorded_by_id, a.signature_id, a.approved_total_kurus FROM work_order w JOIN line_item l ON l.work_order_id = w.id JOIN approval a ON a.id = l.approval_id WHERE w.id = 2"`: `awaiting_approval`, `deferred`, `phone`, `phone`, "Ali Deneme", danışmanın kimliği, boş, `0`.
- **İptal edilen iş emrinin linki (4a).** 2026-0002'yi gerekçeyle iptal et ([is-emri-ve-pano](is-emri-ve-pano.md)). `open /l/<2026-0002 linki>`, `wait-for --role link --name "Servisi ara"`, `text --role main`: "Uyarı: Bu bağlantı geçerli değil ya da süresi doldu. Bilgi için servisi arayın." ve "Servisin telefonu: 2165550101".
- **Bilinmeyen link (4a).** `open /l/bilinmeyen-anahtar`, `text --role main`: aynı iki satır. `screenshot --out s4a-gecersiz-360.png --width 360`, `audit --width 360 --out s4a-360.json` (ihlal yok).
- **Temizlik.** `stop`.

## Tuzaklar

- Karar düğmelerinin adı kalemin adını taşır: `button "Onayla: <kalem>"`. Telefon penceresindeki seçimler `radio "Onayla"` ve `radio "Şimdilik değil"`dir; birden çok kalemde adlar tekrarlanır ve sürücü ilkini seçemez. Bu çalıştırmada pencerede tek kalem vardı.
- İmza alanı bir tuvaldir; `fill` çalışmaz. `draw` komutu alanın ortasından fareyle dalgalı bir çizgi çizer.
- `click` sonucu beklemez. "Kararınız alındı" bir `heading` değildir; `text --role main` ile oku.
- İptalden sonra "Durumu değiştir" düğmesi kalkar; `wait-for` ile onu bekleme.
- `screenshot` tam sayfa alır; personel kabuğunun sabit üst çubuğu ve kenar menüsü görüntünün ortasına düşebilir. Müşteri sayfasında alt sayfa açıkken karartma yalnız görünen bölümü kaplar.
- Link anahtarı sunucunun gizli anahtarıyla türetilir (`SERVISFLOW_LINK_KEY_FILE`, varsayılan depo kökünde `servisflow-link.key`). Dosya silinirse eski link geçersizleşir; danışmanın sonraki "Onay iste"si linki yeniler.
- Erişilemedi: "WhatsApp'ta aç" bağlantısını açmak. Neden: dış hizmettir (K2). Hedef adres ARIA çıktısında okundu; bildirim bileşen testinde denetlenir.
- Erişilemedi: aynı sayfanın ikinci gönderimi (çift tıklama, geri tuşu, iki sekme, 6a). Neden: gönderim sürerken düğme kilitlidir ve karar verilince sayfa karar düğmelerini kaldırır. Aynı istek çalışan uygulamaya API ile ikinci kez gönderildi: yanıt `200 already_recorded`, onay ve imza sayısı değişmedi; farklı kararla `409` ve "Bu kalemler için karar daha önce verildi." Eş zamanlı iki sekme `tests/test_api_concurrency.py`'dedir.
- Erişilemedi: teslim edilmiş iş emrinin linki. Neden: kapanış UC-07'dedir. Servis ve API testleri teslim edilmiş iş emrinin linkinin aynı genel yanıtı aldığını gösterir (BR-11).
- Erişilemedi: kabul fotoğrafının linkten açılmaması. Neden: sayfa yalnız bulgu fotoğrafı ister. `GET /api/public/links/<anahtar>/photos/1` (kabul fotoğrafı) çalışan uygulamada 404 ve genel mesaj verdi.

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 07.12.2026 | İlk sürüm: 13 alt özellik, giriş yolları ve sürme adımları çalışan uygulamadan yazıldı; erişilemeyen 4 yol |
