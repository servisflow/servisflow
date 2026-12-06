# Faz 3 · Servis ve API sözleşmesi

> **Durum:** v0.12 taslak · 06.12.2026 · `api/workorders.py`'deki masa yolları yetkiyi servis çağrısından önce denetler · ekip incelemesi bekliyor
>
> Her use case sahibinin uygulayacağı servis fonksiyonları ve API yolları. v1'deki gibi bu bir **öneridir**; sahibi gerekçesini PR'a yazarak değiştirebilir, değişiklik bu belgeye de işlenir. Adlar İngilizce, açıklamalar Türkçe.

## Ortak kurallar

- Her servis fonksiyonu ilk parametre olarak `session` (SQLAlchemy oturumu) alır; zaman gerekiyorsa `clock` alır (v1 ADR-004). `datetime.now()` çağrılmaz.
- Personel ekranlarına hizmet eden her fonksiyon `actor: Actor` alır ve ilk iş yetkisini denetler (ADR-009). Müşteri sayfasının fonksiyonları `actor` almaz; erişimin dayanağı `token`'dır (ADR-011).
- Teknisyenin de erişebildiği bir iş emri fonksiyonu, iş emrini okuduktan sonra `require_assigned(actor, work_order.technician_id)` çağırır. Teknisyen yalnız kendisine atanmış iş emrine erişir (FR-09).
- Kişi olmayan tetikleyici, yani onay sonrası ve kapanış geçişleri, `transition()`'a `actor` yerine `SYSTEM` verir (ADR-010).
- Veritabanında saklanan kod değerlerinin (`Role`, `Status`, `ApprovalStatus` …) tek sahibi `repository/codes.py`'dir. `repository` katmanı `services`'i içe aktaramadığı için değerler orada durur. Servisler onları yeniden dışa açar: `services.access.Role`, `services.workflow.Status`. `api` katmanı bu adları `services`'ten alır.
- Kullanıcıya gösterilebilir hatalar `services.errors` türleridir: `ValidationError`, `NotFoundError`, `ConflictError`, `AuthenticationError` (v1) ve v2'de eklenen `PermissionDeniedError` ile `DuplicateError` (`ConflictError` alt türü). Hata bir istek alanına aitse `field` taşır; `DuplicateError` var olan kaydın kimliğini (`existing_id`) de taşır. Mesajlar Türkçedir ve iç bilgi içermez; API bunları ADR-007'deki durum kodlarına çevirir.
- Para kuruş tamsayı, miktar ve süre `quantity_x100` tamsayıdır (ADR-003 güncellemesi). API'ye gelen ondalık değerler `Decimal` olarak alınır.
- Servisler ORM nesnesi ya da `dataclass(frozen=True)` görünüm nesnesi döner; API bunları Pydantic yanıt şemalarına çevirir. Yanıtlarda parola özeti, oturum anahtarı ya da (müşteri uç noktalarında) müşteri telefonu yer almaz.
- API yolları `/api` altındadır; personel yolları oturum ister (ADR-016). `/api/public/links/{token}` altındaki yollar oturum istemez.
- CSRF denetimi uygulamanın her yolundadır; tek muafiyet listesi `api/deps.py` içindeki `CSRF_EXEMPT`'tir (ADR-016). Oturumsuz yeni bir yol bu listeye girmelidir. Kural tablosundaki CSRF testi bunu zorlar.

## Ortak modüller (iskelet PR'ı)

Bu modüller kodlandı. İmzaların kaynağı koddur. Aşağıdaki tablo imzaları tekrar etmez; yalnız hangi modülün hangi konunun sahibi olduğunu söyler.

| Modül | Sahip olduğu konu |
|---|---|
| `services/access.py` | Roller, eylemler, yetki tablosu (`PERMISSIONS`), `require`, `require_assigned` (ADR-009) |
| `services/sessions.py` | Personel oturumu ve CSRF değeri (ADR-016) |
| `services/workflow.py` | Durum makinesi: `TRANSITIONS`, `GUARDS`, `transition`, geçmiş, gecikme (ADR-010) |
| `services/money.py` | Tutar çevirme ve hesap (ADR-003) |
| `services/photos.py` | Fotoğraf temizleme ve okuma (ADR-012) |
| `services/clock.py`, `services/errors.py` | Saat ve kullanıcıya gösterilen hata türleri |
| `repository/codes.py`, `repository/models.py`, `repository/db.py` | Kod değerleri, tablolar ve CHECK kısıtları, bağlantı ve şema sürümü (ADR-014) |
| `api/app.py`, `api/deps.py` | Uygulama kurulumu, hata gövdesi, güvenlik başlıkları, CSRF, oturum bağımlılıkları |
| `main.py`, `cli.py`, `openapi.py`, `create_manager.py`, `demo_data.py` | Bileşim kökü ve komut satırı giriş noktaları |

## Use case modülleri

### Kodlananlar

İmzaların ve yolların kaynağı koddur.

| UC | Modül | Sahip olduğu konu | FR |
|---|---|---|---|
| UC-01 | `services/auth.py`, `api/auth.py` | Parola özeti, ilk yönetici, giriş, CAPTCHA (3 hatalı denemeden sonra, tek kullanımlık soru), parola değişimi (bütün oturumlar biter) | FR-01, FR-02 |
| UC-01 | `services/staff.py`, `api/staff.py` | Personel listesi, geçici parolayla ekleme, rol değişimi, pasifleştirme; son aktif yöneticinin korunması | FR-02, BR-16 |
| UC-01 | `services/shop.py`, `api/shop.py` | Servis bilgileri ve varsayılanlar (saat ücreti, KDV oranı); servis telefonunun temizlenmesi | FR-02, BR-02, BR-03 |
| UC-02 | `services/vehicles.py`, `api/vehicles.py` | Plaka, şasi ve telefon normalizasyonu; ölçüt tablosuyla genel arama ve eşleşme nedeni; müşteri arama; hızlı araç kaydı (yeni ya da kayıtlı sahip, aynı plaka ve şasi `DuplicateError`); araç kartı | FR-03, FR-04, FR-15 |
| UC-03 | `services/intake.py`, `api/intake.py` | Araç kabulü: km ve son okuma, şikâyet, dört zorunlu açı ve hasar fotoğrafları, teslim eden ve beyan; kabul, fotoğraflar, km okuması, Açık iş emri ve geçmişin ilk satırı tek işlemde; iş emri numarası; araç başına tek açık iş emri; kilitli kabulün salt okunur görünümü; personel için fotoğraf okuma | FR-04, FR-05, BR-08, BR-15 |
| UC-04 | `services/workorders.py`, `api/workorders.py` | Teknisyen ataması ve söz verilen zaman (Açık'tan Teşhis ya da İşlemde aynı işlemde), planı değiştirme; işçilik ve parça kalemi (Açık'ta yüz yüze onaylı, sonra önerildi), yalnız önerildi kalemi değiştirme ve silme (tek koşullu güncelleme); kalem ve iş emri tutarları (onaylı, önerilen, ertelenen ayrı); personelin durum değiştirmesi ve gerekçeli iptal; geçmişle iş emri detayı; atölye panosu ve gecikme | FR-01, FR-06, FR-07, FR-08, BR-03, BR-09, BR-10, BR-12, BR-15, BR-16 |
| UC-05 | `services/findings.py`, `services/workorders.py`, `api/jobs.py` | Bulgu kaydı (renk, not, en çok 5 fotoğraf; KT-2; fotoğraflar yetki ve sayı denetiminden sonra okunur ve temizlenir); bulguya bağlı fiyatsız kalem önerisi; İşlerim listesi; teknisyenin fiyatsız iş görünümü ve geçişleri; danışmanın iş emrinde bulgular | FR-09, FR-10, BR-09, BR-12, BR-13 |

UC-01'in öneriden farkları: ayarlar `services/staff.py` yerine ayrı `services/shop.py` modülündedir (personel ile servis ayarı ayrı konulardır). `list_staff` pasif personeli de döner; `include_inactive` parametresi yoktur, çünkü ayarlar ekranı pasif personeli de gösterir. `new_captcha() -> tuple[str, int]` ve `check_captcha` yerine soru veritabanında durur (`new_captcha`, `captcha_for`) ve `authenticate` yanıtı kendisi denetler; böylece yanıt istemciye hiç gitmez ve soru tek kullanımlıktır. `GET /api/auth/captcha` yerine `POST /api/auth/captcha` vardır, çünkü yol soru kaydı açar. `failed_attempts_since_last_login` ve `ensure_first_manager` yazılmadı; ilkinin yerini `captcha_required` aldı, ikincisi yayın kararıyla (Faz 4) gelir. `change_password` `actor` yerine `staff_id` alır: geçici parolalı personel iş yapamaz ama parolasını değiştirebilir. `GET /api/settings` ayar henüz kaydedilmediyse `null` döner.

UC-02'nin öneriden farkları: `search` `SearchResult` döner (eşleşmeler ve plaka önerisi `plate_candidate`). Müşteri arama `search_customers` fonksiyonudur. `format_plate` yabancı plaka için `foreign` alır. Telefon gösterimi için `format_phone` ve `mask_phone` eklendi.

UC-03'ün öneriden farkları: `last_km` yerine `last_reading` okumanın kendisini döner (araç kartı ve kabul formu tarihi de gösterir); `open_work_order` eklendi. İkisi `vehicle_card` sonucunda da yer alır (`last_reading`, `open_work_order`), kabul formu kartı okur. `create_intake` `km_in` için `None` da alır (boş alan, alan hatası olur). Açık iş emri varken `DuplicateError` döner (`field` `vehicle_id`, `existing_id` açık iş emri). Kayıtlı kabulü göstermek için `intake_record` ve `GET /api/work-orders/{id}/intake` eklendi; iş emri yolu UC-04'tedir. Fotoğraflar `photo_front`, `photo_rear`, `photo_left`, `photo_right` ve birden çok `photo_damage` alanıyla gelir; en çok 4 hasar fotoğrafı. İş emri numarası yıl ve yıl içindeki sıradır (`2026-0001`).

UC-04'ün öneriden farkları: iptal ayrı bir yol değildir; `POST /api/work-orders/{id}/transitions` gerekçeyle iptali de yapar (`change_status`), çünkü iptal BR-12 tablosunun bir geçişidir. Geçmiş ayrı bir yol değildir; `GET /api/work-orders/{id}` geçmişi, kalemleri, tutarları, personelin yapabildiği geçişleri (`transitions`), kalem düzenlenebilirliğini (`lines_open`) ve saat ücreti ile KDV varsayılanını (`defaults`) birlikte döner. Durumu değiştiren her yol bu detayı döner. Atamadan sonraki değişiklik için `reschedule` ve `PUT /api/work-orders/{id}/schedule` eklendi (teknisyen ya da söz verilen zaman; durum değişmez). Atanabilecek teknisyenler `GET /api/technicians`'tadır. Kalem güncellemesi bütün alanları gönderir: `PATCH` yerine `PUT /api/lines/{id}`. `add_line` ve `update_line` alanları `LineInput` değer nesnesinde alır; `finding_id` UC-05'e kaldı. `totals(lines)` saf fonksiyondur ve `session` almaz. `board` kolonları `BOARD_COLUMNS` sırasıyla döner. Kalem yalnız Açık, Teşhis ve İşlemde durumlarında eklenir, değiştirilir ve silinir; Onay bekliyor'da müşterinin gördüğü fiyat değişmez (BR-10). `workflow.GUARDS`'a iki koruma eklendi: Açık'tan çıkış teknisyen ister; İşlemde'den Teslime hazır'a geçiş önerilen kalem varken reddedilir (biçimsel modeldeki `WorkDone`). Saat dilimi olmadan gelen söz verilen zaman İstanbul saatidir.

UC-05'in öneriden farkları: ayrı `services/technician.py` yoktur. Bulgu `services/findings.py`'dedir (`add_finding`, `finding_views`); kalem ve iş emri görünümleri `services/workorders.py`'de kaldı (`propose_line`, `my_jobs`, `job_view`), çünkü kalem denetimi (`_work_values`) ve kart sorgusu orada. `propose_line` alanları `ProposalInput` değer nesnesinde alır; `dtc_code` girdisi yoktur (UC-05 istemiyor). `job_detail` yerine `job_view` vardır ve kabul belgesini içermez; iş ekranı kabulü UC-03'teki `GET /api/work-orders/{id}/intake` yolundan okur. Teknisyenin görünümü fiyatlı detaydan ayrıldı: `work_order_view` ve `GET /api/work-orders/{id}` artık yalnız yönetici ve danışmana açıktır (`MANAGE_WORK_ORDER`, matristeki "fiyatlandırma" satırı); UC-04'te teknisyen bu yanıtla fiyatları ve toplamı görüyordu (FR-10 ile çelişki). `JobOut` ve `JobCardOut` fiyat, tutar ve KDV alanı taşımaz. Yollar: `GET /api/my-jobs`, `GET /api/my-jobs/{id}`, `POST /api/my-jobs/{id}/transitions` (eklendi; `api/workorders.py`'deki her masa yolu teknisyene servis çağrısından önce 403 verir, `require_desk`), `POST /api/work-orders/{id}/findings` ve `POST /api/findings/{id}/lines`; değiştiren yollar `JobOut` döner. Öneri gövdesi bilinmeyen alanı (ör. `unit_price_try`) 400 ile reddeder. Bulgu ve öneri yalnız Teşhis ve İşlemde'de eklenir; Faz 1 incelemesindeki YN-03 önerisi (Onay bekliyor'da da) ekip kararına kaldı. Önerinin KDV oranı servis ayarının varsayılanıdır (ayar yoksa %20); danışman kalemi fiyatlarken değiştirir. `WorkOrderOut`'a `findings`, `LineOut`'a `finding_id` eklendi. Şema değişmedi (`finding`, `photo.finding_id` ve `line_item.finding_id` vardı).

### Kodlanmayanlar

Bu satırlar öneridir. Bir use case kodlanınca satırı yukarıdaki tabloya kısalarak taşınır.

| UC | Servis modülü ve fonksiyonlar | API yolları | FR |
|---|---|---|---|
| UC-06 | `services/approvals.py`: `request_approval(session, clock, actor, work_order_id, base_url) -> ApprovalRequest` (link ve hazır mesaj metni) · `customer_view(session, token) -> CustomerView \| None` · `submit_customer_decision(session, clock, token, decisions: dict[int, Decision], shown_ids: frozenset[int], approver_name, declaration_accepted) -> DecisionResult` · `record_phone_decision(session, clock, actor, work_order_id, decisions: dict[int, Decision], approver_name) -> Approval` | `POST /api/work-orders/{id}/approval-request` · `POST /api/work-orders/{id}/phone-decision` · `GET /api/public/links/{token}` · `POST /api/public/links/{token}/decision` · `GET /api/public/links/{token}/photos/{photo_id}` | FR-11, FR-12, FR-13 |
| UC-07 | `services/delivery.py`: `closing_checklist(session, actor, work_order_id, km_out=None, received_by_name=None, declaration_accepted=False) -> Checklist` · `close_work_order(session, clock, actor, work_order_id, km_out, received_by_name, declaration_accepted) -> ServiceSlip` (fiş, durum geçişi, link kapanışı tek işlemde) · `slip_view(session, actor, work_order_id) -> SlipView` | `GET /api/work-orders/{id}/closing-checklist` · `POST /api/work-orders/{id}/close` · `GET /api/work-orders/{id}/slip` | FR-14 |

## Ön yüz modülleri

Kodlanan modüllerin (`api/`, `styles/tokens.css`, ilk bileşenler, `Select`, `Checkbox`, `SegmentedControl`, `TextArea`, `PhotoTile`, `labels.ts`, giriş, parola değişimi, ana sayfa, ayarlar, personel çerçevesi, genel arama, hızlı araç kaydı, araç kartı, kabul ve iş emri başlığıyla kabul belgesi, atölye panosu, iş emri detayı, `ApprovalBadge`, işlerim, iş detayı ve bulgu, `FindingBadge`) kaynağı koddur. Kalan satırlar öneridir.

| Modül | İçerik |
|---|---|
| `frontend/src/api/` | API istemcisi: OpenAPI'den üretilen türler (ADR-018), CSRF başlığını ekleyen `fetch` sarmalayıcısı, hata gövdesini mesaja çeviren yardımcı |
| `frontend/src/styles/tokens.css` | Tasarım sistemi token'ları (CSS değişkenleri, `--sf-` önekli) |
| `frontend/src/components/` | Tasarım sistemi bileşenleri, tasarım sistemindeki adlarla: `Button`, `IconButton`, `TextField`, `TextArea`, `Select`, `Checkbox`, `SegmentedControl`, `Tabs`, `Chip`, `StatusBadge`, `ApprovalBadge`, `FindingIndicator`, `LicensePlate`, `PhotoTile`, `Card`, `Table`, `KeyValueRow`, `Banner`, `Toast`, `EmptyState`, `Dialog`, `BottomSheet`, `Stepper`; desenler `WorkOrderCard`, `LineItemRow`, `ApprovalItem` |
| `frontend/src/labels.ts` | Durum, onay, bulgu ve rol adları (gereksinimlerdeki Türkçe adlar) |
| `frontend/src/pages/staff/` | Personel ekranları: giriş, parola değişimi, atölye panosu, arama, araç kartı, hızlı araç kaydı, kabul, iş emri, kapanış ve servis fişi, ayarlar, işlerim, iş detayı ve bulgu |
| `frontend/src/pages/customer/` | Müşteri onay sayfası (`/l/:token`); yalnız `/api/public/links/` yollarını çağırır |

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 25.11.2026 | İlk taslak: ortak kurallar, 4 ortak modül, 7 use case için 8 modül, Streamlit arayüz modülleri (commit edilmedi) |
| v0.2 | 25.11.2026 | Arayüz yığını FastAPI + React oldu: her use case'e API yolları, `sessions`, `api/app.py` ve `api/deps.py` modülleri, ön yüz modülleri eklendi; Streamlit modülleri çıkarıldı |
| v0.3 | 04.12.2026 | Ad kuralının kaynağı olarak `CLAUDE.md` atfı kaldırıldı (dosya artık depoda değil) |
| v0.4 | 04.12.2026 | Ortak modüller iskelet PR'ındaki koda göre güncellendi. `sessions`: `end_session` ve `end_all_sessions` `clock` alır; `resolve_staff` ve `verify_csrf` eklendi. `access`: `require_assigned`, `permissions_for`, `Action.VIEW_WORK_ORDER` (FR-09) ve `System` eklendi. `api/deps.py`'deki `clock` bağımlılığının adı `get_clock` oldu; `current_staff`, `CSRF_EXEMPT` ve tür kısaltmaları eklendi. `services/auth.py` ve `api/auth.py` alt kümeleri, `repository/codes.py`, `main.py`, `openapi.py`, `create_manager.py` ve `demo_data.py` satırları eklendi. Ortak kurallara sahiplik denetimi, `SYSTEM`, kod değerlerinin sahibi ve uygulama genelindeki CSRF denetimi yazıldı |
| v0.5 | 05.12.2026 | Kodlanan ortak modüllerin imza tablosu kaldırıldı; modül başına sahip olduğu konu yazıldı. İmzaların kaynağı kod. Use case ve ön yüz bölümlerine "öneri" notu eklendi |
| v0.6 | 05.12.2026 | UC-01 kodlandı: iki öneri satırı yerine 3 modül satırı (`auth`, `staff`, `shop`) ve öneriden farkları yazıldı; `services/auth.py` ortak modüller tablosundan use case tablosuna taşındı |
| v0.7 | 05.12.2026 | UC-02 kodlandı; satırı modül adı ve sahip olduğu konuya kısaldı. Öneriden sapmalar: `search` `SearchResult` döner (eşleşmeler ve plaka önerisi `plate_candidate`); müşteri arama `search_customers`; `format_plate` yabancı plaka için `foreign` alır; telefon gösterimi için `format_phone` ve `mask_phone` eklendi. Ortak kurallara `DuplicateError`, `field` ve `existing_id` yazıldı (ADR-007 güncellemesi) |
| v0.8 | 05.12.2026 | UC-03 kodlandı; satırı modül adı ve sahip olduğu konuya kısaldı. Öneriden sapmalar: `last_reading` ve `open_work_order` (araç kartında da), `intake_record` ve `GET /api/work-orders/{id}/intake`, fotoğraf alan adları, `DuplicateError` ile açık iş emri, iş emri numarası biçimi |
| v0.9 | 05.12.2026 | UC-02 satırı UC-01 ve UC-03 gibi kodlananlar tablosuna taşındı; öneriden farkları tablonun altına yazıldı |
| v0.10 | 05.12.2026 | UC-04 kodlandı; satırı modül adı ve sahip olduğu konuya kısaldı. Öneriden sapmalar: iptal ve geçmiş ayrı yol değil, `reschedule` ve `technicians` eklendi, kalem güncellemesi `PUT`, kalem yalnız Açık, Teşhis ve İşlemde'de değişir, `GUARDS`'a iki koruma |
| v0.11 | 06.12.2026 | UC-05 kodlandı; satırı kodlananlar tablosuna taşındı. Öneriden sapmalar: `technician.py` yerine `findings.py` ve `workorders.py`, `job_view`, fiyatlı detay yalnız masaya, `POST /api/my-jobs/{id}/transitions` eklendi, öneri gövdesi fiyat alanını reddeder, bulgu ve öneri yalnız Teşhis ve İşlemde'de |
| v0.12 | 06.12.2026 | Masa yolları (`api/workorders.py`) yetkiyi yönlendirici bağımlılığı `require_desk` ile, servis çağrısından önce denetler. Önceden masa geçiş yolu teknisyenin isteğini servise verip yanıtı sonra reddediyordu; teknisyen 403 yerine 404 ya da 409 alıyordu |
