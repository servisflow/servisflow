# Faz 3 · Kod inceleme kayıtları

> **Durum:** v0.4 · 09.12.2026 · 6 kayıt: KR-01, KR-02 (UC-06), KR-03 – KR-06 (UC-07); hepsi ertelendi.

Her PR'ın incelemesinde çıkan bulgular burada KR-NN numarasıyla tutulur (v1'deki gibi). İnceleyen [kalite kapıları](../faz2/kalite-kapilari.md) Bölüm 3.3'teki listeye bakar.

## Kayıt kuralları

- Bulguyu inceleyen yazar; kayda yalnız incelemede gerçekten gözlenen şey girer.
- Düzelten, bulguyu önce yerelde yeniden üretir, sonra düzeltir ve mümkünse bulguyu yakalayan bir test ekler ([test planı](../faz2/test-plani.md), Bölüm 6).
- **Önem dereceleri:** Yüksek = yanlış tutar, veri kaybı ya da güvenlik açığı · Orta = bir iş kuralı ya da kod kuralı ihlali · Düşük = okunabilirlik, adlandırma.
- Tasarımdan sapmalar (ADR-015) "tasarım" türüyle kaydedilir.

## Kayıtlar

| No | PR | Dosya / fonksiyon | Bulgu | Tür | Önem | Karar | Düzeltme ve test |
|---|---|---|---|---|:---:|---|---|
| KR-01 | UC-06 (uc-06-ek-is-onayi) | `frontend/src/pages/customer/SignatureSheet.tsx`; `frontend/src/pages/customer/ApprovalPage.tsx` `reload` | Araç sahibi imza alt sayfasındayken danışman iş emrini iptal eder. Gönderim 404 alır. `SignatureSheet` yalnız 409'da `onConflict` çağırdığı için alt sayfa satır içi hatayla açık kalır. Alt sayfa kapanınca iptal edilen iş emrinin bilgileri ekranda kalır; servis telefonlu geçersiz link sayfası gelmez. Ayrıca 409'dan sonraki yenileme 404 alırsa `reload` geçersiz ekranı `fetchShopContact()` çağırmadan kurar; sayfa telefonsuz "Servisimiz" yazar (UC-06 4a). Kayıt yazılmaz; veri riski yok. | hata | Düşük | ertelendi | Yerelde yeniden üretilmedi. Öneri: 404'te de geçersiz link ekranına geç ve servis iletişimini oku; ön yüz testiyle göster. |
| KR-02 | UC-06 (uc-06-ek-is-onayi) | `src/servisflow/api/approvals.py` `phone_decision`; `frontend/src/pages/staff/Approvals.tsx` | Yol `DecisionOutcome`'u atar. Aynı kararlar önce linkten gelmişse telefon kararı 200 döner ve ekran "Telefon kararı kaydedildi." der. Telefon kaydı yazılmamıştır; yalnız imzalı link kaydı vardır (FR-13). | hata | Düşük | ertelendi | Yerelde yeniden üretilmedi. Öneri: yanıt sonucu taşısın; `already_recorded`'da ekran kararın önceden kaydedildiğini söylesin. API ve ön yüz testiyle göster. |
| KR-03 | UC-07 (uc-07-teslim) | `src/servisflow/services/delivery.py` `close_work_order`; `src/servisflow/services/workflow.py` `transition` | Servis katmanı aynı iş emrini önbellekteki eski durumla iki oturumda kapatırsa `transition` hedef durumda erken döner; ikinci fiş yazılmak istenir ve `IntegrityError` alınır, `ConflictError` değil. HTTP yolu yazma kilidiyle korunur; uygulamadan tetiklenemez. | hata | Düşük | ertelendi | Yerelde yeniden üretilmedi. Öneri: kapanış güncel durumu okusun; koşullu güncelleme uygulanmazsa `ALREADY_DELIVERED` versin. |
| KR-04 | UC-07 (uc-07-teslim) | `frontend/src/pages/staff/closingChecklist.ts` | 2.000.000'dan büyük çıkış km "Giriş km'sinden küçük olamaz" diye gösterilir; üst sınır yazılmaz ve kapatma kapalı kalır. Yanlış kayıt olmaz. | hata | Düşük | ertelendi | Yerelde yeniden üretilmedi. Öneri: üst sınırı kendi metniyle göster. |
| KR-05 | UC-07 (uc-07-teslim) | `src/servisflow/services/delivery.py` | Kapanış saati iki kez okunur (denetimde ve geçişte); fişteki teslim zamanı iş emrinin kapanış zamanından birkaç milisaniye önce olabilir. | hata | Düşük | ertelendi | Yerelde yeniden üretilmedi. Öneri: saati bir kez okuyup geçişe ver. |
| KR-06 | UC-07 (uc-07-teslim) | `src/servisflow/api/delivery.py` `HandoverIn` | `next_service_date` gevşek `date` türündedir; sayı ya da rakam dizisi Unix zamanı olarak okunur. Ekran yalnız `YYYY-AA-GG` gönderir. | hata | Düşük | ertelendi | Yerelde yeniden üretilmedi. Öneri: katı tarih türü kullan. |

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 25.11.2026 | Kayıt kuralları ve boş tablo |
| v0.2 | 04.12.2026 | Düzeltme kuralının kaynağı `CLAUDE.md` yerine test planı oldu (`CLAUDE.md` artık depoda değil) |
| v0.3 | 07.12.2026 | İlk 2 kayıt: UC-06 incelemesinin düşük önemli 2 bulgusu (KR-01, KR-02) ertelendi |
| v0.4 | 09.12.2026 | KR-03 – KR-06: UC-07 incelemesinin uygulamadan tetiklenemeyen ya da düşük önemli 4 bulgusu ertelendi |
