# Faz 2 · Güvenlik risk değerlendirmesi

> **Durum:** v0.1 taslak · 25.11.2026 · ekip incelemesi bekliyor
>
> Olasılık ve etki puanları öneridir; v1'de olduğu gibi Üye 5 tarafından gözden geçirilip ekip toplantısında kesinleşecek.

## 1. Yöntem

v1 ile aynı yöntem:

1. Sistemin veri akış diyagramı çizildi ve güven sınırları (GS) belirlendi.
2. Korunacak varlıklar listelendi.
3. Her bileşen STRIDE kategorileriyle tarandı: kimlik sahteciliği (S), kurcalama (T), inkâr (R), bilgi sızıntısı (I), hizmet engelleme (D), yetki yükseltme (E).
4. Her tehdide olasılık (O, 1–3) ve etki (E, 1–3) puanı verildi: **Risk = O × E** (1–2 Düşük, 3–4 Orta, 6–9 Yüksek).
5. Tehdit OWASP Top 10 (2021) kategorisiyle eşlendi; tasarım önlemi ve önlemi doğrulayacak test ya da araç belirlendi.

v2'de v1'e göre yeni saldırı yüzeyleri: **oturumsuz müşteri sayfası**, **üç personel rolü**, **fotoğraf yükleme** ve **hukuki kanıt değeri taşıyan kayıtlar** (kabul belgesi, müşteri onayı, servis fişi).

## 2. Veri akış diyagramı ve güven sınırları

```mermaid
flowchart LR
    P(["Personel tarayıcısı"]) -->|"GS-1"| UI["Personel ekranları"]
    M(["Araç sahibinin telefonu"]) -->|"GS-2: oturumsuz, link anahtarı"| MP["Müşteri onay sayfası"]
    UI --> SV["services: doğrulama, yetki, durum geçişleri"]
    MP --> SV
    SV --> RP["repository"]
    RP -->|"GS-3"| DB[("SQLite")]
    SV -->|"GS-3"| FS[("Fotoğraf dosyaları")]
    GH[["GitHub ve PyPI"]] -->|"GS-4: tedarik zinciri"| UI
    D(["Danışman"]) -.->|"GS-5: WhatsApp / SMS, sistem dışı"| M
```

- **GS-1 (personel tarayıcısı ↔ sunucu):** Girdi güvenilmezdir; doğrulama ve yetki denetimi sunucuda, `services` katmanında yapılır.
- **GS-2 (araç sahibinin telefonu ↔ müşteri sayfası):** Oturum yoktur; erişimin tek dayanağı tahmin edilemez link anahtarıdır. Sayfa yalnız o iş emrini gösterir.
- **GS-3 (uygulama ↔ veritabanı ve dosyalar):** Sunucuya doğrudan erişen bir yöneticiye karşı koruma iddia edilmez; veritabanı ve fotoğraf dosyaları depoya girmez.
- **GS-4 (tedarik zinciri):** Dışarıdan gelen kod ve paketler.
- **GS-5 (mesaj kanalı):** Link, danışmanın kendi WhatsApp ya da SMS'iyle gider; sistem bu kanalı denetlemez.

## 3. Korunan varlıklar

| Varlık | Neden önemli |
|---|---|
| Personel parolaları | Sızarsa sisteme yetkisiz giriş yapılır |
| Müşteri adı ve telefonu | Kişisel veri (KVKK) |
| Araç fotoğrafları | Plaka, araç içi eşyalar ve dosya içindeki konum bilgisi kişisel veri taşıyabilir |
| Kabul belgesi, müşteri onayı, servis fişi | Anlaşmazlıkta kanıt; bütünlükleri ve inkâr edilemezlikleri kritik |
| Müşteri link anahtarları | Ele geçen anahtar, iş emrinin ayrıntılarını ve karar verme yetkisini açar |
| Fiyatlar ve tutarlar | Müşteriye gösterilen ve onaylanan tutar değişmemeli |
| Kaynak kod, CI ve bağımlılıklar | Ele geçirilirse tüm sistem etkilenir |

## 4. Tehdit ve risk tablosu

| ID | STRIDE | Tehdit | O | E | Risk | OWASP 2021 | Tasarım önlemi | Doğrulama |
|---|:---:|---|:---:|:---:|:---:|---|---|---|
| **R-01** | S | Parola tahmini ya da kaba kuvvetle başkasının hesabına giriş | 2 | 3 | **6 Yüksek** | A07 | Argon2id; 3 hatalı denemeden sonra CAPTCHA; var olan ve olmayan kullanıcı adına aynı mesaj (FR-01) | TC-01, TC-02, TC-04 |
| **R-02** | S | Müşteri link anahtarının tahmin edilmesi ya da taranması | 1 | 3 | 3 Orta | A01 | `secrets` ile en az 128 bit anahtar; geçersiz, kapanmış ve hiç var olmamış anahtara aynı yanıt; link teslim ya da iptalde kapanır (BR-11, NFR-05) | TC-46, TC-50 |
| **R-03** | I | Linkin üçüncü kişiye iletilmesi (aile grubu, ekran görüntüsü) | 2 | 2 | 4 Orta | A04 | Sayfada en az kişisel veri: müşteri telefonu yok; yalnız o iş emri; link kapanışta geçersiz; karar adla kaydedilir | TC-53, TC-58 |
| **R-04** | E | Teknisyenin başka teknisyenin iş emrine kimlikle erişmesi | 2 | 2 | 4 Orta | A01 | Servis katmanında kaydın sahipliği denetlenir (NFR-04) | TC-41 |
| **R-05** | E | Rolün izin vermediği işlem (teknisyenin fiyat girmesi, danışmanın personel eklemesi) | 2 | 3 | **6 Yüksek** | A01 | Rol denetimi her servis fonksiyonunda; ekranda gizlemek yeterli sayılmaz | TC-07, TC-33, TC-43 |
| **R-06** | E | Pasifleştirilen personelin açık oturumla işlem yapması | 1 | 2 | 2 Düşük | A07 | Her işlemde personelin aktifliği denetlenir | TC-06 |
| **R-07** | T | Onaydan sonra fiyatın değiştirilmesi | 1 | 3 | 3 Orta | A04 | Onaylı kalem kilitli; onay tutarı anlık kopya (BR-10) | TC-35, TC-48 |
| **R-08** | T | Ek işin teşhisten önce, Açık durumda eklenerek müşteri onayının atlatılması | 2 | 2 | 4 Orta | A04 | BR-09'daki boşluk; Faz 1 incelemesinde karara bağlanacak ([YN-01](faz1-incelemesi.md)) | TC-34 |
| **R-09** | T | Kabul belgesinin sonradan değiştirilmesi | 1 | 3 | 3 Orta | A04 | Kayıttan sonra kilit (BR-08) | TC-23 |
| **R-10** | T | Durum makinesinin atlatılması ya da iki sekmeden yarış | 2 | 2 | 4 Orta | A04 | İzin tablosu ve tek koşullu güncelleme (BR-12, NFR-07) | TC-32, TC-39 |
| **R-11** | T | Arama ve form alanlarından SQL enjeksiyonu | 2 | 3 | **6 Yüksek** | A03 | Yalnız ORM ya da parametreli sorgu | TC-16, bandit, kod incelemesi |
| **R-12** | R | Araç sahibinin "ben onaylamadım" demesi | 2 | 2 | 4 Orta | A09 | Onay kaydı: ad, zaman, kanal, onaylanan tutar, link; telefonla alınan kararda kaydeden danışman | TC-48, TC-52 |
| **R-13** | R | Bir işlemi hangi personelin yaptığının bilinmemesi | 1 | 2 | 2 Düşük | A09 | Kişisel hesaplar; durum geçişlerinde yapan kaydı (FR-07) | TC-38 |
| **R-14** | I | Fotoğrafın içindeki konum bilgisinin (EXIF) sızması | 2 | 2 | 4 Orta | A04 | Saklamadan önce konum bilgisi silinir (NFR-12) | TC-26 |
| **R-15** | I | Fotoğraf dosyalarına doğrudan yolla erişim | 1 | 2 | 2 Düşük | A01 | Fotoğraflar uygulama üzerinden, yetki denetimiyle sunulur; dosya adları rastgele | TC-41, TC-53, kod incelemesi |
| **R-16** | I | Hata ekranında yığın izi ve dosya yollarının görünmesi | 3 | 2 | **6 Yüksek** | A05 | `client.showErrorDetails = "none"` (NFR-06) | TC-59 |
| **R-17** | I | Kişisel verinin depoya ya da demoya sızması | 1 | 2 | 2 Düşük | A05 | Yalnız sentetik veri; veritabanı ve fotoğraf klasörü `.gitignore`'da | Veri seti incelemesi |
| **R-18** | D | Büyük ya da çok sayıda dosyayla diskin doldurulması | 2 | 2 | 4 Orta | A04 | Dosya türü ve boyut sınırı; kabul ve bulgu başına fotoğraf sayısı sınırı | TC-27 |
| **R-19** | T | Uzantısı değiştirilmiş zararlı dosyanın yüklenmesi | 1 | 3 | 3 Orta | A04 | Tür uzantıdan değil içerikten denetlenir; görüntü yeniden kodlanarak saklanır (Faz 3 kararı) | TC-27 |
| **R-20** | T | Bilinen açığı olan bir bağımlılığın kullanılması | 2 | 3 | **6 Yüksek** | A06 | Sabit sürümler; CI'da `pip-audit` | CI |
| **R-21** | T | İncelenmemiş kodun `v2` ya da `main`'e girmesi | 1 | 2 | 2 Düşük | A08 | Dal koruma, zorunlu PR ve onay | GitHub ayarı |
| **R-22** | I | Parola ya da bulut sırlarının depoya girmesi | 1 | 3 | 3 Orta | A05 | Sırlar yalnız bulutun sır ayarında; `.streamlit/secrets.toml` `.gitignore`'da; secret scanning | KK-5 |
| **R-23** | D | Bulutta geçici disk nedeniyle kayıt ve fotoğrafların silinmesi | 3 | 2 | **6 Yüksek** | — | Bulutta yalnız demo ve sentetik veri; kalıcı depolama Faz 3 kararı; bilinen kısıt olarak yayın kaydına yazılır | KK-5 |
| **R-24** | I | YZ araçlarına kişisel ya da gizli veri verilmesi | 2 | 2 | 4 Orta | — | İstemlerde yalnız sentetik veri | YZ kullanım belgesi |

## 5. Risk matrisi

| Olasılık ↓ / Etki → | 1 Düşük | 2 Orta | 3 Yüksek |
|---|---|---|---|
| **3 Yüksek** | | R-16, R-23 | |
| **2 Orta** | | R-03, R-04, R-08, R-10, R-12, R-14, R-18, R-24 | R-01, R-05, R-11, R-20 |
| **1 Düşük** | | R-06, R-13, R-15, R-17, R-21 | R-02, R-07, R-09, R-19, R-22 |

Yüksek riskli altı tehdidin (R-01, R-05, R-11, R-16, R-20, R-23) her biri için tasarım önlemi belirlendi ve her önlem bir test senaryosuna, CI kontrolüne ya da yayın kapısına bağlandı. Etkisi yüksek, olasılığı düşük tehditler (R-02, R-07, R-09, R-19, R-22) de test senaryolarıyla doğrulanacak.

## 6. Kabul edilen kalan riskler

- **İmza yok, beyan var (K5):** Kabul, onay ve teslimde kişi adını yazıp beyanı onaylar; bu, ıslak ya da elektronik imza kadar güçlü bir kanıt değildir.
- **Link iletilebilir:** Link sahibinin kimliği doğrulanmaz; linke sahip olan karar verebilir. Sayfada en az kişisel veri tutularak etkisi sınırlanır.
- **Sunucuya doğrudan erişim:** Sunucuya erişimi olan biri veritabanını ve fotoğrafları değiştirebilir; ders kapsamında buna karşı kriptografik koruma uygulanmaz.
- **Tam denetim izi yok:** Yalnız durum geçişleri ve onay kayıtları tutulur; alan düzeyinde değişiklik geçmişi yoktur.
- **KVKK:** Demo sentetik veriyle yapılır. Gerçek kullanımda aydınlatma metni ve iletişim izni süreci ayrıca gerekir; MVP kapsamı dışındadır.
- **HTTPS:** Yerel kurulumda trafik şifrelenmez; bulut yayını HTTPS üzerindendir.

## 7. Proje riskleri

| ID | Risk | O | E | Önlem |
|---|---|:---:|:---:|---|
| P-01 | v2 kapsamının v1'den geniş olması (7 use case, 3 rol, müşteri sayfası) ve kalan sürenin yetmemesi | 3 | 3 | Must dışı her şey MVP dışı (K8); kapı bazlı plan; use case bağımlılık sırası; UC-05 ve UC-06 arayüzlerinin erken sabitlenmesi |
| P-02 | Üyelerin geç katılması (v1'de beş use case'i sahibi dışında biri geliştirdi) | 2 | 3 | Faz 3'ten önce herkesin organizasyona eklenmesi; bir hafta içinde ilk PR'ı açılmayan use case'in yeniden atanması ([ekip-ve-roller.md](../faz1/ekip-ve-roller.md)) |
| P-03 | Streamlit'in kamera, dosya yükleme, mobil düzen ve oturumsuz sayfa konusundaki sınırları | 2 | 2 | Faz 3 başında bu dört konuda küçük bir deneme (spike); imza yerine beyan (K5) |
| P-04 | Kullanılabilirlik testine gerçek kullanıcı bulunamaması | 2 | 2 | Rol kartıyla katılımcı; bu durumun raporda belirtilmesi (test planında yazılı) |
| P-05 | Streamlit'te sistem testinin otomatikleştirilmesinin zor olması | 2 | 2 | İş mantığı `services`'te; `AppTest` ve elle senaryo |
| P-06 | YZ ile üretilen kodun doğrulanmadan birleşmesi | 2 | 3 | KK-3 kod incelemesi ve CI |

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 25.11.2026 | İlk taslak: veri akışı, 7 varlık, 24 tehdit, risk matrisi, kalan riskler, 6 proje riski |
