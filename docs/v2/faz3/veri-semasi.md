# Faz 3 · Veri şeması (MVP)

> **Durum:** v0.20 taslak · 10.12.2026 · UC-02 eki: `plate_record` ve `ownership`; şema sürümü 15
>
> [Kavramsal veri modelinin](../03-yapi/veri-modeli.md) MVP için fiziksel hâli. Kapsam [gereksinimler](../faz1/gereksinimler.md) Bölüm 7'de, kararlar [mimari-ve-kararlar.md](mimari-ve-kararlar.md)'de (özellikle ADR-012, ADR-014). Tablo ve sütun adları İngilizce, açıklamalar Türkçe. Bütün zamanlar UTC saklanır (v1 `UTCDateTime` türü). Kısıtlar iş kurallarının son savunma hattıdır; asıl denetim servis katmanındadır.
>
> Şemanın kaynağı koddur: `src/servisflow/repository/models.py` (tablolar ve CHECK kısıtları) ve `codes.py` (kod değerleri). Bu belge yalnız genel bakış diyagramını ve her kısıtın dayanağını tutar. Sütun türleri ve sınır değerleri koddadır. Belge ile kod çelişirse çelişkiyi bir issue olarak aç.

## Diyagram

```mermaid
erDiagram
    staff ||--o{ intake : "teslim alır"
    staff ||--o{ work_order : "danışman"
    staff |o--o{ work_order : "teknisyen"
    staff |o--o{ status_change : "yapan"
    staff ||--o{ finding : "tespit eder"
    staff ||--o{ staff_session : "oturum"
    customer ||--o{ vehicle : "sahibi"
    vehicle ||--o{ odometer_reading : "km geçmişi"
    vehicle ||--o{ intake : "servise gelir"
    intake ||--|| work_order : "açar"
    vehicle ||--o{ work_order : "en fazla bir açık"
    intake ||--o{ photo : "fotoğraf"
    finding ||--o{ photo : "fotoğraf"
    work_order ||--o{ status_change : "geçmiş"
    work_order ||--o{ finding : "bulgu"
    work_order ||--o{ line_item : "kalem"
    finding |o--o{ line_item : "önerir"
    work_order ||--o| approval_link : "müşteri linki"
    work_order ||--o{ approval : "onay kaydı"
    signature |o--o| approval : "linkten onayda imza"
    signature ||--o| service_slip : "teslim alan imzası"
    approval |o--o{ line_item : "kapsar"
    work_order ||--o| service_slip : "kapanışta"

    staff {
        int id PK
        string full_name
        string username UK
        string password_hash
        string role "manager / advisor / technician"
        bool active
        bool must_change_password
        datetime last_login_at
        string specialty "yalnız teknisyende"
    }
    staff_session {
        int id PK
        int staff_id FK
        string token_hash UK "SHA-256; anahtarın kendisi saklanmaz"
        string csrf_token
        datetime created_at
        datetime expires_at
        datetime ended_at
    }
    customer {
        int id PK
        string full_name
        string phone "10 hane, 5 ile başlar"
        string kind "person / company"
        bool contact_consent
        datetime created_at
    }
    vehicle {
        int id PK
        int customer_id FK
        string plate_normalized UK
        bool plate_foreign
        string vin UK "isteğe bağlı"
        string brand
        string model
        int model_year
        string color
        datetime created_at
    }
    odometer_reading {
        int id PK
        int vehicle_id FK
        int work_order_id FK
        int km
        string source "intake / delivery"
        datetime read_at
    }
    intake {
        int id PK
        int vehicle_id FK
        int received_by_id FK
        string plate_snapshot
        int km_in
        string km_reason
        string complaint
        string handed_over_by
        bool declaration_accepted
        datetime handed_over_at
    }
    photo {
        int id PK
        int intake_id FK
        int finding_id FK
        string angle "front / rear / left / right / damage / finding"
        blob data "temizlenmiş JPEG"
        int size_bytes
        datetime created_at
    }
    work_order {
        int id PK
        string number UK
        int intake_id FK
        int vehicle_id FK "kabulün aracı"
        int advisor_id FK
        int technician_id FK
        string status
        datetime promised_at
        datetime opened_at
        datetime closed_at
        string cancel_reason
    }
    status_change {
        int id PK
        int work_order_id FK
        string from_status
        string to_status
        int staff_id FK "boşsa sistem ya da müşteri"
        string reason
        datetime changed_at
    }
    finding {
        int id PK
        int work_order_id FK
        int technician_id FK
        string color "ok / soon / urgent"
        string note
        string dtc_code
        datetime created_at
    }
    line_item {
        int id PK
        int work_order_id FK
        int finding_id FK
        int approval_id FK
        string kind "labor / part"
        string description
        int quantity_x100
        string unit
        int unit_price_kurus "boşsa fiyatsız öneri"
        int vat_rate "0 / 1 / 10 / 20"
        string approval_status "proposed / approved / deferred"
        string approval_channel "in_person / link / phone"
        int created_by_id FK
        datetime created_at
    }
    approval_link {
        int id PK
        int work_order_id FK
        string token_hash UK "SHA-256 özeti"
        string token_seed "HMAC tohumu"
        datetime created_at
        datetime first_opened_at
        datetime last_opened_at
    }
    signature {
        int id PK
        string signer_name
        string signer_role
        blob data "meta verisiz PNG"
        int size_bytes
        string sha256
        datetime signed_at
    }
    approval {
        int id PK
        int work_order_id FK
        string channel "link / phone"
        string approver_name
        bool declaration_accepted
        int approved_total_kurus "anlık kopya"
        int recorded_by_id FK "telefonla alındıysa"
        int signature_id FK "linkten alındıysa"
        datetime decided_at
    }
    service_slip {
        int id PK
        int work_order_id FK
        int signature_id FK "teslim alan"
        int delivered_by_id FK "kapatan personel"
        int km_out
        string received_by_name
        bool declaration_accepted
        int total_net_kurus "anlık kopya"
        int total_vat_kurus "anlık kopya"
        int total_kurus "anlık kopya"
        int next_service_km "isteğe bağlı"
        date next_service_date "isteğe bağlı"
        datetime delivered_at
    }
```

Bunlara ek olarak şemayla ilişkisi olmayan dört tablo: `login_attempt` (v1'deki gibi), `captcha_challenge` (girişteki robot doğrulaması sorusu; tek kullanımlık, 10 dakika geçerli, ADR-006), `shop_settings` (tek satır: servis adı, telefon, il ve ilçe, adres, fatura bilgileri (unvan, VKN, vergi dairesi, seri öneki), varsayılan saat ücreti, varsayılan KDV oranı, teslim sözü varsayılanı, son kaydeden ve zamanı) ve `schema_version` (ADR-014). Şema sürümü 8'dir (UC-01: 2, UC-02: 3, UC-03: 4, UC-04: 5, UC-01'in Figma öğeleri: 6, UC-06: 7, UC-07: 8). Başka sürümdeki dosyayla uygulama açılmaz; yeni bir veritabanı dosyası kullanılır (ADR-014).

## Kısıtlar ve dayanakları

| Tablo | Kısıtlanan | Dayanak |
|---|---|---|
| `staff` | Rol değeri; kullanıcı adının tekilliği ve uzunluğu; ad uzunluğu; uzmanlık yalnız teknisyende ve 1–50 karakter | FR-02 |
| `staff_session` | Anahtar özetinin tekilliği; bitiş zamanının başlangıçtan sonra olması | ADR-016, NFR-14 |
| `customer` | Telefon biçimi; müşteri türü; ad uzunluğu. İletişim izninin zamanı (`contact_consent_at`), kampanya izni ve zamanı (`campaign_consent`, `campaign_consent_at`) | BR-06, BR-07 |
| `consent_change` | İzin değişim geçmişi: tür (`contact` / `campaign`), yeni değer, değiştiren, zaman (UC-11 4a) | BR-06 |
| `vehicle` | Normalize plakanın tekilliği, uzunluğu ve karakterleri (Latin büyük harf ve rakam); şasi numarasının uzunluğu, karakterleri (I, O ve Q yok) ve tekilliği; marka, model ve renk uzunluğu; model yılı aralığı | BR-04, BR-05, FR-04 |
| `odometer_reading`, `intake` | Km aralığı | BR-08 |
| `intake` | Beyan; şikâyet, teslim edenin adı ve km gerekçesi uzunluğu | BR-08, FR-05 |
| `appointment` | Durum değeri `visit_status` (`expected` / `arrived` / `no_show`; "Gecikti" saklanmaz); talep boş ya da 1–500 karakter; başlangıç zamanında dizin. Başlangıcın :00 ya da :30 olduğunu, geçmişte olmadığını ve aynı araç için aynı günde ikinci bekleyen randevu olmadığını servis denetler. Kabul randevuya `intake.appointment_id` (tekil, isteğe bağlı) ile bağlanır | BR-19, FR-05, FR-16 |
| `service_package`, `package_line` | Paket adı 1–100 karakter, aktiflik, son düzenleyen ve zaman; paket kalemi `line_item` ile aynı tür, miktar, açıklama, birim, birim fiyat (her zaman var) ve KDV kısıtlarıyla, sırası `position`. Kaydetme kalemleri yeniden yazar; iş emrine eklenmiş kalemler kopya olduğu için değişmez | BR-02, BR-25 |
| `check_item` | Ad 1–100 karakter; hazır notlar satır başına bir not, toplam 1–1000 karakter (boşsa NULL); aktiflik; sıra. `finding.check_item_id` isteğe bağlı yabancı anahtardır; pasif madde yeni bulguda seçilemez (servis), eski bulgu adını korur | FR-23 |
| `time_entry` | İş sayacı aralığı: iş emri, teknisyen, başlangıç, bitiş (çalışıyorsa boş; başlangıçtan önce olamaz). Teknisyen başına en çok bir açık aralık (kısmi tekil dizin). İş emri başka teknisyene geçince ya da Teşhis, İşlemde, Onay bekliyor dışına çıkınca açık aralık sunucu zamanıyla kapanır | BR-24 |
| `sync_item` | Telefon öğesinin kaydı: anahtar (tekil), teknisyen, iş emri, tür (`finding` / `timer_start` / `timer_pause` / `done`; durum geçişi yok), öğedeki atama kimliği, telefonun sıra numarası ve zamanı, sonuç (`saved` / `rejected`), red nedeni (`reassigned` / `status` / `rule`; yalnız redde) ve mesajı, alış zamanı. Reddedilmiş anahtar yeniden gelince satır güncellenir | BR-23, KT-5, ADR-019 |
| `work_order.assignment_id`, `line_item.done_at`, `line_item.done_by_id` | Atama kimliği teknisyen her değiştiğinde artar (KT-5 sütun 2); "yapıldı" işaretinin zamanı ve işaretleyen (FR-27) | KT-5, FR-27 |
| `plate_record`, `ownership` | Aracın eski plakası ya da eski sahibi, başlangıç ve bitişiyle, değiştiren personel. Yalnız kapanmış dönemler saklanır; güncel değer `vehicle`'dadır ve başlangıcı son değişikliğin bitişidir (yoksa aracın kayıt zamanı). Güncelleme ve silme tetikleyiciyle reddedilir | FR-26, BR-16, ADR-014 |
| `photo` | Fotoğrafın kabule ya da bulguya bağlı olması (yalnız biri); boyut sınırı | ADR-012 |
| `work_order` | Durum değeri; kapanış zamanı ve iptal gerekçesi; kabul başına tek iş emri; aracın kabulün aracı olması (bileşik yabancı anahtar); araç başına en fazla bir açık iş emri (teslim edilmemiş ve iptal edilmemiş durumlarda kısmi tekil dizin, servis katmanında da) | BR-08, BR-12 |
| `finding` | Renk değeri; sarı ve kırmızıda not (fotoğraf şartı servis katmanında) | BR-13 |
| `line_item` | Kalem türü; miktar ve birim fiyat aralığı; işçilikte en çok 100 saat; açıklama (1–200) ve birim (1–20) uzunluğu; KDV oranı; onay durumu ve kanalı; onaylı kalemin fiyatı | BR-02, BR-03, BR-09, BR-10 |
| `approval_link` | Anahtar özetinin ve iş emrinin tekilliği; özet 64, tohum 43–64 karakter. Anahtarın kendisi saklanmaz (ADR-011) | BR-11, NFR-05 |
| `approval` | Onaylanan toplam; kanal; telefonda kaydeden personel; ad 1–100 karakter; linkten gelen kararda imza ve beyan zorunlu, telefonla gelen kararda imza yok | BR-10, BR-22, FR-13 |
| `signature` | İmzalayanın rolü ve adı; boyut 1 bayt – 200 KB ve verinin uzunluğuna eşit; SHA-256 özeti 64 karakter. Güncelleme ve silme tetikleyiciyle reddedilir | BR-22, FR-19, ADR-021 |
| `captcha_challenge` | Anahtar özetinin uzunluğu ve tekilliği; yanıtın 0–99 tamsayı olması | FR-01, ADR-006 |
| `shop_settings` | Tek satır; ad ve adres uzunluğu; telefonun 0 ile başlamayan 10 hane olması; saat ücretinin tam TL ve aralıkta olması; KDV oranı; il ve ilçe, unvan ve vergi dairesi uzunluğu (isteğe bağlı); VKN 10 rakam (denetim basamağı serviste); seri öneki 3 karakter (A–Z, 0–9); teslim sözü kod değeri | FR-02, BR-02, BR-03, BR-20, BR-28, BR-29 |
| `service_slip` | İş emri başına tek fiş ve fiş başına tek imza; çıkış km'sinin aralığı; tutarların negatif olmayan tamsayı olması; toplamın matrah ile KDV'nin toplamı olması; beyan; teslim alanın adı 1–100 karakter; sonraki bakım km'si çıkış km'sinden büyük ve en çok 2.000.000 (tarihin teslim gününden sonra olduğunu servis denetler, İstanbul günü). Güncelleme ve silme tetikleyiciyle reddedilir | BR-08, BR-14, BR-22, BR-26 |
| `payment` | Yöntem değeri; tutarın pozitif tamsayı kuruş olması; çek/senette vade zorunlu; gerekçe yalnız ters kayıtta; `reverses_id` tekil. Güncelleme ve silme tetikleyiciyle reddedilir; ters kaydın aynı iş emri, tutar ve yöntemde olmasını ve ters kaydın ters kaydı olmamasını bir `BEFORE INSERT` tetikleyicisi zorlar | BR-17, BR-18 |
| `billing_party` | Müşteri başına tek satır; kimlik numarası 10 ya da 11 rakam (denetim basamağı serviste); unvan 1–200 karakter. TCKN ve VKN'nin müşteri tarafındaki tek yeri budur | BR-20, NFR-17 |
| `invoice` | İş emri başına tek fatura; numara (16 karakter) ve ETTN tekil; tür (`e_fatura` / `e_arsiv`); gönderim durumu `send_status` (`draft` / `sent` / `error`); toplamın matrah ile KDV'nin toplamı olması. Satıcı ve alıcı bilgisi ile tutarlar üretim anının kopyasıdır. Silme, sabit sütunların güncellenmesi ve gönderilmiş faturanın her güncellenmesi tetikleyiciyle reddedilir; gönderilmeden önce yalnız durum, gönderim zamanı, hata metni, alıcı ve tür değişir | BR-16, BR-21, BR-29, ADR-020 |
| `invoice_line` | Faturadaki onaylı kalemin kopyası: açıklama, miktar, birim, birim fiyat, KDV oranı, matrah ve KDV. Güncelleme ve silme tetikleyiciyle reddedilir | BR-21 |

## Kapsam genişlemesi: yeni tablolar (öneri)

Proje sorumlusu 06.12.2026'da kapsamı Figma tasarımına genişletti ([gereksinimler](../faz1/gereksinimler.md), K9). Aşağıdaki tablolar ve sütunlar henüz kodda yoktur; öneridir. İlgili use case kodlanınca kaynak yine `models.py` olur ve bu bölüm kısalır.

| Tablo | İçerik | Dayanak |
|---|---|---|
| `signature` | Tablo UC-06'da kodlandı (yukarıda); `service_slip.signature_id` UC-07'de kodlandı. `intake` tablosuna `signature_id` eklenir (UC-03 eki). | BR-22, ADR-021 |
| `notification` | Olay türü (`decision_received` / `link_opened` / `appointment_arrived`), iş emri ya da randevu, zaman; personel başına okundu kaydı. | FR-31 |

Var olan tablolara eklenecek sütunlar: `customer.marketing_consent` ve izin zamanları (BR-07); `intake.status` (taslak ya da kilitli), `intake.handed_over_by_kind` (BR-08); `photo.angle` değerlerine `odometer` ve `interior` (BR-08); `approval_link.expires_at` (ADR-022; açılma zamanları UC-06'da kodlandı). `service_slip.next_service_km` ve `next_service_date` (BR-26) UC-07'de kodlandı.

Kural tablosundaki "Müşteri kaydında TCKN ve VKN alanı yoktur" kuralının testi (`tests/architecture/test_schema.py`) kurulan şemanın her sütununu tarar. UC-09'dan sonra izin listesi `shop_settings`'in VKN'si ve vergi dairesi, `billing_party`'nin kimlik numarası ve vergi dairesi ve `invoice`'taki satıcı ve alıcı kopyalarıdır. Fatura numarası ayrı bir sayaç tablosundan değil, yazma kilidi altında aynı önek ve yılın en büyük numarasından üretilir; fatura silinmediği için numara yeniden kullanılmaz (ADR-020'deki `invoice_counter` önerisi kodlanmadı).

Sınır değerleri `models.py`'deki CHECK kısıtlarındadır. Metin uzunluğunun alt sınırı baştaki ve sondaki boşluk atılarak, üst sınırı saklanan metnin tamamıyla denetlenir. Kod değerleri `codes.py`'dedir; değerler tasarım sistemindekilerin alt çizgili hâlidir ([envanter-ve-kapsam.md](../06-tasarim-sistemi/envanter-ve-kapsam.md#durum-değerleri-token-ve-kodda)).

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 25.11.2026 | İlk taslak: 13 tablo ve 3 yardımcı tablo, kısıtlar, kod değerleri (commit edilmedi) |
| v0.2 | 25.11.2026 | Personel oturumları için `staff_session` tablosu eklendi (ADR-016) |
| v0.3 | 05.12.2026 | Şemanın kaynağı kod oldu: sınır değerleri ve kod değerleri tablosu kaldırıldı, kısıtların yalnız dayanağı kaldı; diyagram genel bakış olarak kaldı |
| v0.4 | 05.12.2026 | Metin uzunluğunun üst sınırı boşluklarla birlikte denetlenir; `service_slip` için çıkış km'si ve tutar kısıtları eklendi (iskelet incelemesi) |
| v0.5 | 05.12.2026 | UC-01: `captcha_challenge` tablosu; `shop_settings` için ad, adres ve telefon kısıtları; kısıt tablosuna iki satır; şema sürümü 2 |
| v0.6 | 05.12.2026 | `vehicle` kısıtları genişledi (UC-02): plaka yalnız Latin büyük harf ve rakam, şasi numarasında I, O ve Q yok, marka, model ve renk uzunluğu, model yılı 1900–2100. Servis katmanı model yılının üst sınırını saatten alır (gelecek yıl); şema sürümü 3 |
| v0.7 | 05.12.2026 | UC-03: `work_order.vehicle_id` (kabulün aracıyla bileşik yabancı anahtar) ve araç başına tek açık iş emri için kısmi tekil dizin; eş zamanlı iki kabul de durur. `intake` için teslim edenin adı (1–100) ve km gerekçesi (1–200) kısıtları. Şema sürümü 4 |
| v0.8 | 05.12.2026 | UC-04: `line_item` için işçilik süresi en çok 100 saat, açıklama 1–200 ve birim 1–20 karakter, onaylı kalemin fiyatı zorunlu (BR-10). Şema sürümü 5 |
| v0.9 | 06.12.2026 | Kapsam genişlemesi ([gereksinimler](../faz1/gereksinimler.md), K9): yeni tablolar ve sütunlar öneri olarak eklendi (randevu, tahsilat ve ters kayıt, fatura alıcısı, fatura, imza, zaman kaydı, çevrimdışı öğe, paket, kontrol maddesi, bildirim, plaka ve sahiplik geçmişi). TCKN ve VKN kuralının testiyle çatışma yazıldı |
| v0.10 | 06.12.2026 | Çevrimdışı modelin bulgularına göre (ADR-019): `sync_item` atama kimliği ve sıra numarası taşır, reddedilmiş anahtarın sonucu güncellenir; `work_order.assignment_id` öneri sütunu eklendi |
| v0.11 | 07.12.2026 | UC-01, K9 kararıyla: `shop_settings` için il ve ilçe, unvan, VKN, vergi dairesi, seri öneki (BR-29), teslim sözü varsayılanı (BR-28), son kaydeden ve zamanı; `staff.specialty` (yalnız teknisyen). Kısıt tablosunun iki satırı ve öneri sütunları listesi güncellendi. Şema sürümü 6 |
| v0.12 | 07.12.2026 | UC-06: `approval_link` anahtarı düz metin saklamaz; `token_hash` (SHA-256) ve `token_seed` (HMAC tohumu), `first_opened_at` ve `last_opened_at` eklendi. `signature` tablosu ve `UPDATE`/`DELETE` tetikleyicileri, `approval.signature_id` ve onay kaydı kısıtları kodlandı. Şema sürümü 7 |
| v0.13 | 07.12.2026 | UC-07: `service_slip.signature_id` (tekil), `delivered_by_id`, `next_service_km` ve `next_service_date`; teslim alanın adı ve sonraki bakım km'si kısıtları; fişin `UPDATE`/`DELETE` tetikleyicileri. Kapanış çıkış km'sini `odometer_reading`'e `delivery` kaynağıyla yazar. `approval_link.expires_at` UC-13'e kaldı (teslim zamanı fişte durur). Şema sürümü 8 |
| v0.14 | 09.12.2026 | UC-09: `payment` tablosu kodlandı: yöntem, pozitif kuruş tutar, çek/senette vade, `reverses_id` (tekil) ve zorunlu gerekçe; `UPDATE`/`DELETE` tetikleyicileri; ters kaydın ilk kayıtla aynı iş emri, tutar ve yöntemde olmasını ve ters kaydın ters kaydı yapılmamasını bir `BEFORE INSERT` tetikleyicisi zorlar. Şema sürümü 9 |
| v0.15 | 10.12.2026 | UC-11: `customer`'a izin zamanları ve kampanya izni; `consent_change` tablosu. Şema sürümü 10 |
| v0.16 | 10.12.2026 | UC-09: `billing_party`, `invoice` ve `invoice_line` tabloları kodlandı; faturanın değişmezlik tetikleyicileri. `payment` de öneri bölümünden kodlananlar tablosuna taşındı. `invoice_counter` kodlanmadı: numara yazma kilidi altında en büyük numaradan üretilir. Şema sürümü 11 |
| v0.17 | 10.12.2026 | UC-08: `appointment` tablosu (durum sütunu `visit_status`) ve `intake.appointment_id` (tekil) kodlandı; öneri bölümünden kodlananlar tablosuna taşındı. Şema sürümü 12 |
| v0.18 | 10.12.2026 | UC-12: `service_package`, `package_line`, `check_item` ve `finding.check_item_id` kodlandı; öneri bölümünden kodlananlar tablosuna taşındı. Hazır notlar ayrı tablo yerine `check_item.notes` sütununda satır başına birdir. Şema sürümü 13 |
| v0.19 | 10.12.2026 | UC-14: `time_entry`, `sync_item`, `work_order.assignment_id` ve `line_item.done_at`/`done_by_id` kodlandı; öneri bölümünden kodlananlar tablosuna taşındı. `sync_item`'da sonuç sütununun adı `result`'tır. Şema sürümü 14 |
| v0.20 | 10.12.2026 | UC-02 eki: `plate_record` ve `ownership` kodlandı (yalnız kapanmış dönemler; değişmezlik tetikleyicileri); öneri bölümünden kodlananlar tablosuna taşındı. Şema sürümü 15 |
