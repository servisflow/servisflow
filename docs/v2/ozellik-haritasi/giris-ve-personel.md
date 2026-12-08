# Giriş ve personel

> **Durum:** v0.7 taslak · 07.12.2026 · kenar çubuğunda servis adı · tasarım kabukları: "Çıkış yap" ve "Parolayı değiştir" hesap menüsünde, teknisyende "Profil" penceresinde · UC-05: teknisyenin ilk ekranı İşlerim; UC-04: yönetici ve danışmanın ilk ekranı atölye panosu
>
> Personel kullanıcı adı ve parolayla girer (UC-01, FR-01). Hatalı girişte ekran tek bir genel mesaj gösterir. Bu mesaj, kullanıcı adının var olup olmadığını söylemez. Bir kullanıcı adıyla 3 hatalı denemeden sonra giriş ekranı bir toplama sorusu ister (CAPTCHA). Geçici parolayla giren personel önce parolasını değiştirir (FR-02). Yönetici Ayarlar ekranında servis bilgilerini düzenler, personel ekler, rolü değiştirir ve personeli pasifleştirir. Sistemde en az 1 aktif yönetici kalır (BR-16). Pasif personel giremez.

## Alt özellikler

- `giris-basarili`: doğru kullanıcı adı ve parola ana sayfayı açar. Yönetici ve danışmanın üst çubuğu sayfa adını, genel aramayı, "Yeni kabul" düğmesini ve hesap düğmesini gösterir. Yan menü ("Ana menü") role göre bağlantıları gösterir. Teknisyenin ekranında başlık ve alt menü ("İşlerim", "Profil") vardır.
- `giris-hatali-parola`: yanlış parola "Kullanıcı adı veya parola hatalı." mesajını gösterir.
- `giris-bilinmeyen-kullanici`: olmayan kullanıcı adı aynı mesajı gösterir.
- `captcha-esigi`: bir kullanıcı adıyla 3. hatalı denemeden sonra "Robot doğrulaması" alanı ve toplama sorusu görünür. 2. denemeden sonra görünmez.
- `captcha-yanlis-yanit`: yanlış yanıtla doğru parola da reddedilir ("Robot doğrulaması gerekli."). Ekran yeni bir soru gösterir.
- `captcha-dogru-yanit`: doğru yanıt ve doğru parola ana sayfayı açar.
- `cikis`: hesap menüsündeki ya da "Profil" penceresindeki "Çıkış yap" oturumu bitirir ve giriş ekranını açar.
- `oturumsuz-yonlendirme`: oturum yokken `/` adresi giriş ekranını açar.
- `ilk-giris-parola`: geçici parolayla giren personel "Parola değiştir" ekranına gider. Başka adres de bu ekranı açar.
- `parola-degistir`: mevcut ve yeni parola ile değişim ana sayfayı açar. Eski parola artık geçmez.
- `parola-uyusmuyor`: iki yeni parola farklıysa alan hatası görünür. İstek gitmez.
- `parola-yanlis-mevcut`: yanlış mevcut parola "Mevcut parola hatalı." mesajını gösterir.
- `ayarlar-servis-bilgileri`: yönetici servis adı, telefon, adres, varsayılan saat ücreti ve KDV oranını kaydeder.
- `ayarlar-kuruslu-ucret`: saat ücretinde kuruş ya da harf varsa kayıt gitmez. Tarayıcı alanı işaretler.
- `personel-ekle`: yönetici ad, kullanıcı adı, rol ve geçici parolayla personel ekler. Satır "Aktif, geçici parola" durumuyla görünür.
- `personel-ayni-ad`: aynı kullanıcı adı "Bu kullanıcı adı zaten kullanılıyor." mesajını gösterir.
- `rol-degistir`: satırdaki rol seçimi rolü hemen değiştirir.
- `son-yonetici`: son aktif yöneticinin rolü değişmez ve kendisi pasifleşmez. Ekran "Sistemde en az bir aktif yönetici kalmalıdır." gösterir.
- `pasiflestir`: "Pasifleştir" onay ister. "Vazgeç" hiçbir şeyi değiştirmez. Onaydan sonra satır "Pasif" olur.
- `pasif-giremez`: pasif personel doğru parolayla da genel mesajı alır.
- `yetkisiz-ayarlar`: yönetici dışındaki personel "Ayarlar" bağlantısını görmez. `/ayarlar` adresi "Bu sayfayı yalnız yönetici açabilir." gösterir.

## Kullanıcı nasıl ulaşır

- Tarayıcıda `/giris` adresini aç.
- Oturum yokken `/` adresini aç. Uygulama `/giris` adresine yönlendirir.
- Yan menüde "Ayarlar" bağlantısını seç (yalnız yönetici). Adres `/ayarlar`.
- Hesap düğmesini seç. Sonra "Parolayı değiştir" bağlantısını seç. Adres `/parola`. Teknisyen önce alt menüde "Profil" düğmesini seçer.
- Geçici parolayla gir. Uygulama `/parola` adresini açar.
- Hesap düğmesini (teknisyende "Profil" düğmesini) seç. Sonra "Çıkış yap" düğmesini seç.

## Sürücüyle sürme

Ön koşullar:

- `frontend/` içinde `npm run build` çalıştı.
- `npm run driver -- launch` yeni bir çalıştırma açtı.
- `npm run driver -- doctor` 6 denetimin hepsinde `"ok": true` verdi.
- Veritabanı boştur. Personel yoktur.
- Git Bash'te `MSYS_NO_PATHCONV=1` ayarlıdır.

Her komut `npm run driver -- ` önekiyle çalışır. Önek aşağıda yazılmadı. Adımları bu sırayla sür; her adım bir önceki adımın durumunu kullanır.

**Giriş ve CAPTCHA**

- **İlk yönetici.** Komut: `manager --username yonetici --full-name "Deneme Yönetici" --password deneme-parola-2026`. `output` alanı "Yönetici hesabı açıldı: yonetici" yazar.
- **Giriş ekranı kanıtı.** Komutlar: `open /giris`, `snapshot --out giris.aria.yml`, `screenshot --out giris.png`. ARIA çıktısı `heading "ServisFlow"`, `textbox "Kullanıcı adı"`, `textbox "Parola"` ve `button "Giriş yap"` satırlarını içerir.
- **Erişilebilirlik ve genişlik.** Komutlar: `audit --width 1280 --out giris-audit-1280.json` ve `audit --width 360 --out giris-audit-360.json`. İki komut da `"violations": []` ve `"overflow": false` verir.
- **Hatalı parola (1. deneme).** Komutlar: `open /giris`, `fill --label "Kullanıcı adı" --value yonetici`, `fill --label Parola --value yanlis-parola-1`, `click --role button --name "Giriş yap"`, `text --role alert`. `texts` alanı `["Kullanıcı adı veya parola hatalı."]` verir.
- **Bilinmeyen kullanıcı.** Komutlar: `open /giris`, `fill --label "Kullanıcı adı" --value olmayan-kisi`, `fill --label Parola --value yanlis-parola-1`, `click --role button --name "Giriş yap"`, `text --role alert`. `texts` alanı aynı mesajı verir.
- **Deneme kaydı.** Komut: `db --sql "SELECT username, success FROM login_attempt"`. 2 satır gelir. İki satırda da `success` 0'dır.
- **2. deneme: CAPTCHA yok.** Komutlar: `open /giris`, `fill --label "Kullanıcı adı" --value yonetici`, `fill --label Parola --value yanlis-parola-2`, `click --role button --name "Giriş yap"`, `text --role alert`, `snapshot --out giris-2-deneme.aria.yml`. Mesaj aynıdır. ARIA çıktısında `textbox "Robot doğrulaması"` yoktur.
- **3. deneme: CAPTCHA görünür.** Komutlar: `fill --label Parola --value yanlis-parola-3`, `click --role button --name "Giriş yap"`, `wait-for --role textbox --name "Robot doğrulaması"`, `text --role paragraph`. `texts` alanı soruyu verir, ör. `["4 + 6 kaç eder?"]`.
- **CAPTCHA kanıtı.** Komutlar: `snapshot --out giris-captcha.aria.yml`, `screenshot --out giris-captcha.png`, `audit --width 1280 --out giris-captcha-audit-1280.json`, `audit --width 360 --out giris-captcha-audit-360.json`. Audit ihlal ve taşma vermez. `db --sql "SELECT count(*) AS sorular FROM captcha_challenge"` 1 verir.
- **Yanlış yanıt.** Sorunun doğru yanıtından farklı bir sayı yaz. Komutlar: `fill --label Parola --value deneme-parola-2026`, `fill --label "Robot doğrulaması" --value <yanlış sayı>`, `click --role button --name "Giriş yap"`, `text --role alert`, `text --role paragraph`. Mesaj "Robot doğrulaması gerekli." olur. Soru yenisiyle değişir.
- **Doğru yanıt.** Yeni sorunun toplamını yaz. Komutlar: `fill --label Parola --value deneme-parola-2026`, `fill --label "Robot doğrulaması" --value <toplam>`, `click --role button --name "Giriş yap"`, `wait-for --role button --name "Hesap: Deneme Yönetici, DY"`. `url` alanı `/` ile biter.
- **Ana sayfa kanıtı.** Komutlar: `text --role link`, `text --role banner`, `snapshot --out ana-sayfa.aria.yml`, `screenshot --out ana-sayfa.png`, `audit --width 1280 --out ana-sayfa-audit-1280.json`, `audit --width 360 --out ana-sayfa-audit-360.json`. Bağlantılar `["ServisFlow", "Atölye panosu", "Ayarlar", "Yeni araç kaydı"]` verir. Üst çubuk `["Atölye panosu\n\nPlaka, şasi, telefon veya müşteri ara\nCtrl K\nYeni kabul\nDY"]` verir. ARIA çıktısında `navigation "Ana menü"`, `banner` altında `button "Hesap: Deneme Yönetici, DY"` ve `heading "Atölye panosu"` vardır: yöneticinin ilk ekranı panodur ([is-emri-ve-pano](is-emri-ve-pano.md)). Audit ihlal ve taşma vermez.
- **Hesap menüsü.** Komutlar: `click --role button --name "Hesap: Deneme Yönetici, DY"`, `wait-for --role button --name "Çıkış yap"`, `text --role link`, `snapshot --out hesap-menusu.aria.yml`, `press --key Escape`, `text --role button`. Bağlantılar `["ServisFlow", "Atölye panosu", "Ayarlar", "Parolayı değiştir", "Yeni araç kaydı"]` verir. ARIA çıktısında `button "Hesap: Deneme Yönetici, DY" [expanded]`, `paragraph: Deneme Yönetici Yönetici`, `link "Parolayı değiştir"` ve `button "Çıkış yap"` vardır. Esc paneli kapatır. Son komut "Çıkış yap" vermez.
- **Deneme ve soru kaydı.** Komutlar: `db --sql "SELECT username, success FROM login_attempt ORDER BY id"` ve `db --sql "SELECT count(*) AS sorular FROM captcha_challenge"`. 6 satır gelir. Son satırda `success` 1'dir; önceki 5 satırda 0'dır: 2 hatalı parola, bilinmeyen kullanıcı, 3. deneme ve yanlış CAPTCHA yanıtı. Kullanılan sorular silinmiştir: `sorular` 0'dır.

**Ayarlar**

- **Ayarlar ekranı.** Komutlar: `click --role link --name Ayarlar`, `wait-for --role rowheader --name "Deneme Yönetici"`, `snapshot --out ayarlar.aria.yml`, `screenshot --out ayarlar.png`, `audit --width 1280 --out ayarlar-audit-1280.json`, `audit --width 360 --out ayarlar-audit-360.json`. ARIA çıktısında `region "Servis bilgileri"`, `region "Personel"`, `table` ve `form "Personel ekle"` vardır. Audit ihlal ve taşma vermez.
- **Kuruşlu saat ücreti.** Komutlar: `fill --label "Servis adı" --value "Deneme Oto Servis"`, `fill --label Telefon --value "0212 555 00 00"`, `fill --label Adres --value "Deneme Mah. Örnek Sok. No: 1, İstanbul"`, `fill --label "Varsayılan saat ücreti (TL)" --value "1500,50"`, `click --role button --name Kaydet`, `db --sql "SELECT count(*) AS ayar FROM shop_settings"`. `ayar` 0'dır; kayıt gitmedi.
- **Servis bilgilerini kaydetme.** Komutlar: `fill --label "Varsayılan saat ücreti (TL)" --value 1500`, `select --label "Varsayılan KDV oranı" --value "%10"`, `click --role button --name Kaydet`, `text --role status`. `texts` alanı `["Servis bilgileri kaydedildi."]` verir.
- **Ayar kaydı.** Komut: `db --sql "SELECT name, phone, address, hourly_rate_kurus, default_vat_rate FROM shop_settings"`. Satır: `Deneme Oto Servis`, `2125550000`, adres, `150000`, `10`.
- **Kenar çubuğunda servis adı.** Komutlar: `open /`, `screenshot --width 1440 --out kenar-cubugu.png`. Kenar çubuğunun altında "Deneme Oto Servis" ve altında "Deneme Yönetici · Yönetici" yazar. Ad sayfa yeniden açılınca görünür; kenar çubuğu 1280 px altında yoktur.
- **Ayarlar yeniden açılır.** Komutlar: `open /ayarlar`, `wait-for --role rowheader --name "Deneme Yönetici"`, `snapshot --out ayarlar-kayitli.aria.yml`. ARIA çıktısında `textbox "Telefon": 0212 555 00 00` ve `option "%10" [selected]` vardır.
- **Personel ekleme.** Komutlar: `fill --label "Ad soyad" --value "Deneme Danışman"`, `fill --label "Kullanıcı adı" --value danisman`, `select --label Rol --value Danışman`, `fill --label "Geçici parola" --value gecici-parola-2026`, `click --role button --name "Personel ekle"`, `wait-for --role rowheader --name "Deneme Danışman"`, `text --role status`. `texts` alanı `["Personel eklendi: Deneme Danışman. İlk girişte parolasını değiştirecek."]` verir.
- **Personel kaydı.** Komut: `db --sql "SELECT username, role, active, must_change_password, password_hash LIKE '\$argon2id\$%' AS argon2id, password_hash = 'gecici-parola-2026' AS duz_metin FROM staff ORDER BY id"`. `danisman` satırı: `advisor`, `active` 1, `must_change_password` 1, `argon2id` 1, `duz_metin` 0.
- **Aynı kullanıcı adı.** Komutlar: `fill --label "Ad soyad" --value "Deneme İkinci"`, `fill --label "Kullanıcı adı" --value danisman`, `fill --label "Geçici parola" --value gecici-parola-2026`, `click --role button --name "Personel ekle"`, `text --role alert`, `db --sql "SELECT count(*) AS personel FROM staff"`. Mesaj "Bu kullanıcı adı zaten kullanılıyor." olur. `personel` 2'dir.
- **Rol değişimi.** Komutlar: `select --label "Rol: Deneme Danışman" --value Teknisyen`, `text --role status`, `db --sql "SELECT role FROM staff WHERE username = 'danisman'"`. Mesaj "Rol değişti: Deneme Danışman, Teknisyen." olur. `role` `technician`'dır.
- **Son yönetici.** Komutlar: `select --label "Rol: Deneme Yönetici" --value Danışman`, `text --role alert`, `click --role button --name "Pasifleştir: Deneme Yönetici"`, `click --role button --name "Evet, pasifleştir: Deneme Yönetici"`, `text --role alert`, `db --sql "SELECT role, active FROM staff WHERE username = 'yonetici'"`. Uyarılarda "Sistemde en az bir aktif yönetici kalmalıdır." vardır. Satır `manager`, `active` 1 kalır.
- **Personel kanıtı.** Komutlar: `snapshot --out ayarlar-personel.aria.yml`, `screenshot --out ayarlar-personel.png`, `audit --width 1280 --out ayarlar-personel-audit-1280.json`, `audit --width 360 --out ayarlar-personel-audit-360.json`.

**Çıkış ve ilk giriş**

- **Çıkış.** Komutlar: `click --role button --name "Hesap: Deneme Yönetici, DY"`, `click --role button --name "Çıkış yap"`, `wait-for --role button --name "Giriş yap"`. `url` alanı `/giris` ile biter.
- **Çıkışın kaydı.** Komut: `db --sql "SELECT count(*) AS acik FROM staff_session s JOIN staff p ON p.id = s.staff_id WHERE p.username = 'yonetici' AND s.ended_at IS NULL"`. `acik` 0'dır.
- **Oturumsuz yönlendirme.** Komut: `open /`. `url` alanı `/giris` ile biter.
- **Geçici parolayla ilk giriş.** Komutlar: `fill --label "Kullanıcı adı" --value danisman`, `fill --label Parola --value gecici-parola-2026`, `click --role button --name "Giriş yap"`, `wait-for --role heading --name "Parola değiştir"`, `text --role paragraph`. `url` alanı `/parola` ile biter. İlk paragraf "Geçici parolayla giriş yaptınız. Devam etmek için yeni bir parola belirleyin." olur.
- **Parola ekranı kanıtı.** Komutlar: `snapshot --out parola-ilk-giris.aria.yml`, `screenshot --out parola-ilk-giris.png`, `audit --width 1280 --out parola-audit-1280.json`, `audit --width 360 --out parola-audit-360.json`.
- **Başka ekran açılmaz.** Komutlar: `open /ayarlar`, `wait-for --role heading --name "Parola değiştir"`. `url` alanı `/parola` ile biter.
- **Yeni parolalar uyuşmuyor.** Komutlar: `fill --label "Mevcut parola" --value gecici-parola-2026`, `fill --label "Yeni parola" --value kalici-parola-2026`, `fill --label "Yeni parola (tekrar)" --value kalici-parola-2027`, `click --role button --name "Parolayı değiştir"`, `snapshot --out parola-uyusmuyor.aria.yml`. ARIA çıktısında `textbox "Yeni parola (tekrar)" [invalid]` ve "Yeni parolalar aynı değil." vardır.
- **Yanlış mevcut parola.** Komutlar: `fill --label "Mevcut parola" --value yanlis-parola-9`, `fill --label "Yeni parola (tekrar)" --value kalici-parola-2026`, `click --role button --name "Parolayı değiştir"`, `text --role alert`. Mesaj "Mevcut parola hatalı." olur.
- **Parola değişimi.** Komutlar: `fill --label "Mevcut parola" --value gecici-parola-2026`, `click --role button --name "Parolayı değiştir"`, `wait-for --role button --name Profil`, `text --role banner`, `text --role navigation`, `text --role button`. Başlık `["İşlerim"]`, alt menü `["İşlerim\nProfil"]`, düğmeler `["Profil"]` verir. Teknisyenin ekranında arama düğmesi yoktur.
- **Değişimin kaydı.** Komutlar: `db --sql "SELECT must_change_password FROM staff WHERE username = 'danisman'"` ve `db --sql "SELECT s.ended_at IS NOT NULL AS bitti FROM staff_session s JOIN staff p ON p.id = s.staff_id WHERE p.username = 'danisman' ORDER BY s.id"`. `must_change_password` 0'dır. Geçici parolayla açılan oturum bitti (1); değişimden sonra açılan oturum sürer (0).
- **Yetkisiz ayarlar.** Komutlar: `text --role link`, `open /ayarlar`, `text --role alert`, `snapshot --out ayarlar-teknisyen.aria.yml`. Ana sayfanın bağlantıları `["İşlerim"]` verir. Mesaj "Bu sayfayı yalnız yönetici açabilir." olur.
- **Profil ve teknisyenin çıkışı.** Komutlar: `click --role button --name Profil`, `wait-for --role dialog --name Profil`, `text --role dialog --name Profil`, `snapshot --out teknisyen-profil.aria.yml`, `audit --width 360 --out teknisyen-profil-360.json`, `click --role button --name "Çıkış yap"`, `wait-for --role button --name "Giriş yap"`. Pencere `["Profil\n\nDeneme Danışman\nTeknisyen\n\nParolayı değiştir\nÇıkış yap"]` verir. ARIA çıktısında `dialog "Profil"`, `button "Kapat"`, `link "Parolayı değiştir"` ve `button "Çıkış yap"` vardır. Audit ihlal ve taşma vermez.

**Pasifleştirme ve yöneticinin parolası**

- **Yönetici girişi.** Komutlar: `fill --label "Kullanıcı adı" --value yonetici`, `fill --label Parola --value deneme-parola-2026`, `click --role button --name "Giriş yap"`, `wait-for --role button --name "Hesap: Deneme Yönetici, DY"`, `open /ayarlar`.
- **Vazgeç.** Komutlar: `click --role button --name "Pasifleştir: Deneme Danışman"`, `snapshot --out ayarlar-pasif-onay.aria.yml`, `click --role button --name "Vazgeç"`. ARIA çıktısında `button "Evet, pasifleştir: Deneme Danışman"` ve `button "Vazgeç"` vardır. Vazgeçten sonra satır yine "Pasifleştir" düğmesini gösterir.
- **Pasifleştirme.** Komutlar: `click --role button --name "Pasifleştir: Deneme Danışman"`, `click --role button --name "Evet, pasifleştir: Deneme Danışman"`, `text --role status`, `snapshot --out ayarlar-pasif.aria.yml`, `screenshot --out ayarlar-pasif.png`. Mesaj "Pasifleştirildi: Deneme Danışman." olur. Satır "Pasif" yazar; rol seçimi devre dışıdır.
- **Pasifleştirmenin kaydı.** Komutlar: `db --sql "SELECT active FROM staff WHERE username = 'danisman'"` ve `db --sql "SELECT count(*) AS acik FROM staff_session s JOIN staff p ON p.id = s.staff_id WHERE p.username = 'danisman' AND s.ended_at IS NULL"`. `active` 0, `acik` 0'dır. Teknisyen çıkış yapmasaydı da oturumu biterdi.
- **Yöneticinin parola değişimi.** Komutlar: `open /`, `click --role button --name "Hesap: Deneme Yönetici, DY"`, `click --role link --name "Parolayı değiştir"`, `wait-for --role heading --name "Parola değiştir"`, `text --role link`, `fill --label "Mevcut parola" --value deneme-parola-2026`, `fill --label "Yeni parola" --value yeni-parola-2026`, `fill --label "Yeni parola (tekrar)" --value yeni-parola-2026`, `click --role button --name "Parolayı değiştir"`, `wait-for --role button --name "Hesap: Deneme Yönetici, DY"`. Bağlantılar `["Ana sayfaya dön"]` verir. Değişimden sonra ana sayfa açılır.
- **Pasif personel giremez.** Komutlar: `click --role button --name "Hesap: Deneme Yönetici, DY"`, `click --role button --name "Çıkış yap"`, `wait-for --role button --name "Giriş yap"`, `fill --label "Kullanıcı adı" --value danisman`, `fill --label Parola --value kalici-parola-2026`, `click --role button --name "Giriş yap"`, `text --role alert`. Mesaj "Kullanıcı adı veya parola hatalı." olur.
- **Eski parola geçmez, yenisi geçer.** Komutlar: `open /giris`, `fill --label "Kullanıcı adı" --value yonetici`, `fill --label Parola --value deneme-parola-2026`, `click --role button --name "Giriş yap"`, `text --role alert`, sonra `open /giris`, `fill --label "Kullanıcı adı" --value yonetici`, `fill --label Parola --value yeni-parola-2026`, `click --role button --name "Giriş yap"`, `wait-for --role button --name "Hesap: Deneme Yönetici, DY"`. İlk deneme genel mesajı verir; ikincisi ana sayfayı açar.
- **Temizlik.** Komut: `stop`. `files` alanı kanıt dosyalarını listeler. Dosyalar `.verify/<çalıştırma>/artifacts/` klasöründe kalır.

## Tuzaklar

- `click` sunucunun yanıtını beklemez. Sonucu `wait-for` ya da `text` ile oku.
- Yönetici ve danışmanda "Çıkış yap" ve "Parolayı değiştir" hesap menüsündedir. Teknisyende bu öğeler "Profil" penceresindedir. Menü kapalıyken "Çıkış yap" gizlidir; `wait-for` ve `click` onu bulamaz. Önce hesap düğmesini ya da "Profil" düğmesini seç. Girişten sonra hesap düğmesini ya da "Profil"i bekle.
- Hesap düğmesinin adı ad soyadı ve baş harfleri verir: "Hesap: Deneme Yönetici, DY". Düğmenin görünen metni yalnız baş harflerdir. `text --role banner` üst çubuğu satır sonlarıyla ayrılmış tek bir metin olarak verir; ilk satır sayfa adıdır.
- Tarayıcı penceresi 1264 px genişliktedir. Yan menü 1280 px altında ikon şeridine daralır. Bu genişlikte yan menünün altındaki "<ad> · <rol>" satırı görünmez ve `text --role paragraph` onu vermez.
- `text` alanın değerini okumaz; metin kutusu için boş döner. Alanın değerini `snapshot` ile oku.
- Hatalı denemelerin mesajı aynıdır. Önceki denemenin mesajını okumamak için denemeden önce `open /giris` çalıştır. CAPTCHA adımlarında `open /giris` çalıştırma: sayfa yenilenirse soru alanı kaybolur ve sonraki deneme yanlış sayılır.
- CAPTCHA sorusu her denemede değişir. Yanıtı her denemeden hemen önce `text --role paragraph` ile oku.
- Ayarlar ekranında 2 form vardır. Personel ekleme formunun uyarısı, rol ya da pasifleştirme uyarısıyla birlikte `text --role alert` çıktısında görünür. Yeni mesajı listede ara.
- Kuruşlu saat ücretinde ekranda uyarı paragrafı çıkmaz; tarayıcı kendi baloncuğunu gösterir. Sonucu `db` ile oku.
- Ayarlar ekranı da kabuğun içindedir. "Ana sayfa" bağlantısı yoktur. Ana sayfaya yan menüdeki "Atölye panosu" bağlantısıyla dön.
- Sunucu çerezleri `Secure` işaretiyle gönderir. Chromium bu çerezleri yalnız `http://127.0.0.1` ve `http://localhost` adreslerinde kabul eder. Sürücü `127.0.0.1` kullanır; başka bir ana bilgisayar adı kullanma.
- `manager` yalnız personeli olmayan veritabanında çalışır. İkinci çağrı "Sistemde personel var; ilk yönetici zaten açılmış." mesajıyla kalır.
- Parola 8 – 128 karakterdir. Kısa parolayla `manager` kalır.
- Erişilemedi: pasif personelin başka bir tarayıcıdaki açık oturumunun bir sonraki işlemde bitmesi. Neden: sürücü tek tarayıcı profili açar; aynı anda iki personel oturumu tutamaz. En yakın yol: "Pasifleştirmenin kaydı" adımında oturum satırının bittiği okunur. API testi (`tests/test_api_uc01.py`) iki istemciyle bu yolu denetler.
- Teknisyenin ilk ekranı "İşlerim"dir (UC-05); atanmış işi yoksa "Size atanmış açık iş yok." yazar ([teknisyen-isler-ve-bulgu](teknisyen-isler-ve-bulgu.md)). Yönetici ve danışmanın ilk ekranı atölye panosudur (UC-04).

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 04.12.2026 | İlk sürüm: 5 alt özellik, sürücü komutları ve boş veritabanından baştan sona sürme adımları; erişilemeyen 5 yol |
| v0.2 | 05.12.2026 | UC-01 PR'ı: 21 alt özellik; CAPTCHA, parola değişikliği, servis ayarları, personel ekleme, rol, son yönetici, pasifleştirme ve yetkisiz erişim sürme adımları çalışan uygulamadan yazıldı; 4 "erişilemedi" satırı kaldırıldı, pasif oturum satırı eklendi |
| v0.3 | 05.12.2026 | UC-02'den sonra çalışan uygulamada yeniden sürüldü: ad ve rol üst çubukta düz metin (`text --role banner`); yöneticinin ana sayfasında 4 bağlantı, teknisyeninkinde 2; dosyanın adım sırası 5 başarısız `login_attempt` satırı verir; "rolün ilk ekranı" satırı güncellendi |
| v0.4 | 05.12.2026 | UC-04: yönetici ve danışmanın ana sayfası atölye panosu oldu ("Ana sayfa kanıtı" adımı `heading "Atölye panosu"` verir); "rolün ilk ekranı" satırı yalnız teknisyen için kaldı |
| v0.5 | 06.12.2026 | UC-05: teknisyenin ilk ekranı İşlerim oldu; tuzaklardaki "erişilemedi" satırı kaldırıldı |
| v0.6 | 06.12.2026 | Tasarım PR'ı: personel sayfaları tasarım sistemi kabuklarına taşındı (yönetici ve danışmanda DesktopShell, teknisyende StaffMobileShell). Üst çubuk, bağlantı ve düğme listeleri, çıkış ve parola adımları çalışan uygulamada yeniden sürüldü: "Çıkış yap" ve "Parolayı değiştir" hesap menüsünde ya da "Profil" penceresinde, Ayarlar'da "Ana sayfa" bağlantısı yok. "Hesap menüsü" adımı ve 3 tuzak satırı eklendi |
| v0.7 | 07.12.2026 | Kabuk düzeltmeleri: `/api/auth/me` servis adını verir; "Kenar çubuğunda servis adı" adımı eklendi. Çıkış hatası hesap menüsünde ya da "Profil" penceresinde görünür |
