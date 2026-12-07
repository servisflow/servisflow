# Faz 3 · Kod inceleme kayıtları

> **Durum:** v0.3 · 07.12.2026 · ilk 2 kayıt (KR-01, KR-02; UC-06 incelemesi, ertelendi).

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

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 25.11.2026 | Kayıt kuralları ve boş tablo |
| v0.2 | 04.12.2026 | Düzeltme kuralının kaynağı `CLAUDE.md` yerine test planı oldu (`CLAUDE.md` artık depoda değil) |
| v0.3 | 07.12.2026 | İlk 2 kayıt: UC-06 incelemesinin düşük önemli 2 bulgusu (KR-01, KR-02) ertelendi |
