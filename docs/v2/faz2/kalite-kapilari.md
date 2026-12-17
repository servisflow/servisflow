# Faz 2 · Kalite kapıları

> **Durum:** v0.5 taslak · 07.12.2026 · biçimsel modelde D6 eklendi (UC-06: onay isteğini geri çekme) · ekip incelemesi bekliyor

Kalite kapısı, bir çıktının sonraki aşamaya geçmesi için sağlaması gereken ölçülebilir koşullar kümesidir. v1'de 4 kapı vardı (gereksinim, PR, test, devreye alma). v2'de ekranlar koda geçmeden önce denetlensin diye bir **tasarım kapısı** eklendi. Zorlanabilen her kural bir araçla denetlenir ([doğrulama çerçevesi](dogrulama-cercevesi.md), Bölüm 3.2). Kontrol listelerinde yalnız yargı gerektiren maddeler kalır. Kapıyı açan kişi, çıktıyı üretenden farklıdır.

## 1. Kapılar

| Kapı | Ne zaman | Geçiş koşulları | Denetim | Kapıyı açan (öneri) |
|---|---|---|---|---|
| **KK-1 Belge kapısı** | Her faz kapanmadan önce | Önceki fazın inceleme kaydı yazıldı · Yüksek önemli bulgular kapandı · her Must hikâyesi bir use case'e, FR'ye ve özellik dosyasına bağlı · belgelerin durum satırı ve değişiklik geçmişi güncel · açık soruların her birinin sahibi var | İnceleme toplantısı, Bölüm 3.1 kontrol listesi, izlenebilirlik matrisi, `tools/check_docs.py` (CI) | Üye 7 ve ilgili belge sahibi |
| **KK-2 Tasarım kapısı** | Bir ekran koda geçmeden önce; ekran kodlandıktan sonra otomatik denetimler | Bölüm 3.2 kontrol listesi · ekran kodlanınca kontrast ve 360 px denetimleri geçer | Figma ekranı, kontrol listesi, axe-core ve sürücü | Üye 4 ve use case sahibi |
| **KK-3 Birleştirme (PR) kapısı** | Her PR, `v2`'ye ya da `main`'e birleşmeden önce | CI'daki kontrollerin tamamı geçer (Bölüm 2) · doğrulayıcı raporu PASS ya da PASS+NOTES; kanıt PR'da · PR'ı açan dışında 1 ekip üyesinin onayı · ilgili issue bağlı · inceleme bulguları KR-NN olarak kayıtlı | GitHub Actions, doğrulayıcı raporu, dal koruma kuralı, Bölüm 3.3 kontrol listesi | PR'ı açan dışındaki üye |
| **KK-4 Test tamamlama kapısı** | Faz 4 sonu | Tam tarama yapıldı: her özellik PASS ya da gerekçesi yazılı "erişilemedi" · keşif turu yapıldı · Kritik ve Yüksek açık hata 0 · TLA+ modeli D1 – D6'i denetledi · kullanılabilirlik testi eşikleri ölçüldü; karşılanmayan eşik için iyileştirme kararı yazılı · McCabe raporu modül bazında yorumlandı | Tam tarama ve keşif turu sonuç tablosu, GitHub issue'ları, model çıktısı, radon raporu | Üye 7 |
| **KK-5 Yayın kapısı** | `v2` → `main` sürüm PR'ından ve bulut yayınından önce | KK-4 geçildi · `v2`'de CI yeşil · temiz bir makinede README'deki kurulum denendi · bulutta tam tarama ve keşif turu yapıldı · depoda gizli bilgi yok · bilinen kısıtlar (geçici disk) yazıldı · demo verisi sentetik | Kurulum denemesi, bulutta tam tarama, GitHub secret scanning, yayın kaydı | Üye 5 ve Üye 7 |

FAIL ya da "belirsiz" sonuçlu bir doğrulayıcı raporu varken PR birleşmez. Doğrulayıcı raporu onay değildir; onayı ekip üyesi verir.

## 2. KK-3'ün otomatik kontrolleri (CI)

`.github/workflows/ci.yml`, `main` ve `v2` dallarına her push'ta ve hangi dala açılırsa açılsın her PR'da çalışır. 2 iş paralel koşar: `arka-uc` (Python 3.11) ve `on-yuz` (Node.js 24, `frontend/` klasöründe). Her iş önce bağımlılıkları kurar: `arka-uc` için `pip install -r requirements.txt -r requirements-dev.txt`, `on-yuz` için `npm ci`. Sonra aşağıdaki adımları tablodaki sırayla çalıştırır.

`python tools/run_ci.py` aynı adımları yerelde aynı sırayla çalıştırır. Tek işi çalıştırmak için `--job arka-uc` ya da `--job on-yuz` ekle.

**Arka uç işi (`arka-uc`)**

| Sıra | Kontrol | Komut | Eşik | Bağlı gereksinim |
|:---:|---|---|---|---|
| 1 | Biçim | `black --check src tests tools` | Fark 0 | NFR-01 |
| 2 | Stil ve statik hata | `flake8 src tests tools` | Uyarı 0 | NFR-01 |
| 3 | Katman sınırları | `lint-imports` (import-linter; sözleşmeler `pyproject.toml`'da) | Sözleşme ihlali 0 | ADR-001 |
| 4 | Yasak API kuralları (saat, `float`, bölme) | `python tools/check_forbidden_api.py src` | İhlal 0 | BR-01, BR-15 |
| 5 | Kod güvenliği | `bandit -r src --severity-level high` | Yüksek önemli bulgu 0 | NFR-03 |
| 6 | Hedefli güvenlik kuralları | `bandit -r src -t B311,B608` | B311 (rastgelelik) ve B608 (SQL) bulgusu 0, her önem derecesinde | NFR-03, NFR-05 |
| 7 | Bağımlılık güvenliği | `pip-audit -r requirements.txt -r requirements-dev.txt` | Bilinen açığı olan bağımlılık 0 | NFR-03 |
| 8 | McCabe raporu | `radon cc src -s -a` | Eşik yok; rapor CI günlüğünde kalır | NFR-01 |
| 9 | McCabe eşiği | `xenon src --max-absolute B --max-modules B --max-average A` | Blok başına McCabe ≤ 10 (B); modül ortalaması ≤ 10 (B); genel ortalama ≤ 5 (A) | NFR-01 |
| 10 | Testler ve kapsama | `pytest --cov --cov-report=term-missing` (birim, entegrasyon, mimari testler, Hypothesis) | Başarısız test 0; `api`, `services`, `repository` satır ve dal kapsaması ≥ %80 | Tüm FR, NFR-02 |
| 11 | Belge tutarlılığı | `python tools/check_docs.py docs/v2` | Kırık bağlantı ya da bölüm çapası, sürüm uyumsuzluğu, tanımsız kod 0 | KK-1 |

6. adım ayrıdır, çünkü 5. adım yalnız yüksek önemli bulguları sayar. bandit, B608'i orta, B311'i düşük önemli sayar. Bu yüzden 5. adım ikisini de kaçırır. 6. adım bu 2 kuralı her önem derecesinde çalıştırır ([kural tablosu](dogrulama-cercevesi.md#32-kural-tablosu)).

**Ön yüz işi (`on-yuz`)**

| Sıra | Kontrol | Komut | Eşik | Bağlı gereksinim |
|:---:|---|---|---|---|
| 1 | Stil, karmaşıklık ve güvenli kod kuralları | `npm run lint` (ESLint, Prettier dahil; `--max-warnings 0`) | Hata ve uyarı 0; `complexity` ≤ 10; `react/no-danger`; `localStorage` ve `sessionStorage` yasak | NFR-01, NFR-14 |
| 2 | Token kullanımı | `npm run lint:css` (stylelint) | `src/` altındaki CSS dosyalarında sabit renk ve token dışı boşluk 0; `tokens.css` muaf | Tasarım sistemi |
| 3 | Tür denetimi | `npm run typecheck` (`tsc`, katı mod) | Hata 0 | NFR-01 |
| 4 | Testler ve kapsama | `npm run test:coverage` (Vitest) | Başarısız test 0; satır, dal, fonksiyon ve deyim kapsaması ≥ %70 | NFR-02 |
| 5 | Bağımlılık güvenliği | `npm audit --audit-level=high` | Yüksek ya da kritik önemli açık 0 | NFR-03 |
| 6 | Derleme | `npm run build` (Vite) | Derleme başarılı | NFR-13 |

Kontrollerden biri başarısızsa PR birleşmez. Bir eşiği yalnız ekip kararıyla ve gerekçesini PR'a yazarak geçici olarak düşür.

Her yeni kuralı, bilerek bozulmuş bir örnekte kaldığını göstererek ekle. Her kuralın hata mesajı kullanılacak fonksiyonu, türü ya da dosyayı söyler.

Sürücüyle yapılan sistem doğrulamasını CI değil, doğrulayıcı yapar. Doğrulayıcı sonucu ve kanıtı PR'a yazar. Yeşil CI tek başına doğrulama sayılmaz.

## 3. Kontrol listeleri

### 3.1. Belge kapısı (KK-1)

- Belge, dersin o faz için istediği maddeyi karşılıyor mu?
- Her gereksinim tek anlamlı, doğrulanabilir, tutarlı, eksiksiz ve izlenebilir mi (ISO/IEC/IEEE 29148)?
- Atıf yapılan her kod (UC, FR, BR, NFR, KT, D) tanımlı mı; bağlantılar çalışıyor mu? Bağlantıları, bölüm çapalarını, sürümleri ve KT, D ve B kodlarını `tools/check_docs.py` denetler; kalan kodlara inceleyen bakar.
- Gerçekleşmemiş bir test, inceleme ya da ölçüm yapılmış gibi yazılmış mı?
- Öneri durumundaki kararlar açıkça "öneri" olarak işaretli mi?
- Belgede öğrenci numarası, gerçek müşteri verisi ya da rakip ekran görüntüsü var mı?

### 3.2. Tasarım kapısı (KK-2)

Kontrast (axe-core), 360 px'te yatay kaydırma (sürücü) ve token kullanımı (stylelint) otomatik denetlenir. İnceleyen şunlara bakar:

- Ekran, Figma'da ServisFlow DS bileşenleriyle kurulmuş mu? Bağlı olduğu use case ve FR belli mi?
- Durum, onay ve bulgu adları gereksinimlerle aynı mı (örnek: "Teslime hazır", "Şimdilik değil")?
- Boş, hata ve yükleniyor hâlleri tasarlanmış mı?
- Renk hiçbir yerde tek bilgi kaynağı değil mi? Durum, bulgu ve gecikme metinle de yazıyor mu?
- İçerik kuralları uygulanmış mı: tutar `4.680,00 TL`, tarih `24.11.2026 14:30`, plaka `34 ABC 123` biçiminde mi?
- Ekrandaki bileşenler tasarım sistemindeki adlarla (`StatusBadge`, `LicensePlate` …) kurulmuş mu?

### 3.3. Kod incelemesi (KK-3)

Zorlanabilir maddeler [kural tablosundadır](dogrulama-cercevesi.md#32-kural-tablosu); onları CI ve doğrulayıcı denetler. İnceleyen, onay vermeden önce yalnız yargı maddelerine bakar:

- **Amaç:** Değişiklik istenen davranışı yapıyor mu? Kanıt bunu gösteriyor mu?
- **Testler:** Testler davranışı mı denetliyor? Yeni test en az 1 kez kaldı mı ([çerçeve, Bölüm 3.3](dogrulama-cercevesi.md#33-test-yazma-kuralları))?
- **Kayıt sahipliği:** Kullanıcı başka bir kullanıcının kaydına kimlikle erişemiyor mu? Bunu bir test gösteriyor mu?
- **Onay ve kapanış:** Tek veritabanı işleminde mi? Onay tutarı anlık kopya mı?
- **Günlükler:** Günlüğe parola, link anahtarı ya da kişisel veri yazılıyor mu?
- **API girdisi:** Pydantic şeması iş kuralının sınırlarını içeriyor mu?
- **Bağımlılık:** Yeni bir bağımlılık eklendiyse gerekçesi PR'da yazılı mı (R-29)?
- **Kopyalanan geçici çözüm:** Kodda başka yerlere kopyalanabilecek bir geçici çözüm var mı? Varsa bahçıvana bildir.
- **Tekrarlanan düzeltme:** Bu düzeltme daha önce de yapıldı mı? Yapıldıysa kural tablosuna bir satır eklendi mi?

## 4. Dal koruma kuralları

| Dal | Kural |
|---|---|
| `main` | Doğrudan push yasak · birleştirme yalnız PR ile · CI başarılı olmalı · PR'ı açan dışında en az 1 onay · onaydan sonra yeni commit gelirse onay geçersiz · kural yöneticilere de uygulanır (v1'den beri açık) |
| `v2` | Aynı kuralın `v2` için de açılması önerilir; açılana kadar `v2`'ye birleştirmeler de PR ve onayla yapılır |

`v2` → `main` sürüm PR'ı yalnız KK-5 geçildikten sonra açılır.

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 25.11.2026 | İlk taslak: beş kapı, CI kontrolleri, üç kontrol listesi, dal koruma |
| v0.2 | 25.11.2026 | Arayüz yığını FastAPI + React oldu: CI'ya ön yüz işi eklendi; tasarım kapısı ve kod incelemesi listeleri API ve ön yüz maddeleriyle güncellendi |
| v0.3 | 04.12.2026 | [Doğrulama çerçevesine](dogrulama-cercevesi.md) göre sadeleşti: KK-3'e doğrulayıcı raporu, KK-4 ve KK-5'e tam tarama ve keşif turu eklendi; CI'ya katman sınırları, yasak API kuralları ve stylelint eklendi; kontrol listelerinin zorlanabilir maddeleri kural tablosuna taşındı, yalnız yargı maddeleri kaldı; belge tutarlılık betiği (`tools/check_docs.py`) CI'a ve KK-1'e eklendi |
| v0.4 | 04.12.2026 | Bölüm 2'nin iki tablosu iskelet PR'ındaki `.github/workflows/ci.yml` ile eşlendi: iş adları (`arka-uc`, `on-yuz`), adım sırası ve komutlar yazıldı; bandit B311 ve B608 için ayrı adım ve gerekçesi eklendi; radon ve xenon iki adım, pytest ve kapsama tek adım oldu; ön yüz eşikleri komutlara göre düzeltildi. `tools/run_ci.py` eklendi |
| v0.5 | 07.12.2026 | Biçimsel modele D6 eklendi (yazılan karar, karar verenin gördüğü fiyat içindir; UC-06'da onay isteğini geri çekme ile geldi): D1 – D5 anan satırlar D1 – D6 oldu |
