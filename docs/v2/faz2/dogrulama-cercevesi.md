# Faz 2 · Doğrulama çerçevesi

> **Durum:** v0.19 taslak · 10.12.2026 · UC-14: Bölüm 3.7'deki çevrimdışı kuyruk testleri kodlandı · ekip incelemesi bekliyor
>
> Bu belge ServisFlow v2'nin test ve doğrulama çerçevesini tanımlar. Çerçeveyi kodlamadan önce belirleriz. Tek tek test senaryolarını bu belgeye yazmayız. Çerçeve, Lauren Tan'ın (poteto) yaklaşımına ve pstack'e dayanır (Bölüm 2). [test-plani.md](test-plani.md) ve [kalite-kapilari.md](kalite-kapilari.md) bu belgeye göre sadeleşti (Bölüm 5).

<details>
<summary>Yazım kuralları (ASD-STE100'ün Türkçe uyarlaması)</summary>

- Bir cümlede bir bilgi verilir. Talimat cümlesi en çok 20, açıklama cümlesi en çok 25 sözcüktür.
- Talimat emir kipindedir: "Testi çalıştır."
- Açıklamada özne bellidir: "CI testleri çalıştırır."
- Bir terimin tek anlamı vardır. Terimler Bölüm 1'dedir.
- "Gerekirse", "uygun", "çeşitli", "vb." gibi belirsiz sözcükler kullanılmaz.
- Sayılar rakamla yazılır. Paragraf en çok 6 cümledir.
- Kısıt ya da uyarı, ilgili adımdan önce gelir.

</details>

## 1. Terimler

| Terim | Anlam |
|---|---|
| **Test** | Kodla yazılmış, her çalıştırmada aynı sonucu veren denetim. Sonucu "geçti" ya da "kaldı"dır. Örnek: pytest, Vitest. |
| **Doğrulama** | Bir değişikliğin kullanıcıya görünen davranışını çalışan uygulamada denetlemek. |
| **Kanıt** | Doğrulamanın ürettiği ve bir insanın açıp denetleyebildiği dosya. Örnek: ekran görüntüsü, video, erişilebilirlik ağacı (ARIA) çıktısı, komut çıktısı, veritabanı okuması. |
| **Özellik haritası** | Kullanıcıya görünen özelliklerin listesi. Her özellik için şunları yazar: özelliğe nasıl ulaşılır, nasıl sürülür, ne kanıtlar. |
| **Sürücü** | Uygulamayı başlatan, kullanıcı gibi kullanan ve kanıt toplayan komut satırı aracı. |
| **Doğrulayıcı** | Değişikliği yazmamış ve onu çalışan uygulamada süren ajan ya da ekip üyesi. |
| **Değişmez** | Uygulamanın her durumunda doğru kalan kural. |
| **Sert kural** | İhlal edildiğinde CI'ı kırmızı yapan kural. |
| **Yumuşak kural** | Yazılı olan ama hiçbir aracın zorlamadığı kural. |
| **Tam tarama** | Özellik haritasındaki her özelliği baştan sona sürmek. |
| **Keşif turu** | Doğrulayıcının uygulamayı plansız, gerçek kullanıcı gibi kullanarak hata araması (fuzzing). |

## 2. Dayanak: Lauren Tan nasıl test ediyor?

### 2.1. Kaynaklar

| Kod | Kaynak | Not |
|---|---|---|
| LT1 | "All Code Is Slop (Except Mine)", AI Engineer Code Summit, YouTube `O_zcc6Xl12g`, 17:31 | 52 slaytın hepsi incelendi |
| LT2 | Colin Matthews ile söyleşi, YouTube `Zc07HI9Ppxk`, ~59 dk | Ekran paylaşımı var: doğrulama becerisi ve özellik haritası dosyaları |
| LT3 | Matt Pocock ile canlı yayın, YouTube `MN9dGgmLyso`, ~65 dk | Yalnız konuşma; ekran paylaşımı yok |
| LT4 | "i shipped 2000 PRs (good) last month", X (@poteto), 21.09.2026, 38:01 | Paylaşımlarda "2,500 PRs" adıyla geçer. 42 slaytın hepsi incelendi. |
| PS | pstack 0.15.51 (`cursor/plugins`): doğrulama ve biçimsel doğrulama becerileri, `statechart`, test ilkeleri, `tdd`, `correct`, Shipping ve Bug fix playbook'ları, rehberin 6. bölümü | Birincil kaynak |

Zaman damgaları videodaki dakika:saniyedir. Alıntılar otomatik altyazıdan çevrildi.

### 2.2. Bulgular

| # | Bulgu | Kaynak |
|---|---|---|
| B1 | Doğrulama en önemli adımdır. Ajan kodu kendisi çalıştıramazsa insan test aracına dönüşür ve darboğaz olur. | LT1 09:39 · LT2 07:46, 10:42 |
| B2 | Güven için 5 katman vardır ("poteto piramidi"): kod tabanı → statik analiz → doğrulama → düzyazı → insan incelemesi. Maliyet aşağı doğru artar. İlk 2 katman deterministiktir. | LT1 02:02 |
| B3 | Testler 2. katmandadır: lint, tür, derleyici, test ve CI birlikte. Lauren test sayısı, kapsama hedefi ya da TDD kuralı vermez. Totolojik (hiçbir şeyi kanıtlamayan) testleri sevmez. | LT1 02:09 · LT3 09:27 |
| B4 | Her uygulamanın bir doğrulama becerisi vardır. Beceri bir sürücü (Playwright ve Chrome DevTools Protocol üzerine CLI) ve bir özellik haritası içerir. Sürücü deterministik kısmı taşır; böylece her ajan uygulamayı aynı yolla kullanır. | LT1 10:02–10:38 · LT3 22:00–23:22 |
| B5 | Özellik haritası, uygulamanın kullanıcı gözünden "site haritası"dır: hangi özellik var, kullanıcı ona nasıl ulaşır, onu ne kanıtlar. Her özellik bir dosyadır. Harita "sürdürülen doğrulama kaynağı"dır. | LT1 10:17 · LT2 12:20–15:30 |
| B6 | Haritadaki kanıt kuralları: ilgili özellik dosyası kapsamı belirler. Her erişilebilir giriş yolu ile başarı, iptal, hata, boş ve kalıcılık yolları sürülür. Eylem ve son görünen durum kaydedilir. Erişilemeyen yol adıyla ve nedeniyle raporlanır. | LT2 14:46 (ekranda) |
| B7 | Tam tarama haritayı baştan sona yürür. Haritada olmayan bir hata, yeni harita kaydı olur. | LT2 14:48 (ekranda) |
| B8 | Harita uygulamayla birlikte eskir. Bakım becerisi haritayı en az günde 1 kez gerçek uygulamayla karşılaştırır. | LT2 15:27 · PS |
| B9 | Kod incelemesi kanıt incelemesine dönüştü: video, ekran görüntüsü, diyagram, biçimsel doğrulama. | LT1 09:50 |
| B10 | Biçimsel doğrulama bir katmandır, "gümüş kurşun" değildir. TLA+ ana kullanıcı akışlarını (çoklu cihazda bildirimler), Lean algoritmaları denetler. `statechart` durum makinesini kullanıcı gözünden çizer; Lauren onu videolarla birlikte inceler. | LT1 10:51–12:55 |
| B11 | Arayüz için özellik tabanlı test (Bombadil) rastgele girdiyle arayüzü sürer ve hata bulmuştur. | LT1 11:40 |
| B12 | Her sürümde bir ajan tüm uygulamayı gerçek kullanıcı gibi kullanır (keşif turu). Bulguları "yeni" ve "önceden var" diye ayırır, önem derecesiyle sıralar ve her biri için düzeltme PR'ı açar. | LT1 16:22 |
| B13 | Hata raporu gelince ajan hatayı sürücüyle yeniden üretir. Hatayı hem önceki commit'te hem düzeltmede dener ("main'de zaten düzelmiş"). | LT2 27:54 · LT3 37:11 |
| B14 | Bir ajan hatası düzeltilince hata yapıya dönüşür: önce mimari, sonra lint ya da CI denetimi. Lint mesajı doğru yolu söyler. Grafikteki sayı Temmuz'da 7, Kasım'da 167'dir. Eksende etiket yok; sayı kümülatif kural sayısı olarak okundu. | LT1 09:09 · LT2 50:14 |
| B15 | 5 zorlama düzeyinden 2'si serttir (kod tabanı, statik analiz). 3'ü yumuşaktır (kurallar ve otomatik inceleme, beceriler, stil kılavuzu). Yalnız yumuşak kurallarla kod tabanı zamanla bozulur. | LT2 45:30–48:43 |
| B16 | İnsan her değişikliği değil, örneklemi inceler. Birleşmiş commit geçmişini okur. Aynı hata birden çok ajanda görünürse ajanı değil ortamı düzeltir. | LT3 49:40–54:06 |
| B17 | Her PR'ı onu yazmamış bir doğrulayıcı sürer ve PASS, PASS+NOTES ya da FAIL verir. Yeşil CI ve otomatik inceleme onayı karar sayılmaz. | PS Shipping · LT3 52:47 |
| B18 | Becerinin testi "eval"dir. Farklı model ailesinden bir yargıç puan verir. Döngü 10/10 olana kadar sürer. | LT2 20:07–24:21 |
| B19 | Kötü bir döngüyü otomatikleştirme. Önce yerelde izle, sonra ölçekle. | LT1 15:36 · LT2 26:24, 29:23 |
| B20 | Cindy Sridharan'ın listesi test tekniklerini üretim öncesi, dağıtım, sürüm ve sürüm sonrası diye ayırır. Lauren'a göre ajanlar maliyeti düşürdüğü için bu tekniklerin hepsi artık ekonomiktir. | LT1 12:21–12:44 |

### 2.3. "2.000 PR" konuşması (LT4)

Bu konuşmada "test" sözcüğü hiç söylenmez. Testler yalnız 3 slaytta yazılı olarak görünür: Dune'un 06. ve 08. sayfaları ve bir Slack ekran görüntüsü (B25, B26).

| # | Bulgu | Kaynak |
|---|---|---|
| B21 | Güven 3 yoldan gelir: doğruluk için doğrulama, ajana mühendis gibi çalışmayı öğreten beceriler (pstack) ve ajan dostu mimari. | LT4 06:47 |
| B22 | Doğrulamanın düzeyleri vardır. Alt uç doğrulama becerisidir: uygulamayı çalıştır, iz ve bellek görüntüsü al. Üst uç biçimsel yöntemlerdir (Lean, TLA+): iş kuralı değişmezlerini denetler. "Doğrulama becerileriyle çok yol alınır." | LT4 07:05–08:25 |
| B23 | Doğrulama doğruluğu gösterir: özellik istenen şeyi yapıyor mu? Performansı ve kod kalitesini göstermez. Kalite için beceriler ve gerçek ölçümler gerekir. | LT4 12:38, 14:18 |
| B24 | "Yüksek kaliteli doğrulama" slaytı: özellik haritası bağlam verir, CLI kontrol verir (`drive settings`, `capture proof`). Sonuç: "Ajan kendi işini doğrulayabilir." Harita beceri klasöründe, kod tabanında durur. Bir otomasyon haritayı günceller. | LT4 09:02–12:29 |
| B25 | Dune çatısının 06. sayfasına göre aynı hata, sistem onu ne kadar erken reddederse o kadar ucuzdur. Denetim sırası: düzenleme anı → derleme → başlatma → lint → test ("kamuya açık sözleşme testleri ve kalabilen testler"). Her denetimin mesajı beklenen sahibi ya da API'yi söyler. "Önce türler. Sonra derleme denetimleri. Sonra iskeletler. Düzyazı en son." | LT4 29:18 (ekranda) |
| B26 | Bir ajan hata raporunu 3 kez yeniden üretir, kök nedeni yazar ve var olan testlerin bu durumu kapsamadığını söyler. Düzeltecek ajana talimatı: "Düzeltmeni doğrulamak için yeniden üretme yolunu tekrar çalıştır. Önce kalan bir test yaz, sonra hatayı düzelt." | LT4 34:59 (ekranda) |
| B27 | Ajanı düzelttiğinde dersi 5 düzeyin en güçlüsüne koy: kod tabanı, statik analiz, kurallar ve otomatik inceleme, beceriler, stil kılavuzu. Stil kılavuzunu yalnız insan zorlar; ona tek başına güvenme. Konuşmanın tek dersi budur. Bu liste B15'teki listedir. Piramitten (B2) farklıdır; doğrulama bu listede yoktur. | LT4 15:37–18:27, 36:08 |
| B28 | Ekibin bir "bahçıvan" rolü olur. Bahçıvan teknik borcu siler, tek bir "asfalt yol" tutar ve kötü kalıba lint kuralı yazar. | LT4 24:28–26:24 |

### 2.4. "3 aşamalı test listesi" ve arayüz testi videosu

LT1'deki test listesi Cindy Sridharan'ın çizelgesidir (LT1 12:21). Çizelge testleri 2 bölüme ayırır: üretim öncesi ve üretimde test. Üretimde test 3 aşamadır: dağıtım, sürüm, sürüm sonrası.

| Bölüm | Teknikler |
|---|---|
| Üretim öncesi | Birim, fonksiyonel, bileşen, fuzz, özellik tabanlı, biçimsel doğrulama, statik analiz, mutasyon, kapsama, benchmark, sözleşme, lint, kabul, regresyon, smoke, kullanılabilirlik, UI/UX, sızma testi, tehdit modelleme, performans |
| Dağıtım | Entegrasyon, tap compare, yük, shadowing, yapılandırma, soak |
| Sürüm | Canary, izleme, trafik şekillendirme, özellik bayrağı, istisna izleme |
| Sürüm sonrası | Teeing, profil çıkarma, günlük ve olay, kaos testi, izleme, A/B testi, iz sürme, dinamik keşif, gerçek kullanıcı izleme, denetim, nöbet deneyimi |

Lauren'ın yorumu: "Bunların hiçbiri yeni değil. Eskiden pahalıydılar. Ajanlar maliyeti düşürdü; test ve doğrulamanın altın çağına giriyoruz." (LT1 12:24–12:44)

Arayüz testi videosu LT1 11:34'tedir. Bombadil, "dev smoke" adlı bir test botuna rastgele Unicode mesajlar ve komutlar gönderir. Aynı turda ayarlar ve yeni bot ekranlarını da açar. Lauren'a göre bu yöntem birkaç arayüz hatası buldu.

ServisFlow'un bu listeden seçimi Bölüm 3.10'dadır.

### 2.5. Lauren'ın yazmadıkları

- El ile yazılmış test planından ya da test senaryosu listesinden söz etmez.
- Yazılı bir test envanteri tutar, ama bu envanter ajan için yazılmıştır ve çalıştırılabilir: özellik haritası.
- Kuralı önce yapıya koyar: mimari, tür, lint, test. Düzyazıyı yalnız yargı gerektiren konular için yazar (B25, B27).
- TDD'yi bir yöntem olarak savunmaz. Hata düzeltmede "önce kalan test" sırasını kullanır (B26).
- Kapsama hedefi, test sayısı ya da test türü dağılımı vermez.
- Sonuç: Lauren kalite güvenceyi kodlamadan önce bir çerçeve olarak belirler. Tek tek senaryoları elle yazmaz; senaryolar testlerde ve haritada yaşar.

## 3. ServisFlow doğrulama çerçevesi

### 3.1. Katmanlar

Bir hata sınıfını, onu deterministik olarak yakalayan en ucuz katmana koy.

| Katman | ServisFlow'da | Yakaladığı hata sınıfı | Zorlama |
|---|---|---|---|
| 1. Kod tabanı | Katmanlar (`api` → `services` → `repository`), tek durum geçiş fonksiyonu (`transition()`), tek yetki tablosu (`PERMISSIONS`), tek saat (`Clock`), tamsayı kuruş, tasarım sistemi bileşenleri | Yanlış yerden yazılan durum, unutulan yetki denetimi, `float` para, sabit renk | Sert |
| 2. Statik analiz ve testler | black, flake8, bandit, pip-audit, xenon · ESLint, TypeScript, `npm audit` · içe aktarma (import) kuralları · yasak API kuralları · pytest ve Vitest | Biçim, yasak kalıp, katman ihlali, bilinen açık, iş kuralı hatası | Sert (CI) |
| 3a. Çalışma zamanı doğrulaması | Sürücü + özellik haritası; erişilebilirlik denetimi (axe-core); 360 px denetimi | Akış hatası, kalıcılık hatası, ekran hatası, erişilebilirlik hatası | Sert (doğrulayıcı FAIL verir) |
| 3b. Biçimsel doğrulama | İş emri durumları ve ek iş onayı için TLA+ modeli; `statechart` | Yarış durumu, yanlış sırada gelen olay, son durumdan çıkış | Sert (model denetimi) |
| 4. Düzyazı | Yerel `CLAUDE.md` ve beceriler (git dışında) | Yalnız yargı gerektiren konular | Yumuşak |
| 5. İnsan | Kanıt incelemesi, örnekleme, kullanılabilirlik testi | Amaç hatası ("doğru şeyi mi yaptık?"), kullanılabilirlik | Karar |

Aynı hata, sistem onu ne kadar erken reddederse o kadar ucuzdur (B25). Denetimleri bu sırayla kur:

| An | ServisFlow'daki denetim |
|---|---|
| Düzenleme anı | TypeScript katı mod; OpenAPI'den üretilen API türleri; Pydantic şemaları |
| Derleme | `tsc`; Vite derlemesi |
| Başlatma | Uygulama açılırken `PERMISSIONS` her servis fonksiyonunu, geçiş tablosu her durumu kapsar (öneri) |
| Lint | flake8, ESLint, import-linter, bandit, yasak API kuralları |
| Test | pytest ve Vitest: servis fonksiyonlarının ve API yollarının sözleşme testleri |

Her denetimin hata mesajı kullanılacak fonksiyonu, türü ya da dosyayı söyler.

### 3.2. Kural tablosu

Her kuralın yanında onu zorlayan araç yazar. Zorlayanı olmayan kural yumuşaktır. Aynı düzeltme 2. kez yapılırsa kuralı bir üst katmana taşı (Bölüm 3.4, "Her düzeltmede").

| Kural | Kaynak | Katman | Zorlayan |
|---|---|---|---|
| Servis saati `Clock`'tan alır | ADR · BR-15 | 2 | `tools/check_forbidden_api.py`, `KURAL-SAAT`: `services` altında `datetime.now`, `datetime.utcnow`, `datetime.today`, `date.today` ve `time.time` yasak. Saatin tek kaynağı `services/clock.py` muaftır. |
| Para tamsayı kuruştur | BR-01 · NFR-08 | 1, 2 | Katman 1: kuruş `int`'tir; çevirme ve hesap fonksiyonları `services/money.py`'dedir. Katman 2: `tools/check_forbidden_api.py`, `KURAL-FLOAT` (`services` ve `repository` altında `float` adı ve ondalıklı sabit) ve `KURAL-BOLME` (`services/money.py` içinde `/`). |
| Durum yalnız `transition()` ile değişir | BR-12 | 1, 2 | `tests/architecture/test_status_writes.py`: `services/workflow.py` dışında `status` alanına yazan satırı bulur. Aranan yazmalar: atama, `status=`, `{"status": ...}` ya da `{WorkOrder.status: ...}` anahtarı, `setattr` ve `work_order` tablosunun `status` sütununa yazan ham SQL. Tarayıcının denetleyemediği yazma da bulgudur: `.values()` çağrısına sözlük sabiti olmayan argüman ve `**` ile açılan sözlük. |
| Her servis fonksiyonu yetki denetler | NFR-04 | 1, 2 | `tests/architecture/test_require_first.py`: `actor` alan her açık servis fonksiyonunun ilk deyimi `require(actor, Action.X)` olmalı ve `X` `PERMISSIONS`'ta bulunmalı. Muafiyetler testteki `EXEMPT` sözlüğünde gerekçesiyle durur. `tests/architecture/test_permissions.py`: `PERMISSIONS` gereksinimlerdeki rol ve yetki matrisiyle aynıdır. |
| `api` yalnız `services`'i, `services` yalnız `repository`'yi içe aktarır | ADR | 2 | import-linter (`lint-imports`), `pyproject.toml` içindeki 3 sözleşme: katman sırası; `api`'den `repository`'ye içe aktarma yasak; `services` ve `repository`'den `fastapi` ve `starlette`'e içe aktarma yasak. |
| Yalnız ORM ya da parametreli sorgu | ADR | 2 | bandit B608, her önem derecesinde: `bandit -r src -t B311,B608` (CI). |
| Link anahtarı `secrets` ile üretilir | BR-11 · NFR-05 | 2 | bandit B311 (`random` modülü), aynı CI adımında. |
| Kullanıcı metni HTML olarak basılmaz | NFR-14 | 2 | ESLint `react/no-danger` ve `no-restricted-syntax`, `frontend/eslint.config.js`: `dangerouslySetInnerHTML` özniteliği ve nesne anahtarı (`createElement` props), `innerHTML` ve `outerHTML` ataması, `insertAdjacentHTML` çağrısı. `frontend/src/test/eslint-rules.test.ts` kuralları bozuk örneklerde çalıştırır. |
| Oturum ve link anahtarı tarayıcı deposuna yazılmaz | NFR-14 | 2 | ESLint `no-restricted-globals` (`localStorage`, `sessionStorage`) ve `no-restricted-properties` (aynı adlar `window`, `globalThis` ve `self` üzerinden), `frontend/eslint.config.js`. |
| Ön yüz renk ve boşluğu token'dan alır | Tasarım sistemi | 2 | stylelint, `frontend/stylelint.config.mjs`: `color-no-hex`, `color-named`, `function-disallowed-list` (`rgb`, `hsl` ve `color-mix` dahil 11 renk fonksiyonu) ve `declaration-property-value-allowed-list` (`margin`, `padding` ve `gap` yalnız `0`, `auto` ya da `var(--sf-space-N)` alır). Kural `src/` altındaki her CSS dosyasına uygulanır; token'ların tanımı `src/styles/tokens.css` muaftır. Satır içi stil için ESLint `no-restricted-syntax` JSX `style` özniteliğini reddeder (stil CSS Module dosyasında durur). |
| Kontrast ≥ 4,5:1 ve 3:1 | NFR-10 | 3a | Sürücünün `audit` komutu (`npm run driver -- audit`). |
| Teknisyen ve müşteri ekranları 360 px'te yatay kaydırmasız | NFR-10 | 3a | Sürücünün `audit` komutu (`npm run driver -- audit`). |
| Hata yanıtında yığın izi ve iç bilgi yok | NFR-06 | 2 | `tests/test_api.py`: `test_hata_govdesi_yalniz_mesajdir` (her hata türünde gövde yalnız `message`; alan hatası ek olarak yalnız `field`, tekillik çakışması `field` ve `existing_id` taşır: `test_alan_hatasi_alani_tekillik_hatasi_var_olan_kaydi_da_tasir`), `test_beklenmeyen_hatanin_ayrintisi_yalniz_gunlukte`, `test_cerceve_hatalari_da_ayni_govdeyi_kullanir`. |
| Fotoğrafta konum bilgisi ve başka meta veri yok | NFR-12 · ADR-012 | 2 | `tests/test_photos.py`: `test_konum_bilgisi_silinir` (EXIF'inde GPS olan JPEG `sanitize_image`'dan meta verisiz çıkar), `test_ciktida_hicbir_meta_veri_bolumu_kalmaz` (yorum, EXIF, ICC, XMP ve Photoshop bölümlü JPEG ile metin parçalı PNG'den çıkan JPEG'de JFIF başlığından başka bölüm kalmaz). |
| Durumu değiştiren her API yolu CSRF denetiminden geçer | NFR-14 | 1, 2 | Katman 1: `build_app`, `csrf_protect` bağımlılığını uygulamanın her yoluna bağlar; tek muafiyet listesi `api/deps.py` içindeki `CSRF_EXEMPT`'tir. Katman 2: `tests/test_api.py::test_durumu_degistiren_her_yol_csrf_denetler` POST, PUT, PATCH ve DELETE yollarının hepsini gezer. |
| Geçersiz, kapanmış ve hiç var olmamış link anahtarı aynı yanıtı alır | NFR-05 | 2 | `tests/test_approvals.py::test_gecersiz_iptal_ve_teslim_edilmis_link_ayni_yaniti_alir` (servis: sayfa, karar ve fotoğraf) ve `tests/test_api_approvals.py::test_gecersiz_ve_kapanmis_link_ayni_yaniti_alir_4a` (üç yolun gövdesi aynı). |
| Müşteri kararı kesindir; linkten ve telefondan gelen iki karardan yalnız 1'i yazılır | BR-10 · NFR-07 · D3, D4 | 1, 2 | Katman 1: `services/approvals.py` her kalemi "önerildi ve iş emri Onay bekliyor" koşullu güncellemeyle yazar; koşul tutmazsa işlemin hepsi geri alınır. Katman 2: `tests/test_approvals.py` ve `tests/test_api_concurrency.py` içindeki `test_linkten_onaydan_sonra_telefon_karari_kaydedilmez` ve `test_telefon_kararindan_sonra_link_karari_degistirmez` (sıralı ve eş zamanlı). Bozuk örnek: koşulsuz yazma (biçimsel modelin saf yöntemi). |
| Müşterinin kararı gördüğü teklif içindir; Onay bekliyor'da kalem ve fiyat değişmez | BR-10 · D6 | 1, 2 | Katman 1: `services/workorders.py` içindeki `LINE_STATUSES` ve `services/findings.py` içindeki `FINDING_STATUSES` Onay bekliyor'u içermez. Karar, sayfanın ya da pencerenin gösterdiği turu taşır; `services/approvals.py` içindeki `_decide` turu `workflow.offer_round` ile karşılaştırır ve eski turun kararını yazmaz. Katman 2: `tests/test_workorders.py::test_kalem_yalniz_acik_teshis_ve_islemde_eklenir_ve_degisir`, `tests/test_api_approvals.py::test_eski_sayfanin_karari_yeni_fiyata_yazilmaz_d6` ve `test_eski_pencereden_telefon_karari_yeni_fiyata_yazilmaz_d6`. Bozuk örnekler: `prove_rules`'taki `fiyat-dondurma` (Onay bekliyor'da kalem değişir) ve `karar-turu` (tur denetimi yok). |
| Fotoğraf türü içerikten denetlenir; boyut sınırı vardır | ADR-012 | 2 | `tests/test_photos.py`: `test_turu_icerikten_denetlenir`, `test_sinirdaki_dosya_kabul_edilir`, `test_sinirdan_1_bayt_buyuk_dosya_reddedilir`, `test_acilinca_buyuyen_dosya_reddedilir`. `sanitize_image` dosya adını almaz; bu yüzden test, uzantı yerine JPEG ya da PNG olmayan içerik verir (PDF, GIF, BMP, yarım JPEG, boş dosya). Veritabanında `ck_photo_size` kısıtı da vardır (`tests/test_models.py`). |
| Bir aracın en fazla 1 açık iş emri olur | BR-08 · FR-05 | 1, 2 | Katman 1: `repository/models.py` içindeki kısmi tekil dizin `uq_work_order_open_vehicle`; iş emri teslim edilmemiş ve iptal edilmemişken `vehicle_id` tekildir. Servisteki denetim eş zamanlı iki kabulü durduramaz; dizin durdurur. Katman 2: `tests/test_models.py`: `test_aracin_ikinci_acik_is_emri_reddedilir`, `test_kapanmis_is_emrinin_aracina_yeni_is_emri_acilir`. `tests/test_intake.py::test_es_zamanli_ikinci_kabul_veritabaninda_durur`, ikinci kabulün dizine takıldığını gösterir. |
| Durumu değiştiren her istek SQLite'ın yazma kilidini işlemin başında alır; tek istisna kilidi kendisi alan linkten karar yoludur | NFR-07 · ADR-010 · ADR-011 | 1, 2 | Katman 1: `api/deps.py` içindeki `db_session`, POST, PUT, PATCH ve DELETE isteğinin işlemini `BEGIN IMMEDIATE` ile açar. `deps.LOCK_IN_ROUTE`'taki tek yol (linkten karar) linki okur, imzayı çözer ve temizler, sonra kilidi `deps.begin_write` ile kendisi alır. Servis bir koşulu okur ve sonra yazar; kilit commit'e kadar durduğu için bu iki adım arasına başka istek giremez. Koşullu güncellemeler (ADR-010) yerinde kalır. Katman 2: `tests/test_api.py::test_durumu_degistiren_her_istek_yazma_kilidiyle_baslar` bu yolların hepsini gezer; isteğin kullandığı her bağlantının ilk deyimi `BEGIN IMMEDIATE` olmazsa kalır. Test `LOCK_IN_ROUTE`'taki yolu atlar ve kümede yalnız bu yolun durduğunu denetler. O yolun kendi testi `tests/test_api_approvals.py::test_imza_yazma_kilidinden_once_cozulur_ve_temizlenir`'dir: kilitten önce yazma olursa kalır. `tests/test_api_concurrency.py`, ikinci isteği ilk isteğin denetimi ile yazması arasında başlatır ve iş kurallarının bozulmadığını denetler. Kural, aynı hata sınıfı 2. kez görülünce eklendi (UC-01'de CAPTCHA, UC-04'te kalem, durum ve atama). |
| İstek gövdesinin üst sınırı vardır; sınırı aşan gövde okunmaz ve 413 alır | ADR-012 · YN-05 | 1, 2 | Katman 1: `api/app.py` içindeki `BodyLimitMiddleware`. Fotoğraf yolunun sınırı `UPLOAD_BODY_MAX`'tadır: en çok fotoğraf sayısı × fotoğraf başına sınır ve 1 MiB pay. Diğer yollar `BODY_MAX` (1 MiB) alır. `Content-Length` sınırdan büyükse gövde hiç okunmaz; başlık yoksa ya da yanlışsa okunan bayt sayılır. Katman 2: `tests/test_api_body_limit.py`, her POST, PUT, PATCH ve DELETE yolunu `Content-Length` gerçek, yok ve yanlışken gezer. Yol sınırdan 1 parça fazlasını okursa ya da 413 ve Türkçe mesaj dönmezse test kalır. Kural, aynı eksik UC-03 kabul ve UC-05 bulgu yollarında görülünce eklendi. |
| Metin alanında denetim karakteri ve görünmeyen biçim karakteri yoktur; çok satırlı alanda yalnız satır sonu vardır | FR-02 · FR-05 · FR-10 · BR-22 | 1, 2 | Katman 1: `services/text.py` içindeki `clean_text`, Unicode `Cc` ve `Cf` karakterini boşluk atılmadan önce arar. `Cf` sıfır genişlikli boşluk, BOM ve yön değiştirme karakterleridir; her çağıranda reddedilir. Boşluğu teke indirme de `clean_text`'tedir (`collapse=True`). Katman 2: `tests/test_text.py`, 65 `Cc` karakterinin ve her `Cf` karakterinin her birini başta, ortada ve sonda dener. `prove_rules`'taki `bicim-karakteri` örneği `Cf`'yi listeden çıkarır. `tests/architecture/test_text_inputs.py`, `services` altında `clean_text`'e giden metin `strip()`, `split()`, `replace()` ya da `join()` ile değiştirilmişse kalır. Kural, aynı hata UC-01, UC-03, UC-04 ve UC-05 alanlarında görülünce eklendi. `Cf`, UC-06'da onaylayanın adında görünmez ad bulununca eklendi. |
| Müşteri kaydında TCKN ve VKN alanı yoktur; kimlik ve vergi numarası yalnız fatura bilgisinde durur | BR-07 · BR-20 | 2 | `tests/architecture/test_schema.py`: kurulan şemanın her sütun adını kimlik ve vergi numarası kalıplarıyla karşılaştırır. İzin listesi servisin kendi VKN'si ve vergi dairesi (`shop_settings`), fatura alıcısı tablosu (`billing_party`) ve faturadaki satıcı ve alıcı kopyalarıdır (`invoice`, UC-09). |
| Durum geçişinin zamanı ve yapanı kaydedilir | FR-07 | 2 | `tests/test_workflow.py`: `test_gecisin_zamani_ve_yapani_kaydedilir`, `test_sistem_gecisinde_yapan_bos_kalir`. |
| Lint mesajı doğru yolu söyler | B14 | 2 | `tests/test_check_forbidden_api.py`, yasak API mesajlarında kullanılacak fonksiyonun adını arar (`services.clock.Clock`, `services.money.to_kurus`, `line_net_kurus`). import-linter sözleşme adları, mimari testler, ESLint ve stylelint mesajları da kullanılacak yolu yazar; bu mesajları bir test denetlemez. |
| Belgelerde bağlantılar, bölüm çapaları, sürümler ve kodlar tutarlıdır | KK-1 | 2 | `tools/check_docs.py docs/v2` (CI). |
| Komut satırı betiği Türkçe çıktıyı Windows borusuna ve dosyasına da okunur yazar | NFR-13 | 1, 2 | Katman 1: `src/servisflow/cli.py`; giriş noktası `run(main)` ile çalışır, çıktıyı ve girdiyi UTF-8'e çevirir. Katman 2: `tests/architecture/test_entry_points.py`, `if __name__ == "__main__":` bloğu yalnız `run(main)` çağırmazsa kalır; `tools/` altındaki araçta bu blok `sys.stdout.reconfigure(encoding="utf-8")` ile başlamazsa kalır. `tests/test_scripts.py` ve `tests/test_main.py`, betikleri ve v1 dosyası hatasını `PYTHONIOENCODING=cp1252` ile alt süreçte çalıştırır. Kural, aynı düzeltme 2. kez gerekince eklendi. |

`python tools/prove_rules.py`, tablodaki her kuralın zorlayanını bilerek bozulmuş bir örnekte çalıştırır ve kuralın kaldığını gösterir.

### 3.3. Test yazma kuralları

1. Testi kamuya açık sözleşmeye yaz: servis fonksiyonu, API yolu, bileşenin kullanıcıya görünen çıktısı. Davranış: dönüş değeri, hata türü, geri okunan durum, dış sisteme giden veri.
2. Her testi 2 düşünce deneyiyle sına. Davranışı boz: test kalmalı. İç yapıyı değiştir, davranışı koru: test geçmeli.
3. Yeni bir testin en az 1 kez kaldığını gör. Hata düzeltmede testi düzeltmeden önce çalıştır. Yeni davranışta kodu geçici olarak boz.
4. Beklenen değeri iş kuralından (BR) türet. Beklenen değeri test edilen kodla hesaplama.
5. Hata mesajını değil, hata türünü denetle (`services.errors`).
6. "Bu asla olmaz" testini, olduğu bir durumla eşleştir.
7. Totolojik test yazma. Örnek: sahte nesneyi (mock) test eden ya da testin kendi kurduğu veriyi denetleyen test.
8. Kötü bir test yazma. Ucuz bir test yolu yoksa en yakın gerçek denetimi kullan ve PR'a yaz.
9. Hata düzeltirken ucuz bir test yolu varsa önce kalan testi commit et. Düzeltmeyi sonraki commit'e koy.
10. Test girdilerini tekniklerle seç: denklik sınıfı, sınır değer, karar tablosu, durum geçişi. Girdileri parametre tablosu olarak yaz. Her satırı bir BR'ye bağla.
11. Kuralı bir girdi aralığı için geçerli olan fonksiyonlarda özellik tabanlı test kullan (Hypothesis). Örnek: tutar yuvarlama (BR-03), plaka normalizasyonu (BR-04), telefon (BR-06).
12. Her testi gereksinim koduyla işaretle (örnek: `@pytest.mark.req("BR-12")`). İzlenebilirlik matrisini bu işaretlerden bir betik üretir.
13. Her test sabit saat (`FixedClock`) ve bellekte temiz bir SQLite ile başlar. Testlerde yalnız sentetik veri kullan.

Kapsama bir ölçüdür, hedef değildir. NFR-02 eşikleri CI'da kalır. Kapsama artsın diye test yazma.

### 3.4. Ne zaman ne yapılır

**Bir kez, use case'lerden önce (iskelet PR'ı):**

1. Katman 1'in yapılarını kur: katmanlar, `transition()`, `PERMISSIONS`, `Clock`, para türü.
2. CI'ı kur. Bölüm 3.2'deki sert kuralları ekle.
3. Her yeni kuralın, bilerek bozulmuş bir örnekte kaldığını göster.
4. `/pstack:create-verification-skill` ile sürücüyü ve özellik haritasının iskeletini üret.
5. Sentetik tohum verisini ve `doctor` denetimini ekle. `doctor`, sürülecek uygulamanın sağlıklı olduğunu söyler.
6. Sürücüyü 1 özellikte baştan sona dene: başlat, `doctor`, sür, kanıt al, temizle. Kanıt temizlikten sonra da durmalı.

**Her değişiklikte (PR):**

> **Uyarı:** FAIL ya da "belirsiz" sonuçlu PR'ı birleştirme.

1. **Yazan:** Hata düzeltiyorsan önce hatayı sürücüyle `v2`'de yeniden üret. Yeniden üretme yolunu issue'ya yaz.
2. **Yazan:** Kodu ve davranış testlerini yaz (Bölüm 3.3). Hata düzeltmede yeniden üretme yolunu düzeltmeden sonra tekrar çalıştır.
3. **Yazan:** CI'ı yeşile getir.
4. **Doğrulayıcı:** İlgili özellik dosyasını sür. Kanıtı PR'a ekle (Bölüm 3.5).
5. **Doğrulayıcı:** Sonucu yaz: PASS, PASS+NOTES ya da FAIL.
6. **Onaylayan** (PR'ı açan dışında 1 ekip üyesi): Kanıtı, CI'ı ve doğrulayıcı raporunu incele. Sonra onay ver.

**Her faz sonunda ve sürümde:**

1. Tam tarama yap. Sonucu özellik başına PASS, FAIL ya da "erişilemedi" olarak yaz.
2. Keşif turu yap. Her bulgu için 1 issue aç. Issue'ya önem derecesini ve "yeni" ya da "önceden var" etiketini yaz.
3. `/pstack:maintain-verification-skill` ile haritayı uygulamayla karşılaştır.
4. McCabe ve kapsama raporlarını al.
5. Depo dışındaki biçimsel modeli yeniden çalıştır. Model koda uymuyorsa önce modeli güncelle.

**Her düzeltmede (insan bir ajan ya da ekip hatasını düzeltince):**

1. Hatayı Bölüm 3.2'ye bir satır olarak ekle.
2. Hatayı en üst katmanda engelle: mimari → tür → lint → test → düzyazı. `/pstack:correct` bu sırayı uygular.
3. Yeni denetimin geçmişteki gerçek hatada kaldığını göster.

### 3.5. Kanıt kuralları

> **Uyarı:** Kanıtta yalnız sentetik veri kullan (NFR-12). Kanıt dosyalarını depoya commit etme. Kanıtı PR yorumuna ekle.

1. İlgili özellik dosyası kapsamı belirler.
2. Değişikliğin etkilediği her giriş yolunu sür. Başarı, iptal, hata, boş ve kalıcılık yollarını da sür.
3. Eylemi ve son görünen durumu kaydet. Yalnız son ekranı kaydetme.
4. Veri değiştiren işlemde değeri ikinci bir görünümden yeniden oku. Örnek: müşteri linkten onay verir, danışman iş emrinde kalemi "onaylandı" görür.
5. Arayüz kanıtı: ARIA çıktısı ve ekran görüntüsü. Akış kanıtı: video. API kanıtı: komut, yanıt ve durum kodu.
6. Sahte nesne yalnız sistem dışı bir bağımlılığın yerini alır. Örnek: WhatsApp ve SMS gönderimi (kapsam kısıtı K2). Servisi, veritabanını ya da API'yi atlayan sahte nesne kanıt sayılmaz.
7. Erişilemeyen yolu adıyla ve nedeniyle yaz. En yakın gerçek yolu sür. Atlanan yolu başka bir yoldan doğrulanmış gibi yazma.
8. "Belirsiz" sonuç geçti sayılmaz.

### 3.6. Özellik haritası

Harita `docs/v2/ozellik-haritasi/` klasöründedir (A1). Klasörü iskelet PR'ında kur. Harita, use case'leri kullanıcı gözünden özelliklere böler. Her özellik dosyasında 4 bölüm vardır: alt özellikler, kullanıcının ulaşma yolları, sürücüyle sürme adımları, tuzaklar. Sürme adımlarını iskelet PR'ında sürücü yazılınca ekle.

| Özellik dosyası | UC | Alt özellikler (özet) | Ne kanıtlar |
|---|---|---|---|
| `giris-ve-personel` | UC-01 | Giriş, hatalı giriş, CAPTCHA, çıkış, servis ayarları, personel ekleme ve pasifleştirme | Rolün ilk ekranı açılır; pasif personel giremez; 3. hatalı denemeden sonra CAPTCHA görünür |
| `arac-bulma-ve-kayit` | UC-02 | Genel arama, boş sonuç, hızlı kayıt, araç kartı | Farklı yazılmış plaka aynı aracı bulur; yeni kayıt araç kartında görünür |
| `arac-kabulu` | UC-03 | Km, şikâyet, 4 açı fotoğraf, kabul belgesi | Kabulden sonra iş emri "Açık" durumda panoda görünür |
| `is-emri-ve-pano` | UC-04 | İş emri, kalemler, durum geçişleri, pano | Geçiş, panoda ve iş emri geçmişinde görünür |
| `teknisyen-islerim` | UC-05 | İşlerim, bulgu (renk, not, fotoğraf), kalem önerisi | Bulgu ve önerilen kalem danışman ekranında görünür; 360 px'te çalışır |
| `ek-is-onayi` | UC-06 | Onay isteme, müşteri sayfası, kalem kararı, telefonla karar, geçersiz link | Müşteri kararı danışman ekranında görünür; geçersiz link genel mesaj verir |
| `teslim-ve-kapanis` | UC-07 | Kontrol listesi, kapanış, servis fişi | Fiş toplamı onaylı kalemlerin toplamıdır; ertelenen kalem araç kartında görünür |
| `randevu-takvimi` | UC-08 | Gün ve hafta görünümü, yeni randevu, Gecikti ve Gelmedi, "Geldi · Kabul başlat" | Randevudan açılan kabul randevuya bağlıdır; :15 başlangıç reddedilir |
| `tahsilat-ve-fatura` | UC-09 | Tahsilat al, kısmi tahsilat, ters kayıt, fatura oluştur, test modunda gönder, Hata ve yeniden gönderim | Bakiye ve ödeme durumu KT-4'e uyar; fatura toplamı fiş toplamına eşittir; ekranda "test" yazar |
| `raporlar` | UC-10 | Tarih aralığı, ciro, açık ve geciken işler, onay oranı, teknisyen yükü, açık bakiye; telefon görünümü | Senaryo verisiyle ciro 4.680,00 TL; danışman raporu açamaz |
| `listeler-ve-musteri-karti` | UC-11 | İş emri, araç ve müşteri listeleri, süzgeç ve sayfalama, müşteri kartı, izinler | Müşteri bakiyesi iş emri bakiyelerinin toplamıdır; TCKN ve VKN maskelidir |
| `paketler-ve-kontrol-maddeleri` | UC-12 | Paket ve kontrol maddesi ekleme ve pasifleştirme, paketi iş emrine ekleme | Paket Açık'ta onaylı, sonra önerildi kalemlere açılır |
| `musteri-durum-ve-teslim-ozeti` | UC-13 | Durum sayfası, teslim özeti, fatura PDF'i, süresi geçmiş ve iptal edilmiş link | Teslimden sonra onay düğmesi yoktur; 30 gün sonra genel mesaj görünür |
| `cevrimdisi-calisma` | UC-14 | Çevrimdışı göstergesi, kuyruğa alma, gönderim, red ve üç eylem, yeniden açılışta kuyruk | Ağ kesikken eklenen bulgu bağlantı gelince 1 kez kaydedilir; başka teknisyene geçen işin öğesi nedeniyle reddedilir ve telefonda kalır |
| `ortak-akislar` | Tümü | [Ana akış](../03-yapi/ana-akis.md): kabulden teslime | Örnek senaryonun her adımı; fiş toplamı 4.680,00 TL |

UC-08 – UC-14 satırları plandır. Her özellik dosyası, use case kodlandıktan sonra çalışan uygulamadan yazılır; henüz olmayan bir özellik için dosya yazılmaz.

Haritadaki her kayıt davranış düzeyindedir. Kayıt, kodu okumadan sürülebilecek kadar kısadır.

### 3.7. Biçimsel doğrulama hedefi

Hedef: iş emri durumları ve ek iş onayı. Bu kısımda 2 kanal (müşteri linki ve danışmanın telefonla girdiği karar) aynı kalemi değiştirebilir. Testler bu sıralamaları seyrek yakalar.

Tasarım düzeyindeki TLA+ modeli ve statechart'ı teslim edilen ürünün parçası değildir. Model depo dışında, ekibin teslim klasöründe durur (05.12.2026). Depoya yalnız kuralların kendisi, yani kod ve testler girer. Modelin sonucu: ADR-013'teki tasarımda D1 – D6 tutar. Önce okuyup sonra yazan saf yöntemde D3 ve D4 kalır. UC-06'da modele onay isteğini geri çekme ve fiyat değiştirme adımları ile D6 eklendi (07.12.2026). TLC, tur sınırı 2 ile 1311 ayrı durum gezdi; D1 – D6 tuttu ve kilitlenme yoktu. Tur denetimi olmayan tasarımda D6 8 adımda kaldı: araç sahibi sayfayı açar, danışman isteği geri çeker, fiyatı değiştirir, yeniden onay ister ve eski sayfanın kararı yazılır. Değişmezleri depoda testler zorlar. Değişmezler:

| Değişmez | Kaynak |
|---|---|
| D1. "Teslim edildi" ve "İptal" son durumdur. Bu durumlardan çıkış yoktur. | BR-12 |
| D2. "Önerildi" durumunda kalem varken iş emri kapanmaz. | BR-14 |
| D3. Bir kalemin müşteri kararı kesindir. Karar 2. kez değişmez. | BR-10 |
| D4. Linkten ve telefondan aynı kalem için gelen 2 karardan yalnız 1'i kaydedilir. | NFR-07 |
| D5. Bir iş emrinin en çok 1 müşteri linki vardır. | BR-11 |
| D6. Yazılan karar, karar verenin gördüğü fiyat içindir. | BR-10 |

Modelin saf yöntemde bulduğu 2 hata yolu UC-06'da test olarak yeniden üretilir. Testler `tests/test_approvals.py` dosyasındadır (UC-06, 07.12.2026; ikisi de geçer):

- `test_linkten_onaydan_sonra_telefon_karari_kaydedilmez` (D4): araç sahibi linkte Onayla der; sonra danışman telefondaki kararı girer. Yalnız 1 karar kaydedilir.
- `test_telefon_kararindan_sonra_link_karari_degistirmez` (D3): danışman telefondaki Onayla kararını girer; sonra araç sahibi linkte "Şimdilik değil" der. Kalem onaylandı kalır.

İki test, ikinci isteği ilk isteğin okuması ile yazması arasında başlatan eş zamanlı biçimiyle de yazılır (`tests/test_api_concurrency.py`). D1'i ve D2'yi `tests/test_workflow.py`'deki geçiş tablosu ve koruma testleri zorlar. D5'i `approval_link.work_order_id` sütununun tekillik kısıtı zorlar (`tests/test_models.py::test_tekil_alan_ikinci_kez_kullanilamaz`) ve `tests/test_approvals.py::test_ikinci_onay_isteginde_ayni_link_kullanilir` aynı linkin yeniden kullanıldığını gösterir. D6'nın 8 adımlık yolunu `tests/test_api_approvals.py::test_eski_sayfanin_karari_yeni_fiyata_yazilmaz_d6` linkte, `test_eski_pencereden_telefon_karari_yeni_fiyata_yazilmaz_d6` telefon penceresinde yeniden üretir; ikisi de geçer. Model bir hata yolu bulursa yolu gerçek kodda test olarak yeniden üret. Her değişmezin bozuk bir kod örneğinde kaldığını göster.

**İkinci hedef: çevrimdışı kuyruk (ADR-019).** Teknisyen telefonundaki kuyruk ile danışmanın atama, durum geçişi ve iptal adımları aynı iş emrini değiştirir; istek ve yanıt kaybolabilir. Bu model de depo dışında durur (06.12.2026). Model, belgelerin önceki metninde Ç3, Ç5 ve Ç6'nın kaldığını gösterdi; düzeltmeler KT-5, KT-5a, BR-24 ve ADR-019'dadır. Kurallar:

| Kural | Kaynak |
|---|---|
| Ç1. Bir öğe sunucuda en çok 1 kez etki eder. | BR-23, NFR-15 |
| Ç2. Öğe yalnız teknisyenin kendi iş emrine ve izin veren durumda kaydedilir. | KT-5, KT-5a |
| Ç3. Hiçbir öğe sessizce kaybolmaz: kuyruktan yalnız kaydedilince ya da onaylı silmeyle çıkar. | BR-23 |
| Ç4. Durum geçişi kuyruğa girmez. | BR-12, BR-23 |
| Ç5. Kaybedilmiş bir atamanın öğesi iş emrine düşmez; iş aynı teknisyene dönse de. | KT-5, R-32 |
| Ç6. Sayaç yalnız atanan teknisyende ve izin veren durumda çalışır. | BR-24 |
| Y1. Bağlantı sürdükçe her bekleyen öğe sonunda kaydedilir ya da nedeniyle reddedilir (canlılık). | FR-28 |

UC-14'te kuralları zorlayan testler (kodlandı: `tests/test_sync.py`, `frontend/src/sync/syncQueue.test.ts`, `frontend/src/pages/staff/JobSync.test.tsx`):

- `test_apply_item_same_key_twice_one_effect` (Ç1): aynı anahtar 2 kez gelir; 1 bulgu kaydedilir.
- `test_apply_item_rejected_key_resent_is_not_success` (Ç3): reddedilen anahtar yeniden gelir; sonuç yine reddir, "kaydedildi" değildir.
- `test_apply_item_uses_server_state_not_client_view` (Ç2): öğe eski atamayı ve eski durumu taşır; sunucu kendi kaydına göre reddeder.
- `test_apply_item_from_previous_assignment_rejected` (Ç5): iş başka teknisyene geçer ve geri döner; eski atama kimlikli öğe reddedilir.
- `test_reassign_and_cancel_pause_running_timer` (Ç6): atama değişince ve iptalde çalışan sayaç durur.
- `test_sync_item_kind_has_no_status_change` (Ç4): öğe türlerinde durum geçişi yoktur; durum geçişi türünde öğe API'de alan hatası (400) alır (`test_api_ogesi_ve_is_yaniti`).
- Ön yüzde `syncQueue.test.ts` (Ç3, Y1): yalnız "kaydedildi" yanıtı öğeyi kuyruktan çıkarır; reddedilen öğe kuyruğu durdurmaz; ağ hatasında öğe kalır ve aynı anahtarla yeniden gider; "Yeniden dene" öğeyi güncel atamayla kuyruğun sonuna alır. `JobSync.test.tsx`: "Telefondan sil" onaysız silmez.

### 3.8. İnsanın görevi

İnsan süreçten çıkmaz; görevi değişir.

- Çerçeveyi kurar: değişmezleri, haritayı ve kural tablosunu onaylar.
- Kanıtı inceler: video, ekran görüntüsü, statechart. Kodu örnekleyerek okur.
- Haftada 1 kez birleşmiş commit geçmişini okur. Aynı hata 2 kez görünürse "Her düzeltmede" adımlarını uygular.
- Durdurur: FAIL ya da "belirsiz" sonuçlu PR'ı birleştirmez.
- Ajanın yapamadığını yapar: gerçek kullanıcılarla kullanılabilirlik testi (NFR-09) ve gerçek telefon denetimi.
- Bahçıvanlık yapar (B28): teknik borcu siler, her iş için tek yol tutar, kötü kalıba lint kuralı yazar. Öneri: bu rol her hafta 1 ekip üyesine geçer.

### 3.9. Ders çıktılarıyla eşleme

| Ders çıktısı | Çerçevedeki karşılığı | Faz |
|---|---|---|
| Test planı | Bu belge: katmanlar, kurallar, kanıt kuralları, harita dizini | Faz 2 |
| Kod incelemesi | CI + doğrulayıcı raporu + ekip üyesi onayı; bulgular KR-NN | Faz 3 |
| Beyaz kutu test | Dal kapsaması; mutasyon testi (öneri: `services` için mutmut) | Faz 4 |
| Kara kutu test | Tam tarama + teknikle seçilmiş parametre tablolu testler | Faz 4 |
| Kullanıcı testi | [Kullanılabilirlik testi planı](../05-dogrulama/kullanilabilirlik-testi-plani.md) | Faz 4 |
| McCabe | radon ve xenon, ESLint `complexity`; modül bazında yorum | Faz 4 |
| Devreye alma | Bulutta tam tarama ve keşif turu | Faz 4 |

### 3.10. Test teknikleri listesinden seçim

ServisFlow'un gerçek kullanıcısı ve üretim trafiği yok. Bu nedenle üretimde test tekniklerinin çoğu kapsam dışıdır.

| Bölüm | Kullandıklarımız | Kapsam dışı (gerekçe) |
|---|---|---|
| Üretim öncesi | Birim, fonksiyonel (API), bileşen, özellik tabanlı (Hypothesis), biçimsel doğrulama (TLA+), statik analiz, lint, kapsama, sözleşme (OpenAPI türleri), regresyon (tam tarama), smoke (`doctor` ve ana akış), kabul ve kullanılabilirlik, UI/UX (axe-core, 360 px), tehdit modelleme ([güvenlik risk değerlendirmesi](guvenlik-risk.md)), performans (NFR-11), fuzz (keşif turu) | Sızma testi (ders kapsamı dışında). Mutasyon testi ve arayüz için özellik tabanlı test öneridir (A3). |
| Dağıtım | Entegrasyon; yapılandırma (bulutta README kurulumu, NFR-13) | Tap compare, shadowing (karşılaştırılacak eski üretim sistemi yok) · yük, soak (tek servis, birkaç kullanıcı) |
| Sürüm | — | Canary, trafik şekillendirme, özellik bayrağı, izleme, istisna izleme (gerçek trafik yok) |
| Sürüm sonrası | Dinamik keşif (bulutta keşif turu) | Diğerleri (gerçek kullanıcı ve nöbet yok) |

## 4. Önem dereceleri

Hata issue'larında [test-plani.md](test-plani.md) Bölüm 6'daki 4 derece kullanılır: Kritik, Yüksek, Orta, Düşük. Keşif turu bulgularına "yeni" ya da "önceden var" etiketi eklenir.

## 5. Mevcut belgelere etkisi

Aşağıdaki değişiklikler 04.12.2026'da uygulandı.

| Belge | Değişiklik |
|---|---|
| [test-plani.md](test-plani.md) v0.3 | 65 senaryoluk liste ve sorumluluk tablosundaki TC numaraları kalktı. Kapsam, seviyeler, teknikler, ortam, hata yönetimi ve metrikler kaldı. Karar tabloları [gereksinimler.md](../faz1/gereksinimler.md)'ye (v0.3) KT-1 – KT-3 adıyla taşındı, çünkü davranışı tanımlarlar. |
| [kalite-kapilari.md](kalite-kapilari.md) v0.3 | Kod incelemesi listesinin zorlanabilir maddeleri Bölüm 3.2'ye geçti. Tasarım kapısında kontrast, 360 px ve token maddeleri otomatik oldu. Listelerde yalnız yargı maddeleri kaldı. KK-3'e doğrulayıcı raporu, KK-4 ve KK-5'e tam tarama ve keşif turu eklendi. |
| [izlenebilirlik.md](../faz1/izlenebilirlik.md) v0.4 | Test sütunu yerine özellik dosyası sütunu geldi. Test düzeyindeki matrisi Faz 3'te test işaretlerinden bir betik üretir. |
| [guvenlik-risk.md](guvenlik-risk.md) v0.3 | Her riskin doğrulama sütunu bir katmana ve araca bağlandı. |
| [mimari-ve-kararlar.md](../faz3/mimari-ve-kararlar.md) v0.3, [use-case-ler.md](../faz1/use-case-ler.md) v0.2, [faz2-incelemesi.md](../faz3/faz2-incelemesi.md) v0.3 | TC atıfları test, model ve özellik dosyası atıflarıyla değişti. |

## 6. Kararlar

Üye 4 aşağıdaki önerileri 04.12.2026'da kabul etti. Ekip incelemesinde yeniden ele alınabilir.

| # | Soru | Karar |
|---|---|---|
| A1 | Özellik haritası ve sürücü depoda mı olsun? | Harita (`docs/v2/ozellik-haritasi/`) ve sürücü kodu depoda olur; harita Faz 4'te elle kara kutu test için de kullanılır. Beceri dosyası (`SKILL.md`) yerelde kalır; `.claude/` git dışındadır. |
| A2 | Doğrulayıcı raporu PR'a nasıl eklenir? | "Doğrulama raporu" başlığıyla yalnız komutlar, kanıtlar ve sonuç yazılır. Rapor onay değildir; onayı ekip üyesi verir. |
| A3 | Mutasyon testi ve arayüz için özellik tabanlı test (Bombadil) kullanılsın mı? | Faz 4'te 1 modülde denenir; sonuç Faz 4 raporuna yazılır. |
| A4 | Keşif turu ne sıklıkta yapılsın? | Her faz sonunda ve `v2` → `main` sürüm PR'ından önce. |

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 04.12.2026 | İlk taslak: dayanak (LT1–LT4, PS, 28 bulgu), katmanlar ve denetim sırası, kural tablosu, test yazma kuralları, zamanlama, kanıt kuralları, özellik haritası dizini, biçimsel doğrulama hedefi, test teknikleri seçimi, açık kararlar |
| v0.2 | 04.12.2026 | A1 – A4 kabul edildi; haritanın yeri yazıldı; kural tablosuna eski kod inceleme listesinden 5 kural ve belge tutarlılık betiği eklendi; Bölüm 5'teki değişiklikler uygulandı; düzyazı katmanında `CLAUDE.md`'nin yerel olduğu yazıldı |
| v0.3 | 04.12.2026 | Kural tablosunun "Zorlayan (öneri)" sütunu "Zorlayan" oldu: her satıra iskelet PR'ındaki araç, test ya da lint kuralı yazıldı. Link yanıtı kuralının servis fonksiyonunda test edildiği ve mesaj kuralını yalnız yasak API aracında bir testin denetlediği yazıldı. Tablodan sonra `tools/prove_rules.py` eklendi |
| v0.4 | 04.12.2026 | Kural tablosuna komut satırı betiklerinin UTF-8 çıktısı eklendi: `create_manager` ve `demo_data` için yapılan düzeltme `main.py` ve `openapi.py` için 2. kez gerekti; kural `servisflow/cli.py` ve bir mimari testle zorlanır |
| v0.5 | 05.12.2026 | Bölüm 3.7: iş emri ve ek iş onayının TLA+ modeli kod yazılmadan önce, tasarım düzeyinde kuruldu; sonuçlar ve modelin yeri yazıldı |
| v0.6 | 05.12.2026 | İskelet incelemesinin bulgularıyla kural tablosu güncellendi: durum yazma tarayıcısı sütun anahtarını, sözlük değişkenini ve ham SQL'i bulur; ESLint `innerHTML`, `outerHTML`, `insertAdjacentHTML`, props nesnesindeki `dangerouslySetInnerHTML` ve satır içi `style` özniteliğini reddeder; giriş noktası kuralı `tools/` altındaki araçları da kapsar; satır içi stil yasağının gerekçesinden yanlış CSP iddiası çıkarıldı |
| v0.7 | 05.12.2026 | Bölüm 3.2: hata gövdesi satırına ADR-007 güncellemesi işlendi. Alan hatası `field`, tekillik çakışması `field` ve `existing_id` taşır; bunu bir API testi denetler (UC-02) |
| v0.8 | 05.12.2026 | Bölüm 3.2: araç başına en fazla 1 açık iş emri kuralı eklendi; zorlayanı kısmi tekil dizin ve testleridir. Fotoğraf satırı bütün meta veriyi kapsar: JPEG yorumu yeniden kodlamada kalıyordu (UC-03). `tools/prove_rules.py` iki kuralı da bozuk örnekte çalıştırır |
| v0.9 | 05.12.2026 | Bölüm 3.2: durumu değiştiren her isteğin işlemi SQLite'ın yazma kilidini başında alır. Servislerde önce okuyup sonra yazan denetimler eş zamanlı istekte iş kuralını bozuyordu (UC-01 CAPTCHA, UC-04). Zorlayanı bir API testidir; `tools/prove_rules.py` kuralı bozuk örnekte çalıştırır |
| v0.10 | 06.12.2026 | Bölüm 3.2: istek gövdesinin üst sınırı eklendi. Gövde, yetki ve alan denetiminden önce bütünüyle okunuyordu (UC-03, UC-05). Zorlayanı bir ara katman ve bütün yolları gezen bir API testidir; `tools/prove_rules.py` kuralı bozuk örnekte çalıştırır |
| v0.11 | 06.12.2026 | Bölüm 3.2: metin alanında denetim karakteri kuralı eklendi. Sekme ve satır sonu gibi boşluk sayılan karakterler, denetimden önce kırpılıyor ya da boşluğa dönüyordu (UC-01 – UC-05). Zorlayanları bir birim testi ve bir mimari testtir; `tools/prove_rules.py` iki zorlayanı da bozuk örnekte çalıştırır |
| v0.12 | 06.12.2026 | Bölüm 3.7: proje sorumlusunun kuralıyla TLA+ modeli ve statechart depodan çıktı; teslim klasöründe durur. Depoya yalnız kod ve testler girer. D3 ve D4 hata yollarını yeniden üreten planlı testler ve D1, D2, D5'in zorlayanları yazıldı. Faz sonu adımı modelin depo dışında olduğunu söyler |
| v0.13 | 06.12.2026 | Bölüm 3.6: kapsam genişlemesiyle gelen UC-08 – UC-14 için özellik dosyası planı satırları eklendi ([gereksinimler](../faz1/gereksinimler.md), K9). Dosyalar use case kodlanınca çalışan uygulamadan yazılır |
| v0.14 | 06.12.2026 | Bölüm 3.7: ikinci biçimsel hedef olarak ADR-019'un çevrimdışı kuyruğu eklendi. Model depo dışındadır; kuralları Ç1 – Ç6 ve Y1, onları UC-14'te zorlayacak 6 arka uç testi ve 1 ön yüz testi yazıldı |
| v0.15 | 07.12.2026 | Kural tablosu: TCKN ve VKN satırı BR-20'yle genişledi. Servisin kendi VKN'si ve vergi dairesi `shop_settings`'te durur (FR-02); test bu iki sütunu izin listesiyle geçirir, başka her kimlik sütununda kalır |
| v0.16 | 07.12.2026 | UC-06: link yanıtı kuralının zorlayanı onay servisi ve API testleri oldu (`photo_bytes_for_link` `approvals.py`'ye taşındı). D3 ve D4 için kural satırı ve `prove_rules` bozuk örneği (koşulsuz yazma) eklendi. Bölüm 3.7'deki iki test sıralı ve eş zamanlı biçimiyle yazıldı; D5'in testleri adlandırıldı |
| v0.17 | 07.12.2026 | UC-06 incelemesinin bulgularıyla: kural tablosuna D6 satırı eklendi (karar gördüğü teklif içindir; Onay bekliyor'da kalem değişmez; `prove_rules` `fiyat-dondurma` ve `karar-turu`). Denetim karakteri satırı Unicode `Cf`'yi de kapsar (`bicim-karakteri`). Yazma kilidi satırı kilidi kendisi alan linkten karar yolunu ve testini yazar. Bölüm 3.7: model onay isteğini geri çekme ve fiyat değiştirmeyle genişledi; D6 ve TLC sonucu eklendi |
| v0.18 | 10.12.2026 | UC-09: kural tablosundaki TCKN ve VKN satırının izin listesine `billing_party` ve `invoice`'taki satıcı ve alıcı kopyası girdi (gönderilen fatura değişmez; kimlik üretim anının kopyasıdır) |
| v0.19 | 10.12.2026 | UC-14: Bölüm 3.7'de ADR-019'un testleri öneriden kodlanan testlere geçti; Ç4'ün API sonucu 400 (uygulamanın doğrulama hatası) olarak düzeldi; "Telefondan sil" onayı ön yüz bileşen testindedir |
