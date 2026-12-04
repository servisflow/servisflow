# Faz 3 · Veri şeması (MVP)

> **Durum:** v0.2 taslak · 25.11.2026 · ekip incelemesi bekliyor
>
> [Kavramsal veri modelinin](../03-yapi/veri-modeli.md) MVP için fiziksel hâli. Kapsam [gereksinimler](../faz1/gereksinimler.md) Bölüm 7'de, kararlar [mimari-ve-kararlar.md](mimari-ve-kararlar.md)'de (özellikle ADR-012, ADR-014). Tablo ve sütun adları İngilizce, açıklamalar Türkçe. Bütün zamanlar UTC saklanır (v1 `UTCDateTime` türü). Kısıtlar iş kurallarının son savunma hattıdır; asıl denetim servis katmanındadır.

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
    intake ||--o{ photo : "fotoğraf"
    finding ||--o{ photo : "fotoğraf"
    work_order ||--o{ status_change : "geçmiş"
    work_order ||--o{ finding : "bulgu"
    work_order ||--o{ line_item : "kalem"
    finding |o--o{ line_item : "önerir"
    work_order ||--o| approval_link : "müşteri linki"
    work_order ||--o{ approval : "onay kaydı"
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
        string token UK
        datetime created_at
    }
    approval {
        int id PK
        int work_order_id FK
        string channel "link / phone"
        string approver_name
        bool declaration_accepted
        int approved_total_kurus "anlık kopya"
        int recorded_by_id FK "telefonla alındıysa"
        datetime decided_at
    }
    service_slip {
        int id PK
        int work_order_id FK
        int km_out
        string received_by_name
        bool declaration_accepted
        int total_net_kurus "anlık kopya"
        int total_vat_kurus "anlık kopya"
        int total_kurus "anlık kopya"
        datetime delivered_at
    }
```

Bunlara ek olarak şemayla ilişkisi olmayan üç tablo: `login_attempt` (v1'deki gibi), `shop_settings` (tek satır: servis adı, telefon, adres, varsayılan saat ücreti, varsayılan KDV oranı) ve `schema_version` (ADR-014).

## Kısıtlar

| Tablo | Kısıt | Dayanak |
|---|---|---|
| `staff` | `role` üç değerden biri; `username` tekil, 3–50 karakter; `full_name` 1–100 karakter | FR-02 |
| `staff_session` | `token_hash` tekil, 64 karakter; `expires_at` > `created_at` | ADR-016, NFR-14 |
| `customer` | `phone` 10 rakam ve 5 ile başlar; `kind` iki değerden biri; `full_name` 1–100 karakter | BR-06, BR-07 |
| `vehicle` | `plate_normalized` tekil, 2–12 karakter; `vin` boş ya da 17 karakter ve tekil | BR-04, BR-05 |
| `odometer_reading`, `intake` | `km` 0–2.000.000 tamsayı | BR-08 |
| `intake` | `declaration_accepted` doğru; `complaint` 1–1.000 karakter; her araç için açık iş emri tekilliği servis katmanında | BR-08, YN-06 |
| `photo` | `intake_id` ile `finding_id`'den tam olarak biri dolu; `size_bytes` ≤ 10 MB | ADR-012, YN-05 |
| `work_order` | `status` sekiz değerden biri; `closed_at` yalnız `delivered` ve `cancelled` durumunda dolu; `cancelled` ise `cancel_reason` dolu; `intake_id` tekil | BR-12 |
| `finding` | `color` üç değerden biri; `ok` dışında `note` dolu (fotoğraf şartı servis katmanında) | BR-13 |
| `line_item` | `kind` iki değerden biri; `quantity_x100` 1–100.000; `unit_price_kurus` boş ya da 100–100.000.000 arası ve 100'ün katı; `vat_rate` 0, 1, 10 ya da 20; `approval_status` üç değerden biri; `approved` ise `approval_channel` dolu | BR-02, BR-03, BR-09 |
| `approval_link` | `token` tekil; `work_order_id` tekil | BR-11 |
| `approval` | `approved_total_kurus` ≥ 0; `channel` iki değerden biri; `phone` ise `recorded_by_id` dolu | BR-10, FR-13 |
| `service_slip` | `work_order_id` tekil; `total_kurus = total_net_kurus + total_vat_kurus`; `declaration_accepted` doğru | BR-14 |

Metin uzunluk sınırları YN-06'daki öneriye göre yazıldı; Faz 1 incelemesinde değişirse bu tablo da değişir.

## Kod değerleri

Durum ve onay değerleri tasarım sistemindeki değerlerin alt çizgili hâlidir ([envanter-ve-kapsam.md](../06-tasarim-sistemi/envanter-ve-kapsam.md#durum-değerleri-token-ve-kodda)).

| Alan | Değerler |
|---|---|
| `work_order.status` | `open`, `diagnosis`, `awaiting_approval`, `in_progress`, `awaiting_parts`, `ready`, `delivered`, `cancelled` |
| `line_item.approval_status` | `proposed`, `approved`, `deferred` (tasarım sistemindeki `declined` MVP'de kullanılmaz) |
| `finding.color` | `ok`, `soon`, `urgent` |
| `staff.role` | `manager` (servis sahibi), `advisor` (danışman), `technician` (teknisyen) |

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 25.11.2026 | İlk taslak: 13 tablo ve 3 yardımcı tablo, kısıtlar, kod değerleri (commit edilmedi) |
| v0.2 | 25.11.2026 | Personel oturumları için `staff_session` tablosu eklendi (ADR-016) |
