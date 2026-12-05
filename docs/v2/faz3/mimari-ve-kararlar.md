# Faz 3 · Mimari seçenekler ve teknik kararlar

> **Durum:** v0.5 taslak · 05.12.2026 · ADR-010'a durumu değiştiren isteğin yazma kilidi eklendi · ekip incelemesi bekliyor
>
> Karar kayıtları v1'deki gibi Nygard'ın ADR biçiminin sadeleştirilmiş hâlidir: bağlam, karar, reddedilen seçenek, sonuç. v1'in ADR-001 – ADR-008'i ([v1 Faz 3 Raporu](../../Faz3_Raporu.md), Bölüm 2.2) iş kuralları için geçerlidir; v2'de değişenler aşağıda "güncelleme" olarak yazıldı, yeni kararlar ADR-009'dan devam eder. Fonksiyon imzaları ve API yolları [servis-arayuzleri.md](servis-arayuzleri.md)'de, tablolar [veri-semasi.md](veri-semasi.md)'de.

## 1. Mimari seçenekler

v2, v1'den farklı ihtiyaçlar getirdi: üç rol, telefonda kullanılan teknisyen ekranları, oturumsuz ve mobil bir müşteri sayfası, fotoğraf yükleme ve koda taşınması gereken bir tasarım sistemi (ServisFlow DS v0.1). Arka uçtaki iş kuralları, veritabanı ve kalite araçları her seçenekte aynıdır; seçenekler arayüz katmanında ayrışır.

| Kriter | A. Streamlit | B. Python + HTML şablonları (Django ya da FastAPI ile) | C. FastAPI + React |
|---|---|---|---|
| Tasarım sistemine uyum | Düşük: yalnız tema renkleri, köşe ve yazı | Yüksek: token'lar CSS değişkeni, bileşenler şablon | En yüksek: token'lar CSS değişkeni, bileşenler React bileşeni |
| Teknisyen ve müşteri ekranları (telefon) | Yaklaşık | İyi | İyi |
| Ekibin öğrenme yükü | Yok | Orta: HTML ve CSS, bir çatı | Yüksek: TypeScript, React, FastAPI; iki uygulama |
| v1'den devralınan | Kalite altyapısı ve arayüz deneyimi | Kalite altyapısı | Kalite altyapısı |
| Ek güvenlik işi | Az | Oturum ve form güvenliği (CSRF) | Oturum çerezi, CSRF, XSS, paket tedarik zinciri |
| Süre | En kısa | Orta | En uzun |
| **Karar** | Reddedildi | Reddedildi | **Seçildi** |

**Gerekçe (ekip kararı, 25.11.2026):** Tasarım sisteminin koda birebir girmesi ve teknisyen ile müşteri ekranlarının telefonda iyi çalışması öncelik olarak seçildi. A, tasarım sisteminin büyük kısmını belge düzeyinde bırakıyordu. C'nin bedeli öğrenme yükü ve süredir (proje riskleri P-01 ve P-03) ve getirdiği ek güvenlik yüzeyidir (R-25 – R-29). Bu bedeller ADR-015 – ADR-018 ve kodlama planındaki iskelet adımıyla sınırlanır. Bu belgenin v0.1 taslağında A seçilmişti; commit edilmeden önce karar C olarak değişti.

## 2. v1 kararlarının güncellemeleri

**ADR-001 güncellemesi · Katmanlı yapı.**
*Karar:* Streamlit ekranlarının (`ui`) yerini FastAPI uç noktaları (`src/servisflow/api/`) ve ayrı bir ön yüz (`frontend/`) alır. Kurallar: `api` yalnız `services`'i çağırır ve iş kuralı içermez; `services` web çatısını içe aktarmaz; ön yüz yalnız API'yi çağırır. *Sonuç:* Kapsama ölçümü artık `api` katmanını da içerir (NFR-02); `services` v1'deki gibi web olmadan test edilir.

**ADR-003 güncellemesi · Para, miktar ve KDV.**
*Bağlam:* v2'de miktar ve süre ondalıklı, KDV kalem bazında (BR-02, BR-03). *Karar:* Birim fiyat ve saat ücreti kuruş tamsayı (tam TL × 100). Miktar ve süre **yüzde birlik tamsayı** saklanır (`quantity_x100`: 1,5 saat → 150). Hesap yalnız tamsayıyla yapılır; yarım yukarı yuvarlama pozitif sayılarda `(a + 50) // 100` biçimindedir: matrah = `(quantity_x100 × unit_price_kurus + 50) // 100`, KDV = `(matrah × oran + 50) // 100`. API'ye gelen değer `Decimal` olarak alınır ve iki ondalıktan fazlası reddedilir; ön yüz tutarı yalnız gösterir, hesaplamaz. *Reddedilen:* `float`; ara hesapta `Decimal` (tamsayıyla aynı sonucu verir). *Sonuç:* BR-03'teki örnekler bu formüllerle hesaplanır. Tutar fonksiyonlarını özellik tabanlı testler (Hypothesis) denetler.

**ADR-006 güncellemesi · Kimlik doğrulama ve personel.**
*Karar:* v1'in giriş kuralları korunur (Argon2id, 3 hatalı denemeden sonra kendi sunucumuzda üretilen CAPTCHA, `LoginAttempt` üzerinden sayım, sahte özetle sabit süre). `User` tablosu `staff` olur: ad, kullanıcı adı, rol, aktiflik, "parola değişmeli" bayrağı. İlk yönetici yerelde kurulum betiğiyle, yayında ortam değişkenlerinden oluşturulur. Oturumun nasıl taşındığı ADR-016'dadır. Personel her istekte veritabanından yeniden okunur; pasifse istek reddedilir (R-06).

**ADR-007 güncellemesi · Hata gösterimi.**
*Karar:* `ServisFlowError` türleri FastAPI hata işleyicisiyle JSON yanıta çevrilir: `ValidationError` → 400, `AuthenticationError` → 401, `PermissionDeniedError` → 403, `NotFoundError` → 404, `ConflictError` → 409; gövde `{"message": "<Türkçe mesaj>"}`. Hata bir istek alanına aitse gövdede `field` (ör. `plate`, `owner.phone`) de bulunur; ön yüz mesajı o alanın altında gösterir. Tekil bir değer zaten kayıtlıysa (`DuplicateError`, `ConflictError`'ın alt türü) gövdede var olan kaydın kimliği `existing_id` de bulunur; ön yüz o kayda bağlantı gösterir (FR-04). İki alan da istemcinin gönderdiği veriden ya da personelin zaten erişebildiği kayıttan gelir. Diğer her hata 500 ve genel mesajla döner; ayrıntı yalnız sunucu günlüğüne yazılır; hata ayıklama modu yayında kapalıdır. Ön yüz mesajı olduğu gibi gösterir. *Sonuç:* API testleri hata yanıtının şemasını sabitler ([doğrulama çerçevesi](../faz2/dogrulama-cercevesi.md), Bölüm 3.2).

**ADR-008 güncellemesi · Süreç.**
*Karar:* İş dalları `v2`'den açılır ve PR'la `v2`'ye birleşir; kurallar [kalite kapıları](../faz2/kalite-kapilari.md) Bölüm 4'te. CI'da arka uç ve ön yüz için iki ayrı iş vardır.

## 3. Yeni kararlar

**ADR-009 · Rol ve sahiplik denetimi servis katmanında.**
*Bağlam:* Üç rol var; yetkisiz işlem yüksek risk (R-04, R-05). *Karar:* `services/access.py` içinde `Role` (`manager`, `advisor`, `technician`), `Action` ve gereksinimlerdeki rol ve yetki matrisinin birebir kodu olan `PERMISSIONS: dict[Action, frozenset[Role]]`. API'deki `current_actor` bağımlılığı oturumdan bir `Actor` kurar; personel ekranlarına hizmet eden her servis fonksiyonu `actor` alır ve ilk iş `require(actor, Action.X)` çağırır. Teknisyen fonksiyonları ayrıca iş emrinin `technician_id`'sinin `actor.staff_id` olduğunu denetler. Ön yüz, düğmeleri göstermek için aynı matrisin bir kopyasını `GET /api/auth/me` yanıtından alır; bu yalnız görünüm içindir. *Reddedilen:* Yetkiyi ön yüzde ya da yalnız API yolu düzeyinde denetlemek. *Sonuç:* Bir test `PERMISSIONS` tablosunu dolaşarak her hücreyi denetler. Tabloda olmayan bir servis fonksiyonu varsa test kalır.

**ADR-010 · İş emri durum makinesi.**
*Bağlam:* 16 izinli geçiş; iki sekmeden aynı geçiş (R-10). *Karar:* `services/workflow.py` içinde `TRANSITIONS: dict[tuple[Status, Status], frozenset[Role | SYSTEM]]`. Tek giriş noktası `transition(session, clock, actor, work_order_id, to_status, reason=None)`: izin tablosunu denetler, sonra tek koşullu güncelleme yapar (`UPDATE work_order SET status = :to WHERE id = :id AND status = :from`) ve aynı işlemde `status_change` kaydı ekler. Etkilenen satır 0 ise: iş emri zaten hedef durumdaysa değişiklik yapmadan başarılı sayılır (idempotent), değilse `ConflictError`. Sistem geçişleri (onay sonrası, kapanış) aynı fonksiyonu `SYSTEM` aktörüyle çağırır. Geçiş öncesi koşullar (ör. YN-02'deki "önerildi kalem varken İşlemde'ye geçilemez") ayrı bir `GUARDS` tablosunda tutulur. Koşullar okunarak denetlenir; durumu değiştiren her API isteği işlemini `BEGIN IMMEDIATE` ile açar ve SQLite'ın yazma kilidini commit'e kadar tutar (`api/deps.py`). Böylece denetim ile yazma arasına başka bir istek giremez. *Reddedilen:* Önce okuyup sonra yazmak (yarış durumu); durum sınıfları (8 durum için fazla yapı). *Sonuç:* `transition()` testleri; `status` alanına başka bir yerden yazan kodu bulan mimari test; yazma kilidini ve eş zamanlı istekleri denetleyen API testleri ([doğrulama çerçevesi](../faz2/dogrulama-cercevesi.md), Bölüm 3.2); TLA+ modeli (değişmez D1 ve D4). Yazan istekler sırayla çalışır; bekleme süresi sürücünün 5 saniyelik varsayılanıdır.

**ADR-011 · Müşteri linki ve oturumsuz sayfa.**
*Bağlam:* Müşteri giriş yapmadan karar verir; erişimin tek dayanağı link anahtarı (R-02, R-03). *Karar:* Link `https://<adres>/l/<anahtar>` biçimindedir. Ön yüzde `/l/:token` yolu oturum istemeyen müşteri sayfasını açar; personel bileşenleri bu sayfada yüklenmez. Sayfa yalnız `/api/public/links/{token}` altındaki uç noktaları çağırır; bunlar `customer_view` (müşteri telefonu içermeyen salt veri; geçersiz anahtarda 404 ve genel mesaj), `submit_customer_decision` ve fotoğraf okumadır. Anahtar `secrets.token_urlsafe(32)` (256 bit) ile üretilir ve iş emri başına tekildir. Anahtar düz metin saklanır, çünkü FR-11 aynı linkin yeniden gösterilmesini istiyor. Anahtar adreste geçtiği için sunucunun erişim günlüğünde bu yollar maskelenir ve sayfa `Referrer-Policy: no-referrer` ile sunulur. *Reddedilen:* Ayrı bir müşteri uygulaması (iki dağıtım); anahtarın özetini saklamak (FR-11 ile çelişir; kalan risk olarak kabul edildi). *Sonuç:* bandit B311; geçersiz, kapanmış ve hiç var olmamış anahtara aynı yanıtı denetleyen API testi; `ek-is-onayi` özellik dosyası.

**ADR-012 · Fotoğraflar veritabanında, temizlenerek.**
*Bağlam:* Fotoğraflar kabul belgesinin kanıtıdır; konum bilgisi ve zararlı dosya riski var (R-14, R-15, R-18, R-19). *Karar:* Fotoğraflar SQLite'ta ayrı bir `photo` tablosunda `BLOB` olarak saklanır. Yükleme `multipart/form-data` ile gelir; sunucu Pillow ile açar, gerçek biçimi (içerikten) JPEG ya da PNG değilse reddeder, en uzun kenarı 2048 piksele küçültür ve **tüm meta veriyi atarak** JPEG olarak yeniden kodlar. Fotoğraflar yalnız yetki denetimli personel uç noktasıyla ya da ilgili link anahtarıyla, `Cache-Control: private, no-store` başlığıyla okunur. *Reddedilen:* Dosya sistemi (Faz 1'deki ön kabuldü): kabul kaydı ile fotoğrafların aynı veritabanı işleminde yazılamaması, sahipsiz dosyalar ve dosya yolu riski. *Sonuç:* Kabul ve fotoğrafları tek işlemde kaydedilir; veritabanı dosyası büyür (kabul başına yaklaşık 2–4 MB), demo için kabul edildi.

**ADR-013 · Müşteri kararı tek işlemde ve idempotent.**
*Bağlam:* Çift tıklama ve geri tuşu (R-10); sayfa açıkken yeni kalem eklenmesi (YN-04). *Karar:* `submit_customer_decision` tek veritabanı işlemidir: anahtar ve iş emri durumu doğrulanır; sayfanın gösterdiği kalem kimlikleri (`shown_ids`) istekle gelir ve yalnız bunlar güncellenir: `UPDATE line_item SET approval_status = :karar, approval_id = :onay WHERE id = :id AND approval_status = 'proposed'`. Hiçbir satır etkilenmezse ve kalemler zaten aynı kararlara sahipse sonuç "kararınız alındı" olur (idempotent). Onay kaydı onaylanan toplamın anlık kopyasını tutar; ardından ADR-010 ile durum geçişi yapılır. *Sonuç:* BR-12'nin karar tablosu testleri; çift gönderim testi; TLA+ modeli (değişmez D3 ve D4).

**ADR-014 · Şema ve sürüm.**
*Bağlam:* v2 şeması v1'inkinden farklıdır; demo verisi sentetiktir. *Karar:* v2 tabloları `v2` dalında v1 tablolarının yerini alır; göç aracı (Alembic) kullanılmaz, tablolar `create_all` ile kurulur. Veritabanında tek satırlık `schema_version` tablosu bulunur; uygulama açılışta sürümü denetler ve v1 veritabanı dosyasıyla başlatılırsa anlaşılır bir hata verir. Plaka ve sahiplik geçmişi tabloları MVP'de yoktur (Faz 1'deki açık karar): plaka ve güncel sahip araç kaydındadır. İşçilik ve parça kalemleri tek `line_item` tablosunda, `kind` alanıyla ayrılır. Sentetik demo verisi `python -m servisflow.demo_data` ile yüklenir. *Reddedilen:* v1 verisini taşımak (gerçek veri yok); kavramsal modeldeki iki ayrı kalem tablosu (onay ve toplam sorguları iki kez yazılırdı).

**ADR-015 · Ön yüz yapısı ve tasarım sistemi.**
*Bağlam:* Tasarım sistemi Figma'da token, bileşen, desen ve şablon olarak duruyor (KK-2). *Karar:* React, TypeScript (katı mod) ve Vite. Tasarım sistemi token'ları Figma değişkenlerinden `frontend/src/styles/tokens.css` dosyasına CSS değişkeni olarak aktarılır; adlar tasarım sistemindeki kuralı izler (`--sf-color-bg-brand-default`). Bileşenler `frontend/src/components/` altında tasarım sistemindeki adlarla (`Button`, `StatusBadge`, `LicensePlate`, `Pattern/WorkOrderCard` → `WorkOrderCard` …) ve her biri kendi CSS Module dosyasıyla yazılır; sabit renk ya da boşluk değeri yazılmaz. Etkileşimli bileşenler yerel HTML öğeleri üzerine kurulur (`button`, `input`, `select`, `dialog`), böylece klavye ve ekran okuyucu desteği tarayıcıdan gelir. İkonlar tasarım sistemiyle aynı kaynaktan, Lucide'dan. Yönlendirme React Router ile; sayfa listesi role göre kurulur. Durum, onay ve bulgu adları tek bir modülden (`labels.ts`) gelir ve gereksinimlerdeki adlarla aynıdır; kod değerleri tasarım sistemindeki değerlerin alt çizgili hâlidir (`awaiting_approval` ↔ `awaiting-approval`). *Reddedilen:* Hazır bileşen kütüphaneleri (MUI vb.; kendi görsel dilleri tasarım sistemiyle çakışır), Tailwind (token'lar zaten CSS değişkeni olarak var). *Sonuç:* Tasarım kapısı (KK-2) kod üzerinde de uygulanabilir.

**ADR-016 · Oturum ve CSRF.**
*Bağlam:* Ön yüz tarayıcıda ayrı çalışıyor; oturum çalınması ve CSRF riski (R-25, R-27). *Karar:* Girişte sunucu `secrets.token_urlsafe(32)` ile bir oturum anahtarı üretir ve `HttpOnly`, `Secure`, `SameSite=Strict` bir çerezle gönderir; veritabanında (`staff_session`) yalnız anahtarın SHA-256 özeti tutulur. Oturum 12 saat sonra kendiliğinden biter; çıkışta, parola değişiminde ve personel pasifleştirildiğinde geçersiz kılınır. CSRF için girişte ikinci bir rastgele değer `HttpOnly` olmayan bir çerezle gönderilir; ön yüz bunu durumu değiştiren her isteğe `X-CSRF-Token` başlığı olarak ekler ve sunucu ikisinin eşleştiğini denetler (çift gönderim). Müşteri uç noktaları oturum kullanmaz; yalnız link anahtarıyla çalışır. *Reddedilen:* JWT'yi tarayıcı deposunda tutmak (XSS ile çalınır, geri çağrılması zor). *Sonuç:* Çerez özelliklerini ve çıkışı denetleyen API testleri; durumu değiştiren her yolu gezen CSRF testi.

**ADR-017 · Tek köken ve dağıtım.**
*Bağlam:* Ön yüz ile API ayrı adreslerden sunulursa CORS ve çerez ayarları karmaşıklaşır (R-28). *Karar:* Yayında FastAPI, ön yüzün derlenmiş dosyalarını (`frontend/dist`) da sunar; API yolları `/api` altındadır, diğer yollar ön yüzün `index.html`'ine düşer. Geliştirmede Vite sunucusu `/api` isteklerini FastAPI'ye yönlendirir; böylece geliştirmede de tek köken vardır. CORS ara katmanı eklenmez. Her yanıta güvenlik başlıkları eklenir: içerik güvenlik politikası (CSP), `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`. Yayın ortamı Faz 4 kararıdır. *Reddedilen:* Ön yüz ile API'yi ayrı adreslerden sunmak.

**ADR-018 · API sözleşmesi.**
*Karar:* REST ve JSON; istek ve yanıt gövdeleri Pydantic şemalarıyla tanımlanır ve FastAPI bunlardan OpenAPI belgesi üretir. Ön yüzün API türleri bu belgeden `openapi-typescript` ile üretilir (yalnız geliştirme bağımlılığı); böylece arka uçta değişen bir alan ön yüzde tür hatası olarak görünür. Hata gövdesi ADR-007'deki biçimdedir. *Reddedilen:* Türleri ön yüzde elle yazmak (iki taraf zamanla ayrışır); GraphQL (bu boyutta gereksiz).

## 4. Kodlama planı

1. **İskelet PR'ı:**
   - Depo düzeni (`src/servisflow/api/`, `frontend/`); Streamlit kodunun kaldırılması.
   - CI'ya ön yüz işi.
   - v2 tabloları ve ortak modüller (`access`, `workflow`, `money`, `photos`).
   - Oturum ve CSRF; güvenlik başlıkları.
   - Tasarım token'ları ve ilk bileşenler (`Button`, `TextField`, `StatusBadge`, `LicensePlate`).
   - Örnek olarak giriş ekranı ve uç noktaları; sentetik veri betiği.
   - README'nin depo düzeni ve kurulum bölümleri.
2. **Use case dalları:** [Süreç belgesindeki](../faz1/surec-ve-araclar.md#5-plan) sırayla, her use case kendi dalında (`uc-0X-kisa-ad`) ve kendi PR'ında. Servis ve API imzaları [servis-arayuzleri.md](servis-arayuzleri.md)'deki sözleşmeye uyar. Her use case kendi ekranlarını ve ihtiyaç duyduğu tasarım sistemi bileşenlerini de içerir.

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 25.11.2026 | İlk taslak: üç seçenek, A (Streamlit) seçili; ADR-009 – ADR-015 (commit edilmedi) |
| v0.2 | 25.11.2026 | Ekip kararıyla C (FastAPI + React) seçildi: seçenek tablosu yeniden yazıldı; ADR-001 ve ADR-007 güncellemeleri eklendi; ADR-011 ve ADR-015 yeni yığına göre yeniden yazıldı; ADR-016 (oturum ve CSRF), ADR-017 (tek köken ve dağıtım), ADR-018 (API sözleşmesi) eklendi; kodlama planı güncellendi |
| v0.3 | 04.12.2026 | Kararların "Sonuç" satırlarındaki test senaryosu (TC) atıfları [doğrulama çerçevesine](../faz2/dogrulama-cercevesi.md) göre test, model ve özellik dosyası atıflarıyla değiştirildi; kodlama planından `CLAUDE.md` atfı kaldırıldı (dosya artık depoda değil) |
| v0.4 | 05.12.2026 | ADR-007 güncellemesi: alan hatasında gövdeye `field`, tekillik çakışmasında `existing_id` eklendi. Gerekçe: UC-02'de geçersiz plaka, şasi ve telefon alan bazında gösterilir; aynı plaka var olan araç kartına bağlantıyla reddedilir (FR-04). Kurallar ön yüzde ikinci kez yazılmaz |
| v0.5 | 05.12.2026 | ADR-010: durumu değiştiren her API isteği işlemini `BEGIN IMMEDIATE` ile açar. Gerekçe: `GUARDS` ve servislerdeki denetimler önce okur, sonra yazar; eş zamanlı iki istekte bu, reddedilen seçenekteki yarış durumunu yeniden açıyordu (UC-04) |
