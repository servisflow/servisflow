# Giriş ve personel

> **Durum:** v0.8 taslak · 07.12.2026 · Figma S17, S17b, S17d, S18, S18b, S18c: giriş kartı, Captcha, parola kuralları, Ayarlar sekmeleri, personel tablosu ve pencereleri · kenar çubuğunda servis adı · tasarım kabukları: "Çıkış yap" ve "Parolayı değiştir" hesap menüsünde, teknisyende "Profil" penceresinde · UC-05: teknisyenin ilk ekranı İşlerim; UC-04: yönetici ve danışmanın ilk ekranı atölye panosu
>
> Personel kullanıcı adı ve parolayla girer (UC-01, FR-01). Hatalı girişte ekran tek bir genel mesaj gösterir. Bu mesaj, kullanıcı adının var olup olmadığını söylemez. Bir kullanıcı adıyla 3 hatalı denemeden sonra giriş ekranı bir toplama sorusu ister (CAPTCHA). Geçici parolayla giren personel önce parolasını değiştirir (FR-02). Yönetici Ayarlar ekranının "Servis ve fatura" sekmesinde servis bilgilerini ve varsayılanları düzenler. "Personel" sekmesinde personel ekler, rolü değiştirir ve personeli pasifleştirir. Sistemde en az 1 aktif yönetici kalır (BR-16). Pasif personel giremez.

## Alt özellikler

- `giris-basarili`: doğru kullanıcı adı ve parola ana sayfayı açar. Yönetici ve danışmanın üst çubuğu sayfa adını, genel aramayı, "Yeni kabul" düğmesini ve hesap düğmesini gösterir. Yan menü ("Ana menü") role göre bağlantıları gösterir. Teknisyenin ekranında başlık ve alt menü ("İşlerim", "Profil") vardır.
- `giris-hatali-parola`: yanlış parola "Kullanıcı adı veya parola hatalı." mesajını bir hata bandında gösterir. Alanlar hata kenarı almaz.
- `giris-bilinmeyen-kullanici`: olmayan kullanıcı adı aynı mesajı gösterir.
- `captcha-esigi`: bir kullanıcı adıyla 3. hatalı denemeden sonra "Güvenlik sorusu" grubu görünür: toplama sorusu, "Yeni soru" düğmesi ve "Sorunun cevabı" alanı. Hata bandı soruyu da yanıtlamayı söyler. 2. denemeden sonra grup görünmez.
- `captcha-yeni-soru`: "Yeni soru" aynı kullanıcı adı için yeni bir soru getirir.
- `captcha-yanlis-yanit`: yanlış yanıtla doğru parola da reddedilir ("Robot doğrulaması gerekli."). Ekran yeni bir soru gösterir.
- `captcha-dogru-yanit`: doğru yanıt ve doğru parola ana sayfayı açar.
- `cikis`: hesap menüsündeki ya da "Profil" penceresindeki "Çıkış yap" oturumu bitirir ve giriş ekranını açar.
- `oturumsuz-yonlendirme`: oturum yokken `/` adresi giriş ekranını açar.
- `giris-parolayi-goster`: parola alanındaki "Parolayı göster" düğmesi parolayı gösterir ve yeniden gizler.
- `ilk-giris-parola`: geçici parolayla giren personel "Yeni parola belirleyin" ekranına gider. Ekranda bilgi bandı ve "Geçici parola" alanı vardır. Başka adres de bu ekranı açar.
- `parola-degistir`: mevcut ve yeni parola ile değişim ana sayfayı açar. Eski parola artık geçmez.
- `parola-kurallari`: "Parola kuralları" listesi yazdıkça "Karşılandı" olur: 8–128 karakter, iki alan aynı.
- `parola-uyusmuyor`: iki yeni parola farklıysa alan hatası görünür. İstek gitmez.
- `parola-yanlis-mevcut`: yanlış mevcut parola "Mevcut parola hatalı." mesajını gösterir.
- `ayarlar-servis-bilgileri`: "Servis ve fatura" sekmesinde yönetici servis adı, telefon, adres, saat ücreti ve KDV oranını "Değişiklikleri kaydet" ile kaydeder.
- `ayarlar-vazgec`: "Vazgeç" kaydedilmemiş değişikliği siler; alanlar son kayıtlı değerlere döner.
- `ayarlar-kuruslu-ucret`: saat ücretinde kuruş ya da harf varsa kayıt gitmez. Tarayıcı alanı işaretler.
- `personel-ekle`: "Personel" sekmesinde "Personel ekle" bir pencere açar. Yönetici ad, kullanıcı adı, rol ve geçici parolayla personel ekler. Satır "Parola değişmeli" durumuyla görünür; sayaç güncellenir.
- `personel-ayni-ad`: aynı kullanıcı adı "Bu kullanıcı adı zaten kullanılıyor." mesajını gösterir.
- `rol-degistir`: satırdaki "Rol değiştir" bir pencere açar. "Kaydet" rolü değiştirir; "Vazgeç" hiçbir şeyi değiştirmez.
- `son-yonetici`: tek aktif yöneticinin satırında "Pasifleştir" yerine "Son aktif yönetici" yazar. Rolü değişmez; ekran "Sistemde en az bir aktif yönetici kalmalıdır." gösterir.
- `pasiflestir`: "Pasifleştir" satırda onay ister. "Vazgeç" hiçbir şeyi değiştirmez. Onaydan sonra satır "Pasif" olur ve eylem düğmesi kalmaz.
- `pasif-giremez`: pasif personel doğru parolayla da genel mesajı alır.
- `yetkisiz-ayarlar`: yönetici dışındaki personel "Ayarlar" bağlantısını görmez. `/ayarlar` adresi "Bu sayfayı yalnız yönetici açabilir." gösterir.

## Kullanıcı nasıl ulaşır

- Tarayıcıda `/giris` adresini aç.
- Oturum yokken `/` adresini aç. Uygulama `/giris` adresine yönlendirir.
- Yan menüde "Ayarlar" bağlantısını seç (yalnız yönetici). Adres `/ayarlar`. Personel için "Personel" sekmesini seç.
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
- **Giriş ekranı kanıtı.** Komutlar: `open /giris`, `snapshot --out giris.aria.yml`, `screenshot --out giris.png`. ARIA çıktısı `region "Giriş yap"`, `heading "Giriş yap" [level=1]`, `textbox "Kullanıcı adı"`, `textbox "Parola"`, `button "Parolayı göster"` ve `button "Giriş yap"` satırlarını içerir.
- **Erişilebilirlik ve genişlik.** Komutlar: `audit --width 1280 --out giris-audit-1280.json` ve `audit --width 360 --out giris-audit-360.json`. İki komut da `"violations": []` ve `"overflow": false` verir.
- **Hatalı parola (1. deneme).** Komutlar: `open /giris`, `fill --label "Kullanıcı adı" --value yonetici`, `fill --label Parola --value yanlis-parola-1`, `click --role button --name "Giriş yap"`, `wait-for --role alert --name ""`, `text --role alert`. `texts` alanı `["Hata:\nKullanıcı adı veya parola hatalı."]` verir.
- **Bilinmeyen kullanıcı.** Komutlar: `open /giris`, `fill --label "Kullanıcı adı" --value olmayan-kisi`, `fill --label Parola --value yanlis-parola-1`, `click --role button --name "Giriş yap"`, `wait-for --role alert --name ""`, `text --role alert`. `texts` alanı aynı mesajı verir.
- **Deneme kaydı.** Komut: `db --sql "SELECT username, success FROM login_attempt"`. 2 satır gelir. İki satırda da `success` 0'dır.
- **2. deneme: CAPTCHA yok.** Komutlar: `open /giris`, `fill --label "Kullanıcı adı" --value yonetici`, `fill --label Parola --value yanlis-parola-2`, `click --role button --name "Giriş yap"`, `wait-for --role alert --name ""`, `text --role alert`, `snapshot --out giris-2-deneme.aria.yml`. Mesaj aynıdır. ARIA çıktısında `group "Güvenlik sorusu"` yoktur.
- **3. deneme: CAPTCHA görünür.** Komutlar: `fill --label Parola --value yanlis-parola-3`, `click --role button --name "Giriş yap"`, `wait-for --role group --name "Güvenlik sorusu"`, `text --role alert`, `text --role group --name "Güvenlik sorusu"`. Bant `["Hata:\n\nKullanıcı adı veya parola hatalı.\n\nDevam etmek için güvenlik sorusunu da yanıtlayın."]` verir. Grup soruyu verir, ör. `["Güvenlik sorusu\n\n4 + 7 kaç eder?\n\nYeni soru\nSorunun cevabı\n\nCevabı rakamla yazın."]`.
- **CAPTCHA kanıtı.** Komutlar: `snapshot --out giris-captcha.aria.yml`, `screenshot --out giris-captcha.png`, `audit --width 1280 --out giris-captcha-audit-1280.json`, `audit --width 360 --out giris-captcha-audit-360.json`. Audit ihlal ve taşma vermez. `db --sql "SELECT count(*) AS sorular FROM captcha_challenge"` 1 verir.
- **Yeni soru.** Komutlar: `click --role button --name "Yeni soru"`, `wait-for --role group --name "Güvenlik sorusu"`, `text --role group --name "Güvenlik sorusu"`, `db --sql "SELECT count(*) AS sorular FROM captcha_challenge"`. Grup başka bir soru verir. `sorular` 2'dir: önceki soru süresi dolunca (10 dakika) silinir.
- **Yanlış yanıt.** Sorunun doğru yanıtından farklı bir sayı yaz. Komutlar: `fill --label Parola --value deneme-parola-2026`, `fill --label "Sorunun cevabı" --value <yanlış sayı>`, `click --role button --name "Giriş yap"`, `wait-for --role group --name "Güvenlik sorusu"`, `text --role alert`, `text --role group --name "Güvenlik sorusu"`. Bandın başlığı "Robot doğrulaması gerekli." olur. Soru yenisiyle değişir.
- **Doğru yanıt.** Yeni sorunun toplamını yaz. Komutlar: `fill --label Parola --value deneme-parola-2026`, `fill --label "Sorunun cevabı" --value <toplam>`, `click --role button --name "Giriş yap"`, `wait-for --role button --name "Hesap: Deneme Yönetici, DY"`. `url` alanı `/` ile biter.
- **Ana sayfa kanıtı.** Komutlar: `text --role link`, `text --role banner`, `snapshot --out ana-sayfa.aria.yml`, `screenshot --out ana-sayfa.png`, `audit --width 1280 --out ana-sayfa-audit-1280.json`, `audit --width 360 --out ana-sayfa-audit-360.json`. Bağlantılar `["ServisFlow", "Atölye panosu", "Ayarlar", "Yeni araç kaydı"]` verir. Üst çubuk `["Atölye panosu\n\nPlaka, şasi, telefon veya müşteri ara\nCtrl K\nYeni kabul\nDY"]` verir. ARIA çıktısında `navigation "Ana menü"`, `banner` altında `button "Hesap: Deneme Yönetici, DY"` ve `heading "Atölye panosu"` vardır: yöneticinin ilk ekranı panodur ([is-emri-ve-pano](is-emri-ve-pano.md)). Audit ihlal ve taşma vermez.
- **Hesap menüsü.** Komutlar: `click --role button --name "Hesap: Deneme Yönetici, DY"`, `wait-for --role button --name "Çıkış yap"`, `text --role link`, `snapshot --out hesap-menusu.aria.yml`, `press --key Escape`, `text --role button`. Bağlantılar `["ServisFlow", "Atölye panosu", "Ayarlar", "Parolayı değiştir", "Yeni araç kaydı"]` verir. ARIA çıktısında `button "Hesap: Deneme Yönetici, DY" [expanded]`, `paragraph: Deneme Yönetici Yönetici`, `link "Parolayı değiştir"` ve `button "Çıkış yap"` vardır. Esc paneli kapatır. Son komut "Çıkış yap" vermez.
- **Deneme ve soru kaydı.** Komutlar: `db --sql "SELECT username, success FROM login_attempt ORDER BY id"` ve `db --sql "SELECT count(*) AS sorular FROM captcha_challenge"`. 6 satır gelir. Son satırda `success` 1'dir; önceki 5 satırda 0'dır: 2 hatalı parola, bilinmeyen kullanıcı, 3. deneme ve yanlış CAPTCHA yanıtı. Yanıtlanan sorular silinmiştir; "Yeni soru" ile bırakılan soru süresi dolana kadar kalır: `sorular` 1'dir.

**Ayarlar**

- **Ayarlar ekranı.** Komutlar: `click --role link --name Ayarlar`, `wait-for --role textbox --name "Servis adı"`, `snapshot --out ayarlar.aria.yml`, `screenshot --out ayarlar.png`, `audit --width 1280 --out ayarlar-audit-1280.json`, `audit --width 360 --out ayarlar-audit-360.json`. ARIA çıktısında `heading "Ayarlar" [level=1]`, `tab "Servis ve fatura" [selected]`, `tab "Personel"`, `tabpanel "Servis ve fatura"`, `region "Servis bilgileri"` ve `region "Varsayılanlar"` vardır. Sayfa adı ekranda yalnız üst çubukta görünür. Audit ihlal ve taşma vermez.
- **Kuruşlu saat ücreti.** Komutlar: `fill --label "Servis adı" --value "Deneme Oto Servis"`, `fill --label Telefon --value "0212 555 00 00"`, `fill --label Adres --value "Deneme Mah. Örnek Sok. No: 1, İstanbul"`, `fill --label "Saat ücreti" --value "1500,50"`, `click --role button --name "Değişiklikleri kaydet"`, `db --sql "SELECT count(*) AS ayar FROM shop_settings"`. `ayar` 0'dır; kayıt gitmedi.
- **Servis bilgilerini kaydetme.** Komutlar: `fill --label "Saat ücreti" --value 1500`, `select --label "KDV oranı" --value "%10"`, `click --role button --name "Değişiklikleri kaydet"`, `wait-for --role button --name "Değişiklikleri kaydet"`, `text --role status`. `texts` alanı `["Başarılı:\nServis bilgileri kaydedildi.", "Bilgi:\n\nBu sayfayı yalnız yönetici açar\n\nDanışman ve teknisyen ayarları göremez."]` verir.
- **Ayar kaydı.** Komut: `db --sql "SELECT name, phone, address, hourly_rate_kurus, default_vat_rate FROM shop_settings"`. Satır: `Deneme Oto Servis`, `2125550000`, adres, `150000`, `10`.
- **Vazgeç.** Komutlar: `fill --label "Servis adı" --value "Kaydedilmeyen Ad"`, `click --role button --name "Vazgeç"`, `snapshot --out ayarlar-vazgec.aria.yml`. ARIA çıktısında `textbox "Servis adı": Deneme Oto Servis` ve `option "%10" [selected]` vardır.
- **Kenar çubuğunda servis adı.** Komutlar: `open /`, `screenshot --width 1440 --out kenar-cubugu.png`. Kenar çubuğunun altında "Deneme Oto Servis" ve altında "Deneme Yönetici · Yönetici" yazar. Ad sayfa yeniden açılınca görünür; kenar çubuğu 1280 px altında yoktur.
- **Ayarlar yeniden açılır.** Komutlar: `open /ayarlar`, `wait-for --role textbox --name "Servis adı"`, `snapshot --out ayarlar-kayitli.aria.yml`. ARIA çıktısında `textbox "Telefon": 0212 555 00 00` ve `option "%10" [selected]` vardır.
- **Personel sekmesi.** Komutlar: `click --role tab --name Personel`, `wait-for --role rowheader --name "Deneme Yönetici yonetici"`, `text --role row`. Satırlar `["Personel · kullanıcı adı\tRol\tDurum\tEylemler", "Deneme Yönetici\nyonetici\n\tYönetici\t\nAktif\t\nRol değiştir\nSon aktif yönetici"]` verir: tek aktif yöneticinin satırında "Pasifleştir" yoktur.
- **Personel ekleme.** Komutlar: `click --role button --name "Personel ekle"`, `wait-for --role dialog --name "Personel ekle"`, `fill --label "Ad soyad" --value "Deneme Danışman"`, `fill --label "Kullanıcı adı" --value danisman`, `click --role radio --name Danışman`, `fill --label "Geçici parola" --value gecici-parola-2026`, `click --role button --name "Personeli ekle"`, `wait-for --role rowheader --name "Deneme Danışman danisman"`, `text --role status`, `text --role row`. İlk durum metni "Başarılı:\nPersonel eklendi: Deneme Danışman. İlk girişte parolasını değiştirecek." olur. Yeni satır "Danışman", "Parola değişmeli", "Rol değiştir" ve "Pasifleştir" verir. Pencere kapanır.
- **Personel kaydı.** Komut: `db --sql "SELECT username, role, active, must_change_password, password_hash LIKE '\$argon2id\$%' AS argon2id, password_hash = 'gecici-parola-2026' AS duz_metin FROM staff ORDER BY id"`. `danisman` satırı: `advisor`, `active` 1, `must_change_password` 1, `argon2id` 1, `duz_metin` 0.
- **Aynı kullanıcı adı.** Komutlar: `click --role button --name "Personel ekle"`, `wait-for --role dialog --name "Personel ekle"`, `fill --label "Ad soyad" --value "Deneme İkinci"`, `fill --label "Kullanıcı adı" --value danisman`, `fill --label "Geçici parola" --value gecici-parola-2026`, `click --role button --name "Personeli ekle"`, `wait-for --role alert --name ""`, `text --role alert`, `db --sql "SELECT count(*) AS personel FROM staff"`, `press --key Escape`. Mesaj pencerenin içinde "Hata:\nBu kullanıcı adı zaten kullanılıyor." olur. `personel` 2'dir. Esc pencereyi kapatır.
- **Rol değişimi.** Komutlar: `click --role button --name "Rol değiştir: Deneme Danışman"`, `wait-for --role dialog --name "Rol değiştir: Deneme Danışman"`, `snapshot --out rol-penceresi.aria.yml`, `click --role radio --name Teknisyen`, `click --role button --name Kaydet`, `wait-for --role cell --name Teknisyen`, `text --role status`, `db --sql "SELECT role FROM staff WHERE username = 'danisman'"`. ARIA çıktısında `radio "Danışman" [checked]`, `button "Vazgeç"` ve `button "Kaydet"` vardır. Mesaj "Rol değişti: Deneme Danışman, Teknisyen." olur. `role` `technician`'dır.
- **Son yönetici.** Komutlar: `click --role button --name "Rol değiştir: Deneme Yönetici"`, `wait-for --role dialog --name "Rol değiştir: Deneme Yönetici"`, `click --role radio --name Danışman`, `click --role button --name Kaydet`, `wait-for --role alert --name ""`, `text --role alert`, `text --role row`, `db --sql "SELECT role, active FROM staff WHERE username = 'yonetici'"`. Uyarı "Hata:\nSistemde en az bir aktif yönetici kalmalıdır." olur. Satır "Yönetici" ve "Son aktif yönetici" yazmaya devam eder. Veritabanında `manager`, `active` 1 kalır.
- **Personel kanıtı.** Komutlar: `snapshot --out ayarlar-personel.aria.yml`, `screenshot --out ayarlar-personel.png`, `audit --width 1280 --out ayarlar-personel-audit-1280.json`, `audit --width 360 --out ayarlar-personel-audit-360.json`.

**Çıkış ve ilk giriş**

- **Çıkış.** Komutlar: `click --role button --name "Hesap: Deneme Yönetici, DY"`, `click --role button --name "Çıkış yap"`, `wait-for --role button --name "Giriş yap"`. `url` alanı `/giris` ile biter.
- **Çıkışın kaydı.** Komut: `db --sql "SELECT count(*) AS acik FROM staff_session s JOIN staff p ON p.id = s.staff_id WHERE p.username = 'yonetici' AND s.ended_at IS NULL"`. `acik` 0'dır.
- **Oturumsuz yönlendirme.** Komut: `open /`. `url` alanı `/giris` ile biter.
- **Geçici parolayla ilk giriş.** Komutlar: `fill --label "Kullanıcı adı" --value danisman`, `fill --label Parola --value gecici-parola-2026`, `click --role button --name "Giriş yap"`, `wait-for --role heading --name "Yeni parola belirleyin"`, `text --role status`. `url` alanı `/parola` ile biter. Bilgi bandı "Bilgi:\nHesabınız geçici parolayla açıldı. Devam etmek için kendi parolanızı belirleyin." verir.
- **Parola ekranı kanıtı.** Komutlar: `snapshot --out parola-ilk-giris.aria.yml`, `screenshot --out parola-ilk-giris.png`, `audit --width 1280 --out parola-audit-1280.json`, `audit --width 360 --out parola-audit-360.json`.
- **Başka ekran açılmaz.** Komutlar: `open /ayarlar`, `wait-for --role heading --name "Yeni parola belirleyin"`. `url` alanı `/parola` ile biter.
- **Yeni parolalar uyuşmuyor.** Komutlar: `fill --label "Geçici parola" --value gecici-parola-2026`, `fill --label "Yeni parola" --value kalici-parola-2026`, `fill --label "Yeni parola (tekrar)" --value kalici-parola-2027`, `text --role list --name "Parola kuralları"`, `click --role button --name "Parolayı kaydet ve devam et"`, `snapshot --out parola-uyusmuyor.aria.yml`. Liste `["Karşılandı:\n8–128 karakter\nKarşılanmadı:\nİki alan aynı"]` verir. ARIA çıktısında `textbox "Yeni parola (tekrar)" [invalid]` ve "Yeni parolalar aynı değil." vardır.
- **Yanlış geçici parola.** Komutlar: `fill --label "Geçici parola" --value yanlis-parola-9`, `fill --label "Yeni parola (tekrar)" --value kalici-parola-2026`, `text --role list --name "Parola kuralları"`, `click --role button --name "Parolayı kaydet ve devam et"`, `wait-for --role alert --name ""`, `text --role alert`. Liste iki kuralda da "Karşılandı" verir. Mesaj "Hata:\nMevcut parola hatalı." olur.
- **Parolayı göster.** Komutlar: `click --role button --name "Parolayı göster"`, `snapshot --out parola-goster.aria.yml`. ARIA çıktısında `button "Parolayı göster" [pressed]` vardır.
- **Parola değişimi.** Komutlar: `fill --label "Geçici parola" --value gecici-parola-2026`, `click --role button --name "Parolayı kaydet ve devam et"`, `wait-for --role button --name Profil`, `text --role banner`, `text --role navigation`, `text --role button`. Başlık `["İşlerim"]`, alt menü `["İşlerim\nProfil"]`, düğmeler `["Profil"]` verir. Teknisyenin ekranında arama düğmesi yoktur.
- **Değişimin kaydı.** Komutlar: `db --sql "SELECT must_change_password FROM staff WHERE username = 'danisman'"` ve `db --sql "SELECT s.ended_at IS NOT NULL AS bitti FROM staff_session s JOIN staff p ON p.id = s.staff_id WHERE p.username = 'danisman' ORDER BY s.id"`. `must_change_password` 0'dır. Geçici parolayla açılan oturum bitti (1); değişimden sonra açılan oturum sürer (0).
- **Yetkisiz ayarlar.** Komutlar: `text --role link`, `open /ayarlar`, `text --role alert`, `snapshot --out ayarlar-teknisyen.aria.yml`. Ana sayfanın bağlantıları `["İşlerim"]` verir. Mesaj "Bu sayfayı yalnız yönetici açabilir." olur.
- **Profil ve teknisyenin çıkışı.** Komutlar: `click --role button --name Profil`, `wait-for --role dialog --name Profil`, `text --role dialog --name Profil`, `snapshot --out teknisyen-profil.aria.yml`, `audit --width 360 --out teknisyen-profil-360.json`, `click --role button --name "Çıkış yap"`, `wait-for --role button --name "Giriş yap"`. Pencere `["Profil\n\nDeneme Danışman\nTeknisyen\n\nParolayı değiştir\nÇıkış yap"]` verir. ARIA çıktısında `dialog "Profil"`, `button "Kapat"`, `link "Parolayı değiştir"` ve `button "Çıkış yap"` vardır. Audit ihlal ve taşma vermez.

**Pasifleştirme ve yöneticinin parolası**

- **Yönetici girişi.** Komutlar: `fill --label "Kullanıcı adı" --value yonetici`, `fill --label Parola --value deneme-parola-2026`, `click --role button --name "Giriş yap"`, `wait-for --role button --name "Hesap: Deneme Yönetici, DY"`, `open /ayarlar`, `click --role tab --name Personel`, `wait-for --role rowheader --name "Deneme Danışman danisman"`.
- **Vazgeç.** Komutlar: `click --role button --name "Pasifleştir: Deneme Danışman"`, `snapshot --out ayarlar-pasif-onay.aria.yml`, `click --role button --name "Vazgeç"`. ARIA çıktısında `button "Evet, pasifleştir: Deneme Danışman"` ve `button "Vazgeç"` vardır. Vazgeçten sonra satır yine "Pasifleştir" düğmesini gösterir.
- **Pasifleştirme.** Komutlar: `click --role button --name "Pasifleştir: Deneme Danışman"`, `click --role button --name "Evet, pasifleştir: Deneme Danışman"`, `text --role status`, `snapshot --out ayarlar-pasif.aria.yml`, `screenshot --out ayarlar-pasif.png`. Mesaj "Pasifleştirildi: Deneme Danışman." olur. Satır "Pasif" yazar; eylemler sütununda "—" vardır, düğme yoktur. Sayaç "2 personel · 1 aktif" olur.
- **Pasifleştirmenin kaydı.** Komutlar: `db --sql "SELECT active FROM staff WHERE username = 'danisman'"` ve `db --sql "SELECT count(*) AS acik FROM staff_session s JOIN staff p ON p.id = s.staff_id WHERE p.username = 'danisman' AND s.ended_at IS NULL"`. `active` 0, `acik` 0'dır. Teknisyen çıkış yapmasaydı da oturumu biterdi.
- **Yöneticinin parola değişimi.** Komutlar: `open /`, `click --role button --name "Hesap: Deneme Yönetici, DY"`, `click --role link --name "Parolayı değiştir"`, `wait-for --role heading --name "Parola değiştir"`, `text --role link`, `text --role list --name "Parola kuralları"`, `fill --label "Mevcut parola" --value deneme-parola-2026`, `fill --label "Yeni parola" --value yeni-parola-2026`, `fill --label "Yeni parola (tekrar)" --value yeni-parola-2026`, `click --role button --name "Parolayı değiştir"`, `wait-for --role button --name "Hesap: Deneme Yönetici, DY"`. Bağlantılar `["Ana sayfaya dön"]` verir. Liste iki kuralda da "Karşılanmadı" verir. Kendi isteğiyle değiştiren personel "Parola değiştir" başlığını, "Mevcut parola" alanını ve "Parolayı değiştir" düğmesini görür. Değişimden sonra ana sayfa açılır.
- **Pasif personel giremez.** Komutlar: `click --role button --name "Hesap: Deneme Yönetici, DY"`, `click --role button --name "Çıkış yap"`, `wait-for --role button --name "Giriş yap"`, `fill --label "Kullanıcı adı" --value danisman`, `fill --label Parola --value kalici-parola-2026`, `click --role button --name "Giriş yap"`, `wait-for --role alert --name ""`, `text --role alert`. Mesaj "Hata:\nKullanıcı adı veya parola hatalı." olur.
- **Eski parola geçmez, yenisi geçer.** Komutlar: `open /giris`, `fill --label "Kullanıcı adı" --value yonetici`, `fill --label Parola --value deneme-parola-2026`, `click --role button --name "Giriş yap"`, `text --role alert`, sonra `open /giris`, `fill --label "Kullanıcı adı" --value yonetici`, `fill --label Parola --value yeni-parola-2026`, `click --role button --name "Giriş yap"`, `wait-for --role button --name "Hesap: Deneme Yönetici, DY"`. İlk deneme genel mesajı verir; ikincisi ana sayfayı açar.
- **Temizlik.** Komut: `stop`. `files` alanı kanıt dosyalarını listeler. Dosyalar `.verify/<çalıştırma>/artifacts/` klasöründe kalır.

## Tuzaklar

- `click` sunucunun yanıtını beklemez. Sonucu `wait-for` ya da `text` ile oku.
- Yönetici ve danışmanda "Çıkış yap" ve "Parolayı değiştir" hesap menüsündedir. Teknisyende bu öğeler "Profil" penceresindedir. Menü kapalıyken "Çıkış yap" gizlidir; `wait-for` ve `click` onu bulamaz. Önce hesap düğmesini ya da "Profil" düğmesini seç. Girişten sonra hesap düğmesini ya da "Profil"i bekle.
- Hesap düğmesinin adı ad soyadı ve baş harfleri verir: "Hesap: Deneme Yönetici, DY". Düğmenin görünen metni yalnız baş harflerdir. `text --role banner` üst çubuğu satır sonlarıyla ayrılmış tek bir metin olarak verir; ilk satır sayfa adıdır.
- Tarayıcı penceresi 1264 px genişliktedir. Yan menü 1280 px altında ikon şeridine daralır. Bu genişlikte yan menünün altındaki "<ad> · <rol>" satırı görünmez ve `text --role paragraph` onu vermez.
- `text` alanın değerini okumaz; metin kutusu için boş döner. Alanın değerini `snapshot` ile oku.
- Hatalı denemelerin mesajı aynıdır. Önceki denemenin mesajını okumamak için denemeden önce `open /giris` çalıştır. CAPTCHA adımlarında `open /giris` çalıştırma: sayfa yenilenirse soru alanı kaybolur ve sonraki deneme yanlış sayılır.
- CAPTCHA sorusu her denemede değişir. Yanıtı her denemeden hemen önce `text --role group --name "Güvenlik sorusu"` ile oku.
- Bant ve bildirimler adsızdır. `wait-for --role alert --name ""` ve `text --role alert` kullan. Metin ekran okuyucu önekiyle başlar: "Hata:", "Başarılı:", "Bilgi:".
- Ayarlar'da bilgi bandı da `status` rolündedir. `text --role status` sonuç mesajını ve bilgi bandını birlikte verir; sonuç ilk sıradadır.
- Personel satırının başlığı ad ile kullanıcı adını birlikte okur: `rowheader "Deneme Danışman danisman"`. `wait-for` adı tam eşler.
- Personel tablosu Ayarlar açılınca görünmez. Önce `click --role tab --name Personel` çalıştır.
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
| v0.8 | 07.12.2026 | Figma S17, S17b, S17d, S18, S18b, S18c: giriş kartı (`heading "Giriş yap"`, "Parolayı göster"), "Güvenlik sorusu" grubu ve "Yeni soru", "Yeni parola belirleyin" ekranı ve parola kuralları, Ayarlar sekmeleri, "Değişiklikleri kaydet" ve "Vazgeç", personel tablosu, "Personel ekle" ve "Rol değiştir" pencereleri, "Son aktif yönetici". Sürme adımları çalışan uygulamada yeniden sürüldü; 5 alt özellik ve 4 tuzak satırı eklendi |
