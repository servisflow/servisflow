# Giriş ve personel

> **Durum:** v0.1 taslak · 04.12.2026 · iskelet PR'ı: giriş, hatalı giriş, çıkış ve oturumsuz yönlendirme sürülür; CAPTCHA, parola değişikliği, personel ve ayarlar UC-01 PR'ında gelir
>
> Personel kullanıcı adı ve parolayla girer (UC-01, FR-01). Başarılı girişten sonra ana sayfa personelin adını ve rolünü gösterir. Hatalı girişte ekran tek bir genel mesaj gösterir. Bu mesaj, kullanıcı adının var olup olmadığını söylemez. Çıkış oturumu bitirir ve giriş ekranını açar.

## Alt özellikler

- `giris-basarili`: doğru kullanıcı adı ve parola ana sayfayı açar. Ana sayfa ad, rol ve "Çıkış yap" düğmesini gösterir.
- `giris-hatali-parola`: yanlış parola "Kullanıcı adı veya parola hatalı." mesajını gösterir.
- `giris-bilinmeyen-kullanici`: olmayan kullanıcı adı aynı mesajı gösterir.
- `cikis`: "Çıkış yap" oturumu bitirir ve giriş ekranını açar.
- `oturumsuz-yonlendirme`: oturum yokken `/` adresi giriş ekranını açar.

## Kullanıcı nasıl ulaşır

- Tarayıcıda `/giris` adresini aç.
- Oturum yokken `/` adresini aç. Uygulama `/giris` adresine yönlendirir.
- Ana sayfada "Çıkış yap" düğmesini seç.

## Sürücüyle sürme

Ön koşullar:

- `npm run driver -- launch` yeni bir çalıştırma açtı.
- `npm run driver -- doctor` 6 denetimin hepsinde `"ok": true` verdi.
- Veritabanı boştur. Personel yoktur.
- Git Bash'te `MSYS_NO_PATHCONV=1` ayarlıdır.

Her komut `npm run driver -- ` önekiyle çalışır. Önek aşağıda yazılmadı.

- **İlk yönetici.** Kurulum betiğiyle yöneticiyi aç. Komut: `manager --username yonetici --full-name "Deneme Yönetici" --password deneme-parola-2026`. `output` alanı "Yönetici hesabı açıldı: yonetici" yazar.
- **Giriş ekranı.** Giriş sayfasını aç. Komut: `open /giris`. `url` alanı `/giris` ile biter.
- **Giriş ekranı kanıtı.** Komutlar: `snapshot --out giris.aria.yml` ve `screenshot --out giris.png`. ARIA çıktısı `heading "ServisFlow"`, `textbox "Kullanıcı adı"`, `textbox "Parola"` ve `button "Giriş yap"` satırlarını içerir.
- **Erişilebilirlik ve genişlik.** Komutlar: `audit --width 1280 --out giris-audit-1280.json` ve `audit --width 360 --out giris-audit-360.json`. İki komut da `"violations": []` ve `"overflow": false` verir.
- **Hatalı parola.** Var olan kullanıcı adını yanlış parolayla gönder. Komutlar: `open /giris`, `fill --label "Kullanıcı adı" --value yonetici`, `fill --label Parola --value yanlis-parola-1`, `click --role button --name "Giriş yap"`, `text --role alert`. `texts` alanı `["Kullanıcı adı veya parola hatalı."]` verir.
- **Bilinmeyen kullanıcı.** Olmayan kullanıcı adını gönder. Komutlar: `open /giris`, `fill --label "Kullanıcı adı" --value olmayan-kisi`, `fill --label Parola --value yanlis-parola-1`, `click --role button --name "Giriş yap"`, `text --role alert`. `texts` alanı aynı mesajı verir.
- **Deneme kaydı.** Komut: `db --sql "SELECT username, success FROM login_attempt"`. 2 satır gelir. İki satırda da `success` 0'dır.
- **Başarılı giriş.** Komutlar: `open /giris`, `fill --label "Kullanıcı adı" --value yonetici`, `fill --label Parola --value deneme-parola-2026`, `click --role button --name "Giriş yap"`, `wait-for --role button --name "Çıkış yap"`. `url` alanı `/` ile biter.
- **Ana sayfa kanıtı.** Komutlar: `text --role paragraph`, `snapshot --out ana-sayfa.aria.yml`, `screenshot --out ana-sayfa.png`. `texts` alanı `["Deneme Yönetici", "Yönetici"]` verir.
- **Oturum kaydı.** Komut: `db --sql "SELECT staff_id, ended_at FROM staff_session"`. 1 satır gelir. `ended_at` boştur (`null`).
- **Çıkış.** Komutlar: `click --role button --name "Çıkış yap"`, `wait-for --role button --name "Giriş yap"`. `url` alanı `/giris` ile biter.
- **Çıkışın kaydı.** Komut: `db --sql "SELECT staff_id, ended_at FROM staff_session"`. Aynı satırda `ended_at` doludur.
- **Oturumsuz yönlendirme.** Çıkıştan sonra ana sayfayı aç. Komut: `open /`. `url` alanı `/giris` ile biter.
- **Temizlik.** Komut: `stop`. `files` alanı 6 kanıt dosyasını listeler. Dosyalar `.verify/<çalıştırma>/artifacts/` klasöründe kalır.

## Tuzaklar

- `click` sunucunun yanıtını beklemez. Sonucu `wait-for` ya da `text` ile oku.
- 2 hatalı denemenin mesajı aynıdır. Önceki denemenin mesajını okumamak için her denemeden önce `open /giris` çalıştır.
- Bir kullanıcı adıyla 3 hatalı denemeden sonra doğru parola da "Robot doğrulaması gerekli." mesajını alır. İskelette CAPTCHA ekranı yoktur. Bu kullanıcı adıyla giriş, o çalıştırmada artık sürülemez. Yeni bir `launch` aç.
- Sunucu çerezleri `Secure` işaretiyle gönderir. Chromium bu çerezleri yalnız `http://127.0.0.1` ve `http://localhost` adreslerinde kabul eder. Sürücü `127.0.0.1` kullanır; başka bir ana bilgisayar adı kullanma.
- `manager` yalnız personeli olmayan veritabanında çalışır. İkinci çağrı "Sistemde personel var; ilk yönetici zaten açılmış." mesajıyla kalır.
- Parola 8 – 128 karakterdir. Kısa parolayla `manager` kalır.
- Erişilemedi: CAPTCHA ekranı. Neden: UC-01 PR'ı ekler.
- Erişilemedi: parola değişikliği. Neden: UC-01 PR'ı ekler.
- Erişilemedi: personel ekleme ve pasifleştirme. Neden: UC-01 PR'ı ekler. Bu nedenle "pasif personel giremez" yolu sürücüyle sürülmez.
- Erişilemedi: servis ayarları. Neden: UC-01 PR'ı ekler.
- Erişilemedi: rolün ilk ekranı (atölye panosu, işlerim). Neden: UC-04 ve UC-05 PR'ları ekler. İskelette her rol aynı ana sayfayı görür.

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 04.12.2026 | İlk sürüm: 5 alt özellik, sürücü komutları ve boş veritabanından baştan sona sürme adımları; erişilemeyen 5 yol |
