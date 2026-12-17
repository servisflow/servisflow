# Faz 2 · Güvenlik risk değerlendirmesi

> **Durum:** v0.6 taslak · 07.12.2026 · biçimsel modelde D6 eklendi (UC-06: onay isteğini geri çekme) · ekip incelemesi bekliyor
>
> Olasılık ve etki puanları öneridir; v1'de olduğu gibi Üye 5 tarafından gözden geçirilip ekip toplantısında kesinleşecek.

## 1. Yöntem

v1 ile aynı yöntem:

1. Sistemin veri akış diyagramı çizildi ve güven sınırları (GS) belirlendi.
2. Korunacak varlıklar listelendi.
3. Her bileşen STRIDE kategorileriyle tarandı: kimlik sahteciliği (S), kurcalama (T), inkâr (R), bilgi sızıntısı (I), hizmet engelleme (D), yetki yükseltme (E).
4. Her tehdide olasılık (O, 1–3) ve etki (E, 1–3) puanı verildi: **Risk = O × E** (1–2 Düşük, 3–4 Orta, 6–9 Yüksek).
5. Tehdit OWASP Top 10 (2021) kategorisiyle eşlendi; tasarım önlemi ve önlemi doğrulayacak test ya da araç belirlendi.

Doğrulama sütunu, [doğrulama çerçevesindeki](dogrulama-cercevesi.md) katmanı ve aracı yazar: 1 kod tabanı, 2 statik analiz ve test, 3a sürücü ve özellik haritası, 3b TLA+ modeli, 5 insan. Değişmezler (D1 – D6) çerçevenin 3.7. bölümündedir.

v2'de v1'e göre yeni saldırı yüzeyleri: **tarayıcıda çalışan ayrı bir ön yüz ve JSON API** (oturum çerezi, CSRF, XSS), **oturumsuz müşteri sayfası**, **üç personel rolü**, **fotoğraf yükleme** ve **kanıt değeri taşıyan kayıtlar** (kabul belgesi, müşteri onayı, servis fişi).

## 2. Veri akış diyagramı ve güven sınırları

```mermaid
flowchart LR
    P(["Personel tarayıcısı: React ön yüz"]) -->|"GS-1: oturum çerezi ve CSRF başlığı"| API["FastAPI: personel uç noktaları"]
    M(["Araç sahibinin telefonu: müşteri sayfası"]) -->|"GS-2: oturumsuz, link anahtarı"| PUB["FastAPI: müşteri uç noktaları"]
    API --> SV["services: doğrulama, yetki, durum geçişleri"]
    PUB --> SV
    SV --> RP["repository"]
    RP -->|"GS-3"| DB[("SQLite: kayıtlar ve fotoğraflar")]
    GH[["GitHub, PyPI ve npm"]] -->|"GS-4: tedarik zinciri"| API
    D(["Danışman"]) -.->|"GS-5: WhatsApp / SMS, sistem dışı"| M
```

- **GS-1 (personel tarayıcısı ↔ API):** Ön yüz ile API aynı adresten sunulur (ADR-017). Tarayıcıdan gelen her şey güvenilmezdir; doğrulama Pydantic şemalarında ve `services` katmanında, yetki denetimi `services` katmanında yapılır. Oturum çerezle taşınır; durumu değiştiren istekler CSRF denetiminden geçer (ADR-016).
- **GS-2 (araç sahibinin telefonu ↔ müşteri uç noktaları):** Oturum yoktur; erişimin tek dayanağı tahmin edilemez link anahtarıdır. Uç noktalar yalnız o iş emrini döndürür.
- **GS-3 (uygulama ↔ veritabanı):** Kayıtlar ve fotoğraflar SQLite'tadır (ADR-012). Sunucuya doğrudan erişen bir yöneticiye karşı koruma iddia edilmez; veritabanı dosyası depoya girmez.
- **GS-4 (tedarik zinciri):** Dışarıdan gelen kod ve Python ile npm paketleri.
- **GS-5 (mesaj kanalı):** Link, danışmanın kendi WhatsApp ya da SMS'iyle gider; sistem bu kanalı denetlemez.

## 3. Korunan varlıklar

| Varlık | Neden önemli |
|---|---|
| Personel parolaları ve oturum anahtarları | Sızarsa sisteme yetkisiz giriş yapılır |
| Müşteri adı ve telefonu | Kişisel veri (KVKK) |
| Araç fotoğrafları | Plaka, araç içi eşyalar ve dosya içindeki konum bilgisi kişisel veri taşıyabilir |
| Kabul belgesi, müşteri onayı, servis fişi | Anlaşmazlıkta kanıt; bütünlükleri ve inkâr edilemezlikleri kritik |
| Müşteri link anahtarları | Ele geçen anahtar, iş emrinin ayrıntılarını ve karar verme yetkisini açar |
| Fiyatlar ve tutarlar | Müşteriye gösterilen ve onaylanan tutar değişmemeli |
| Kaynak kod, CI ve bağımlılıklar | Ele geçirilirse tüm sistem etkilenir |

## 4. Tehdit ve risk tablosu

| ID | STRIDE | Tehdit | O | E | Risk | OWASP 2021 | Tasarım önlemi | Doğrulama |
|---|:---:|---|:---:|:---:|:---:|---|---|---|
| **R-01** | S | Parola tahmini ya da kaba kuvvetle başkasının hesabına giriş | 2 | 3 | **6 Yüksek** | A07 | Argon2id; 3 hatalı denemeden sonra CAPTCHA; var olan ve olmayan kullanıcı adına aynı mesaj (FR-01) | 2 test (aynı mesaj, CAPTCHA eşiği) · 3a `giris-ve-personel` |
| **R-02** | S | Müşteri link anahtarının tahmin edilmesi ya da taranması | 1 | 3 | 3 Orta | A01 | `secrets` ile 256 bit anahtar; geçersiz, kapanmış ve hiç var olmamış anahtara aynı yanıt; linkte onay teslimde kapanır, link teslimden 30 gün sonra ya da iptalde geçersizleşir (BR-11, ADR-022, NFR-05) | 2 bandit B311, API testi (aynı yanıt) · 3a `ek-is-onayi` |
| **R-03** | I | Linkin üçüncü kişiye iletilmesi (aile grubu, ekran görüntüsü) | 2 | 2 | 4 Orta | A04 | Sayfada en az kişisel veri: müşteri telefonu yok; yalnız o iş emri; link teslimden 30 gün sonra geçersiz; karar adla ve imzayla kaydedilir | 2 test (sayfa içeriği, kapanış sonrası link) · 3a `ek-is-onayi` |
| **R-04** | E | Teknisyenin başka teknisyenin iş emrine kimlikle erişmesi | 2 | 2 | 4 Orta | A01 | Servis katmanında kaydın sahipliği denetlenir (NFR-04) | 2 test (kayıt sahipliği) · 5 kod incelemesi |
| **R-05** | E | Rolün izin vermediği işlem (teknisyenin fiyat girmesi, danışmanın personel eklemesi) | 2 | 3 | **6 Yüksek** | A01 | Rol denetimi her servis fonksiyonunda; ön yüzde gizlemek yeterli sayılmaz (ADR-009) | 1 `PERMISSIONS` · 2 test (her hücre; tablo dışı servis fonksiyonu) |
| **R-06** | E | Pasifleştirilen personelin açık oturumla işlem yapması | 1 | 2 | 2 Düşük | A07 | Her istekte personelin aktifliği denetlenir; pasifleştirmede açık oturumları kapatılır | 2 test (pasif personelin oturumu) |
| **R-07** | T | Onaydan sonra fiyatın değiştirilmesi | 1 | 3 | 3 Orta | A04 | Onaylı kalem kilitli; onay tutarı anlık kopya (BR-10) | 2 test (onaylı kalem kilidi, anlık kopya) · 3b D3 |
| **R-08** | T | Ek işin teşhisten önce, Açık durumda eklenerek müşteri onayının atlatılması | 2 | 2 | 4 Orta | A04 | BR-09'daki boşluk; Faz 1 incelemesinde karara bağlanacak ([YN-01](faz1-incelemesi.md)) | 2 test (BR-09 kararından sonra) |
| **R-09** | T | Kabul belgesinin sonradan değiştirilmesi | 1 | 3 | 3 Orta | A04 | Kayıttan sonra kilit (BR-08) | 2 test (kabul belgesi kilidi) |
| **R-10** | T | Durum makinesinin atlatılması ya da iki sekmeden yarış | 2 | 2 | 4 Orta | A04 | İzin tablosu ve tek koşullu güncelleme (BR-12, NFR-07, ADR-010) | 1 `transition()` · 2 mimari test · 3b D1, D4 |
| **R-11** | T | Arama ve form alanlarından SQL enjeksiyonu | 2 | 3 | **6 Yüksek** | A03 | Yalnız ORM ya da parametreli sorgu | 2 bandit B608, test (enjeksiyon girdisi) |
| **R-12** | R | Araç sahibinin "ben onaylamadım" demesi | 2 | 2 | 4 Orta | A09 | Onay kaydı: ad, zaman, kanal, onaylanan tutar, link; telefonla alınan kararda kaydeden danışman | 2 test (onay kaydının alanları) · 3a `ek-is-onayi` |
| **R-13** | R | Bir işlemi hangi personelin yaptığının bilinmemesi | 1 | 2 | 2 Düşük | A09 | Kişisel hesaplar; durum geçişlerinde yapan kaydı (FR-07) | 2 test (geçişin zamanı ve yapanı) |
| **R-14** | I | Fotoğrafın içindeki konum bilgisinin (EXIF) sızması | 2 | 2 | 4 Orta | A04 | Saklamadan önce tüm meta veri atılır (NFR-12, ADR-012) | 2 test (EXIF'inde GPS olan örnek dosya) |
| **R-15** | I | Fotoğraflara yetkisiz erişim | 1 | 2 | 2 Düşük | A01 | Fotoğraflar veritabanında; yalnız yetki denetimli personel uç noktasıyla ya da ilgili link anahtarıyla okunur (ADR-012) | 2 test (yetki ve link anahtarıyla okuma) |
| **R-16** | I | API hata yanıtında yığın izi ya da iç bilgi görünmesi | 2 | 2 | 4 Orta | A05 | Genel hata işleyicisi yalnız genel mesaj döner; ayrıntı yalnız sunucu günlüğüne yazılır; hata ayıklama modu kapalı (NFR-06) | 2 API testi (hata yanıtının şeması) |
| **R-17** | I | Kişisel verinin depoya ya da demoya sızması | 1 | 2 | 2 Düşük | A05 | Yalnız sentetik veri; veritabanı dosyası `.gitignore`'da | 5 veri seti incelemesi |
| **R-18** | D | Büyük ya da çok sayıda dosyayla depolamanın doldurulması | 2 | 2 | 4 Orta | A04 | İstek boyutu, dosya türü ve boyut sınırı; kabul ve bulgu başına fotoğraf sayısı sınırı | 2 test (boyut ve sayı sınırı) |
| **R-19** | T | Uzantısı değiştirilmiş zararlı dosyanın yüklenmesi | 1 | 3 | 3 Orta | A04 | Tür içerikten denetlenir; görüntü yeniden kodlanarak saklanır (ADR-012) | 2 test (uzantısı değiştirilmiş dosya) |
| **R-20** | T | Bilinen açığı olan bir bağımlılığın kullanılması | 2 | 3 | **6 Yüksek** | A06 | Sabit sürümler ve kilit dosyaları; CI'da `pip-audit` ve `npm audit` | 2 `pip-audit`, `npm audit` |
| **R-21** | T | İncelenmemiş kodun `v2` ya da `main`'e girmesi | 1 | 2 | 2 Düşük | A08 | Dal koruma, zorunlu PR ve onay | GitHub dal koruma ayarı |
| **R-22** | I | Parola ya da yayın sırlarının depoya girmesi | 1 | 3 | 3 Orta | A05 | Sırlar yalnız ortam değişkenlerinde; `.env` `.gitignore`'da; secret scanning | GitHub secret scanning · KK-5 |
| **R-23** | D | Yayın ortamında kalıcı disk yoksa kayıt ve fotoğrafların silinmesi | 3 | 2 | **6 Yüksek** | — | Yayında yalnız demo ve sentetik veri; yayın ortamı Faz 4 kararı; bilinen kısıt olarak yayın kaydına yazılır | KK-5 |
| **R-24** | I | YZ araçlarına kişisel ya da gizli veri verilmesi | 2 | 2 | 4 Orta | — | İstemlerde yalnız sentetik veri | 5 veri seti incelemesi |
| **R-25** | T | Siteler arası istek sahteciliği (CSRF): personel oturumu açıkken başka bir sitenin personel adına istek göndermesi | 2 | 3 | **6 Yüksek** | A01 | Çerez `SameSite=Strict`; durumu değiştiren her istekte CSRF başlığı denetimi (ADR-016) | 1 `SameSite=Strict` · 2 test (durumu değiştiren her yol) |
| **R-26** | T | Siteler arası betik çalıştırma (XSS): müşteri adı, şikâyet ya da bulgu notu üzerinden ön yüzde betik çalıştırılması | 2 | 3 | **6 Yüksek** | A03 | React metni kaçışlayarak basar; `dangerouslySetInnerHTML` ESLint kuralıyla yasak; içerik güvenlik politikası (CSP) başlığı | 2 ESLint `react/no-danger`, test · 3a XSS girdisiyle sürücü denetimi |
| **R-27** | S | Oturum çerezinin çalınması ya da süresiz kalması | 1 | 3 | 3 Orta | A07 | Çerez `HttpOnly` ve `Secure`; oturum anahtarı veritabanında özetiyle saklanır; süre sınırı; çıkışta ve pasifleştirmede geçersiz (ADR-016) | 2 test (çerez özellikleri, çıkış, süre) |
| **R-28** | I | Yanlış CORS ayarıyla başka kökenlerin API'yi okuyabilmesi | 1 | 2 | 2 Düşük | A05 | Ön yüz ve API aynı kökenden sunulur; CORS ara katmanı eklenmez (ADR-017) | 1 tek köken (ADR-017) · 2 test |
| **R-29** | T | Zararlı ya da ele geçirilmiş bir npm veya PyPI paketinin kuruluma girmesi | 1 | 3 | 3 Orta | A08 | Az bağımlılık; kilit dosyasıyla kurulum (`npm ci`); yeni bağımlılık PR'da gerekçesiyle eklenir | 2 `npm ci`, `npm audit` · 5 kod incelemesi (gerekçe) |
| **R-30** | I | Müşteri linkinin arkasındaki fatura PDF'inde alıcının maskesiz TCKN'si ya da VKN'si: link iletilirse ya da sızarsa numara teslimden sonra 30 gün açıktır | 2 | 3 | **6 Yüksek** | A01 | Sayfada numara maskeli (BR-20); PDF yalnız fatura varsa ve yalnız kendi link anahtarıyla açılır; link teslimden 30 gün sonra, iptalde hemen geçersiz (ADR-022); PDF yanıtı `Cache-Control: private, no-store` ve `Referrer-Policy: no-referrer` alır; anahtar erişim günlüğünde maskeli (ADR-011); numara sunucu günlüğüne yazılmaz (NFR-17) | 2 API testi (süre sınırı, iptal, başka linkin faturası, yanıt başlıkları), günlük taraması · 3a müşteri sayfası özellik dosyası |
| **R-31** | I | Kaybolan ya da çalınan teknisyen telefonunda kalan veri: kuyruktaki fotoğraflar, bulgu notları, iş listesi | 2 | 2 | 4 Orta | A04 | Kuyrukta fiyat, tutar, müşteri telefonu ve TCKN yok (BR-23 yalnız bulgu, sayaç ve "yapıldı" taşır); kuyruk personel kimliğine bağlıdır, başka personelin oturumu gönderemez; çıkışta gönderilmemiş öğe varsa uyarı; yönetici personeli pasifleştirince oturum biter ve sunucu o personelin öğelerini reddeder (ADR-019) | 2 test (başka personelin öğesi, pasif personelin öğesi) · 3a sürücüde teknisyen yanıtında kişisel veri denetimi |
| **R-32** | T | Bayat bir öğenin geç gönderilmesi: telefon çevrimdışıyken iş emri başka teknisyene geçer, iptal edilir ya da teslim edilir; kuyruktaki bulgu, sayaç ya da "yapıldı" sonra gelir | 2 | 3 | **6 Yüksek** | A04 | Sunucu son karar vericidir: her öğede atamayı, durumu ve kuralı kendi kaydından denetler (KT-5, KT-5a); öğe atama kimliği taşır ve kimlik güncel atamanın kimliği değilse reddedilir, iş aynı teknisyene dönse de (KT-5 sütun 2); kaydedilmiş anahtar tek etki, reddedilmiş anahtar yeniden değerlendirilir ve "Başarılı" almaz (KT-5 sütun 1); iş başka teknisyene geçince, iptalde ya da sayaç durumundan çıkınca sunucu çalışan sayacı duraklatır (BR-24); durum geçişi çevrimdışı yapılamaz; reddedilen öğe nedeniyle telefonda kalır, kendiliğinden uygulanmaz ya da silinmez; zamanı geleceğe ya da iş emrinin açılışından öncesine düşen öğe reddedilir (ADR-019) | 2 KT-5 testleri ve [doğrulama çerçevesi](dogrulama-cercevesi.md) Bölüm 3.7'deki UC-14 testleri · 3a sürücüde ağ kesilerek senaryo · 3b biçimsel model denetimi (depo dışında; Ç1 – Ç6 ve Y1 tutar) |

## 5. Risk matrisi

| Olasılık ↓ / Etki → | 1 Düşük | 2 Orta | 3 Yüksek |
|---|---|---|---|
| **3 Yüksek** | | R-23 | |
| **2 Orta** | | R-03, R-04, R-08, R-10, R-12, R-14, R-16, R-18, R-24, R-31 | R-01, R-05, R-11, R-20, R-25, R-26, R-30, R-32 |
| **1 Düşük** | | R-06, R-13, R-15, R-17, R-21, R-28 | R-02, R-07, R-09, R-19, R-22, R-27, R-29 |

Yüksek riskli dokuz tehdidin (R-01, R-05, R-11, R-20, R-23, R-25, R-26, R-30, R-32) her biri için tasarım önlemi belirlendi ve her önlem bir katmana bağlandı: koda, teste, CI kontrolüne ya da yayın kapısına. Etkisi yüksek, olasılığı düşük tehditler (R-02, R-07, R-09, R-19, R-22, R-27, R-29) de testlerle, modelle ya da kod incelemesiyle doğrulanacak. v0.1'de yüksek olan R-16, FastAPI'nin varsayılan olarak yığın izi göstermemesi nedeniyle orta riske indi.

## 6. Kabul edilen kalan riskler

- **Çizilen imza (BR-22, ADR-021):** Kabul, link onayı ve teslimde kişi adını yazar, beyanı onaylar ve imzasını çizer. İmza meta verisiz saklanır ve değişmez; ama ıslak ya da nitelikli elektronik imza kadar güçlü bir kanıt değildir. Telefonla verilen kararda imza yoktur.
- **Fatura PDF'i 30 gün açık (R-30, ADR-022):** Fatura, alıcının numarasını maskesiz ister; linke sahip olan kişi PDF'i teslimden sonra 30 gün açabilir.
- **Telefon tarayıcısının deposu (R-31):** Uygulama kuyruğu şifrelemez; telefonun kilidi ve tarayıcının kendi korumasıyla sınırlıdır. Tarayıcı, uzun süre açılmayan sitenin verisini silebilir.
- **Link iletilebilir:** Link sahibinin kimliği doğrulanmaz; linke sahip olan karar verebilir. Sayfada en az kişisel veri tutularak etkisi sınırlanır.
- **Link anahtarı düz metin saklanır (ADR-011):** Veritabanı sızarsa açık iş emirlerinin linkleri görünür.
- **Sunucuya doğrudan erişim:** Sunucuya erişimi olan biri veritabanını değiştirebilir; ders kapsamında buna karşı kriptografik koruma uygulanmaz.
- **Tam denetim izi yok:** Yalnız durum geçişleri ve onay kayıtları tutulur; alan düzeyinde değişiklik geçmişi yoktur.
- **KVKK:** Demo sentetik veriyle yapılır. Gerçek kullanımda aydınlatma metni ve iletişim izni süreci ayrıca gerekir; MVP kapsamı dışındadır.
- **HTTPS:** Yerel geliştirmede trafik şifrelenmez; yayın HTTPS üzerinden yapılır.

## 7. Proje riskleri

| ID | Risk | O | E | Önlem |
|---|---|:---:|:---:|---|
| P-01 | v2 kapsamının v1'den geniş olması (7 use case, 3 rol, müşteri sayfası, ayrı ön yüz) ve kalan sürenin yetmemesi | 3 | 3 | Kapsam Figma tasarımıdır (K9; K8 kalktı) ve 14 use case'e çıktı; use case'ler kodlanmış çekirdeği genişletir; çevrimdışı çalışma (UC-14) biçimsel model denetiminden sonra başlar; use case sırası ekip kararıdır; kapı bazlı plan; use case bağımlılık sırası; ortak iskelet ve tasarım sistemi bileşenlerinin önce kurulması |
| P-02 | Üyelerin geç katılması (v1'de beş use case'i sahibi dışında biri geliştirdi) | 2 | 3 | Faz 3'ten önce herkesin organizasyona eklenmesi; bir hafta içinde ilk PR'ı açılmayan use case'in yeniden atanması ([ekip-ve-roller.md](../faz1/ekip-ve-roller.md)) |
| P-03 | Ekibin React, TypeScript ve FastAPI deneyiminin az olması | 3 | 3 | İskelet PR'ında örnek bir uç nokta ve örnek bir ekran; tasarım sistemi bileşenlerinin hazır gelmesi; kod incelemesinde deneyimli üyeyle eşleştirme |
| P-04 | Kullanılabilirlik testine gerçek kullanıcı bulunamaması | 2 | 2 | Rol kartıyla katılımcı; bu durumun raporda belirtilmesi (test planında yazılı) |
| P-05 | Sürücünün ve özellik haritasının kurulum ve bakım yükü | 2 | 2 | İş kuralları `services`'te test edilir; sürücü iskelet PR'ında 1 kez kurulur ve deterministik kısmı taşır; harita her faz sonunda `maintain-verification-skill` ile güncellenir |
| P-06 | YZ ile üretilen kodun doğrulanmadan birleşmesi | 2 | 3 | KK-3: CI, kodu yazmayan doğrulayıcının raporu ve kanıtı, ekip üyesi onayı ([doğrulama çerçevesi](dogrulama-cercevesi.md)) |

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 25.11.2026 | İlk taslak: veri akışı, 7 varlık, 24 tehdit, risk matrisi, kalan riskler, 6 proje riski |
| v0.2 | 25.11.2026 | Arayüz yığını FastAPI + React oldu: veri akışı yeniden çizildi; CSRF, XSS, oturum çerezi, CORS ve paket tedarik zinciri için R-25 – R-29 eklendi; R-15 fotoğrafların veritabanında saklanmasına (ADR-012), R-16 ve R-22 yeni yığına göre güncellendi; P-03 ve P-05 yenilendi |
| v0.3 | 04.12.2026 | Doğrulama sütunu TC numaraları yerine [doğrulama çerçevesindeki](dogrulama-cercevesi.md) katmana ve araca bağlandı; P-05 ve P-06'nın önlemleri çerçeveye göre güncellendi |
| v0.4 | 06.12.2026 | Kapsam genişlemesi ([gereksinimler](../faz1/gereksinimler.md), K9): K5 (imza yok) ve K8 (Should dışı) kalktığı için kalan risklerdeki imza maddesi ve P-01'in önlemi güncel kararlarla değişti. R-02 ve R-03 linkin teslimden sonra 30 gün açık kalmasına göre güncellendi (ADR-022). R-30 (fatura PDF'inde maskesiz numara), R-31 (kaybolan telefondaki kuyruk) ve R-32 (bayat öğenin geç gönderilmesi; ADR-019, KT-5) eklendi; risk matrisi ve kalan riskler güncellendi |
| v0.5 | 06.12.2026 | R-32'nin önlemi, çevrimdışı modelin bulduğu üç düzeltmeye bağlandı: reddedilmiş anahtar "Başarılı" almaz, öğe atama kimliği taşır, sunucu sayacı kendisi duraklatır ([gereksinimler](../faz1/gereksinimler.md) v0.7, ADR-019) |
| v0.6 | 07.12.2026 | Biçimsel modele D6 eklendi (yazılan karar, karar verenin gördüğü fiyat içindir; UC-06'da onay isteğini geri çekme ile geldi): D1 – D5 anan satırlar D1 – D6 oldu |
