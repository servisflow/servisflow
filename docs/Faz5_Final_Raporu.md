# PROJE RAPORU: FİNAL — ServisFlow

- **Proje adı:** ServisFlow — Küçük Oto Servisler için Araç Kabulden Teslime İş Emri Takibi
- **Ders:** Yazılım Kalite Standartları (YAZ401)
- **Doküman durumu:** v1.0 taslak — v2'ye göre yeniden yazıldı (18.12.2026). Ekip katkıları, öğrenilenler, demo kaydı ve v2 DIR puanlarının ekip onayı `[ekip]`
- **Depo:** <https://github.com/servisflow/servisflow> (güncel kod: [`v2` dalı](https://github.com/servisflow/servisflow/tree/v2))
- **Canlı sürüm:** <https://servisflow-07lr.onrender.com>
- **Teslim:** 21 Aralık 2026 (Hafta 14)

Bu rapor beş fazın son hâlini ders yönergesindeki sıraya göre özetler: ekip ve katkılar → Faz 1–5 çıktıları → iş paketi bazında DIR beyanları → referanslar → ekler. Önceki fazlarda yapılan düzeltmeler bu metne işlenmiştir. Ayrıntılar faz raporlarında ([Faz 1](Faz1_Raporu.md), [Faz 2](Faz2_Raporu.md), [Faz 3](Faz3_Raporu.md), [Faz 4](Faz4_Raporu.md)) ve bu raporların bağlantı verdiği `docs/v2/` belgelerindedir. Kurulum, çalıştırma ve test talimatı Ek B'dedir.

**Özet.** ServisFlow iki sürümde geliştirildi.

- **v1** (Faz 3 teslimi): tek kullanıcılı Streamlit uygulaması. Araç ziyaretindeki işler ✓ ile tamamlanır ve tamamlandığı güne göre dönemsel brüt iş bedeli raporlanır. 7 use case, 258 test, `ui` hariç %100 kapsama, en yüksek McCabe 6.
- **v2** (final): ekip, Figma'da tasarlanan tam servis akışına geçme kararı aldı. Araç kabulü, iş emri ve atölye panosu, teknisyen telefonu, müşteriye link ile ek iş onayı, teslim, tahsilat ve fatura, raporlar. Üç rol, 14 use case, FastAPI + React. Son ölçümde 1.810 arka uç ve 405 ön yüz testi geçiyor. Arka uçta satır kapsaması %98,85, dal kapsaması %95,36. Hiçbir fonksiyonun McCabe değeri 10'u aşmıyor. Uygulama Docker imajıyla yayında.

---

## 1. Ekip ve Katkılar

| Üye | Proje rolü | v2 use case | v1 use case | Katkılar |
| :--- | :--- | :--- | :--- | :--- |
| Ahmet Karavuş | Kimlik doğrulama ve güvenlik | UC-01 Giriş, servis ayarları ve personel | UC-01 Giriş | `[ekip]` |
| Alperhan Karşı | İş analisti, gereksinim | UC-02 Araç bulma, hızlı kayıt ve araç kartı | UC-02 Müşteri | `[ekip]` |
| Mehmet Kenan Dilberoğlu | Scrum master, arka uç | UC-05 Teknisyen: işlerim ve bulgu | UC-03 Araç | `[ekip]` |
| Ilgın Çutok | UI/UX ve dokümantasyon | UC-03 Dijital araç kabulü | UC-04 Ziyaret | v2 belgeleri, kodu ve Faz 4 ölçümleri: PR #30 – #61, #63 – #66 (PR kayıtlarına göre) |
| Kerem Erden | Yazılım mimarı, DevSecOps | UC-04 İş emri, kalemler ve atölye panosu | UC-05 İş listesi | #61 onayı; Render tanıtım yayını (#62); faz raporlarının v2 güncellemesi ve final rapor (#67); README (#68); final sunumu |
| Mehmet Ünsalan | Arka uç, beyaz kutu test | UC-06 Ek iş onayı | UC-06 Tamamlama | `[ekip]` |
| Ahmet Selim Dostabakan | Ekip lideri, kalite ve test | UC-07 Teslim ve kapanış | UC-07 Rapor | #62'nin birleştirilmesi; `[ekip: diğer katkılar]` |

Katkılar sütunu v2 PR kayıtlarından çıkarıldı; PR'larda görünmeyen katkıları (toplantı, test, tasarım, sunum) ekip ekler. v1 katkıları Faz 1 ve Faz 3 raporlarında kayıtlıdır.

**Sahiplik.** Yönerge gereği her üye en az bir use case'in sahibidir. v2'de her üye, v1'deki use case'inin v2 karşılığını aldı ([ekip-ve-roller](v2/faz1/ekip-ve-roller.md)). Kapsam genişlemesiyle gelen UC-08 – UC-14 (randevu, tahsilat ve fatura, raporlar, listeler, paketler, müşteri durum sayfası, çevrimdışı çalışma) belgede sahipsiz duruyor. v1 katkılarının ayrıntılı kaydı Faz 1 Raporu Bölüm 1'de ve Faz 3 Raporu Bölüm 3.3'tedir.

---

## 2. Faz 1 — Proje Konusu, Kapsam ve Gereksinimler

**Problem.** Küçük oto servislerinde araç kabulü, yapılacak işler ve müşterinin onayı kâğıtta ve telefonda yürür. Aracın geçmişi kaybolur. Ek işin onayı sözlü kalır. Hangi teknisyenin hangi işte olduğu görünmez. Dönemsel ciro elle ve hatalı hesaplanır.

**Çözüm (v2).** Araç gelir, danışman tablette kabul formunu doldurur (kilometre, yakıt, hasar fotoğrafı, müşteri imzası). İş emri açılır ve atölye panosunda izlenir. Teknisyen telefonunda işini başlatır ve bulgu kaydeder. Ek iş gerekirse müşteriye link gider, müşteri tek tek onaylar ya da reddeder. İş bitince teslim imzası alınır, tahsilat yapılır, fatura kesilir. Raporlar tamamlanan işlerden hesaplanır.

**Kapsamın evrimi.**

1. İlk fikir **Q-Task** (kurumsal görev ve SLA takibi) idi. Kapsamı ders süresine göre geniş bulunduğu için bırakıldı.
2. **v1:** dar MVP, tek kullanıcı. Stok, rol, ödeme ve fatura kapsam dışıydı.
3. **v2:** proje sorumlusunun 06.12.2026 kararıyla kapsam Figma tasarımıdır (K9). Fatura (K3), imza (K5), yalnız fatura için maskeli TCKN/VKN (K6) ve teknisyen telefonunda çevrimdışı çalışma (K7) kapsama alındı. Stok ve katalog (K4), mesaj gönderimi (K2), çok kiracılı kayıt (K1) ve çoklu şube kapsam dışı kaldı. Kararların gerekçeleri [gereksinimler](v2/faz1/gereksinimler.md) Bölüm 2.2'dedir.

**Aktörler.** Servis sahibi (yönetici), servis danışmanı, teknisyen. Araç sahibi sisteme giriş yapmaz; oturumsuz müşteri linkini kullanır.

**Use case'ler (v2).** UC-01 Giriş, servis ayarları ve personel · UC-02 Araç bulma, hızlı kayıt ve araç kartı · UC-03 Dijital araç kabulü · UC-04 İş emri, kalemler ve atölye panosu · UC-05 Teknisyen: işlerim ve bulgu · UC-06 Ek iş onayı · UC-07 Teslim ve kapanış · UC-08 Randevu · UC-09 Tahsilat ve fatura · UC-10 Raporlar · UC-11 Listeler ve müşteri kartı · UC-12 Hazır paketler · UC-13 Müşteri durum sayfası · UC-14 Çevrimdışı çalışma ([use-case-ler](v2/faz1/use-case-ler.md)).

**Gereksinimler.** 29 iş kuralı (BR), 32 fonksiyonel gereksinim (FR) ve ISO/IEC 25010'a göre 17 fonksiyonel olmayan gereksinim (NFR). Öne çıkan kurallar:

| Kod | Kural (özet) |
| :--- | :--- |
| Para | Tutarlar tamsayı kuruş, miktar yüzde birlik tamsayı; `float` yok. KDV kalem bazında, yuvarlama `(a + 50) // 100` |
| Durum | İş emri yalnız izinli geçişlerle ilerler (17 geçiş). Geçersiz geçiş servis katmanında reddedilir |
| BR-11 | Her iş emrinin en fazla bir müşteri linki vardır. Anahtar en az 128 bit rastgeledir. Teslimden sonra onay eylemleri kapanır |
| Onay | Müşteri kararı tek işlemde kaydedilir ve idempotenttir. Aynı karar ikinci kez gelirse hiçbir şey değişmez |
| BR-07, BR-20 | TCKN/VKN yalnız fatura için saklanır ve ekranda maskelenir |
| BR-23 | Teknisyen telefonu çevrimdışıyken bulgu ve süre kaydı kuyruğa alınır; bağlantı gelince gönderilir, kurala aykırı öğe gerekçesiyle reddedilir |

İzlenebilirlik zinciri (hikâye → UC → FR → BR → NFR → ekran → özellik dosyası) [izlenebilirlik](v2/faz1/izlenebilirlik.md)'tedir. Persona, kullanıcı hikâyeleri, yolculuk haritası, ekran envanteri ve tasarım sistemi `docs/v2/02-tanimlama/` – `06-tasarim-sistemi/` klasörlerindedir.

**Teknoloji ve süreç.** Arka uç: Python 3.11+, FastAPI, SQLAlchemy 2, SQLite, argon2-cffi, Pillow. Ön yüz: React, TypeScript, Vite. Kalite araçları: pytest ve pytest-cov, Hypothesis, black, flake8, import-linter, bandit, pip-audit, radon ve xenon. Ön yüzde ESLint, stylelint, `tsc` ve Vitest. GitHub Actions'ta iki iş çalışır: `arka-uc` ve `on-yuz`. Çalışma biçimi Scrumban, her değişiklik PR ile ([surec-ve-araclar](v2/faz1/surec-ve-araclar.md)).

---

## 3. Faz 2 — Gözden Geçirme, Kalite Kapıları, Test Planı ve Risk

### 3.1. Faz 1'in Gözden Geçirilmesi

**v1.** Gereksinimler ISO/IEC/IEEE 29148'in iyi gereksinim özelliklerine göre incelendi. 14 bulgunun 14'ü kabul edildi. Örnekler:

- RV-01: geri alma yoluyla geçmiş günün raporu değişebiliyordu. Geri alma aynı günle sınırlandı.
- RV-02: plaka Türkçe kurallarla büyük harfe çevriliyordu. Latin büyük harfe geçildi.
- RV-07: kaba kuvvet savunması tanımsızdı. 3 hatadan sonra CAPTCHA kuralı eklendi.

**v2.** İnceleme yöntemi, otomatik belge denetimleri ve bulgu kayıt tablosu [faz1-incelemesi](v2/faz2/faz1-incelemesi.md)'nde hazırlandı. İnceleme toplantısının kaydı belgede henüz doldurulmadı.

### 3.2. Kalite Kapıları

| Kapı | Ne zaman | Geçiş koşulu (özet) |
| :--- | :--- | :--- |
| KK-1 Belge | Her faz kapanmadan önce | Önceki fazın inceleme kaydı yazılmış; yüksek bulgular kapalı; her Must hikâyesi UC, FR ve özellik dosyasına bağlı |
| KK-2 Tasarım | Ekran koda geçmeden önce | Tasarım kontrol listesi; kodlanınca kontrast ve 360 px denetimleri (axe-core) |
| KK-3 Birleştirme | Her PR | CI kontrollerinin tamamı geçer; doğrulayıcı raporu; PR'ı açan dışında 1 onay |
| KK-4 Test tamamlama | Faz 4 sonu | Tam tarama ve keşif turu; Kritik ve Yüksek açık hata 0; TLA+ modeli; kullanılabilirlik testi |
| KK-5 Yayın | Sürüm PR'ından ve bulut yayınından önce | KK-4 geçilmiş; temiz makinede README kurulumu; bulutta tam tarama; depoda gizli bilgi yok |

KK-3'teki CI adımları:

- **Arka uç:** black, flake8, import-linter (katman kuralları), yasaklı API denetimi, bandit, pip-audit, radon ve xenon (McCabe), pytest ve kapsama, belge denetimi.
- **Ön yüz:** ESLint (`complexity` kuralı dahil), stylelint, TypeScript, Vitest ve kapsama, `npm audit`, derleme.

Ayrıntılar: [kalite-kapilari](v2/faz2/kalite-kapilari.md).

### 3.3. Test Planı ve Doğrulama Çerçevesi

[Test planı](v2/faz2/test-plani.md) beş seviye tanımlar: birim (servis fonksiyonları, ön yüz bileşenleri), entegrasyon (servis + veritabanı, API yolları), sistem (özellik haritasındaki akışlar, 360 px, erişilebilirlik), model denetimi (iş emri durumları ve çevrimdışı kuyruk için TLA+) ve kabul (5 katılımcılı kullanılabilirlik testi planı). Teknikler:

- sınır değer ve denklik sınıfları
- karar tablosu
- durum geçişi (iş emri durum makinesi)
- özellik tabanlı test (Hypothesis, para hesapları)
- hata tahmini (aynı linkten iki eşzamanlı karar, çevrimdışı kuyrukta çakışma)

[Doğrulama çerçevesi](v2/faz2/dogrulama-cercevesi.md) her sert kuralı bir CI kontrolüne bağlar. `tools/prove_rules.py`, her kuralın bilerek bozulmuş bir örnekte gerçekten kaldığını gösterir. Çalışan uygulama, özellik haritasındaki (`docs/v2/ozellik-haritasi/`) senaryolarla bir tarayıcı sürücüsü üzerinden doğrulanır.

### 3.4. Güvenlik Risk Değerlendirmesi

Veri akış diyagramı ve güven sınırları çizildi. STRIDE ile **32 tehdit** belirlendi ve her biri Risk = Olasılık × Etki ile puanlandı ([guvenlik-risk](v2/faz2/guvenlik-risk.md)). Yüksek riskli 9 tehdit: R-01, R-05, R-11, R-20, R-23, R-25, R-26, R-30, R-32. Bunların her biri koda, teste, CI kontrolüne ya da yayın kapısına bağlandı. Başlıca tehdit türleri ve önlemleri:

| Tehdit türü | Önlem |
| :--- | :--- |
| Parola tahmini | Argon2id; 3 hatadan sonra kendi sunucumuzda üretilen CAPTCHA; deneme sayımı kullanıcı adına göre |
| Rol aşımı (teknisyenin başkasının işini görmesi) | Rol ve sahiplik denetimi servis katmanında (ADR-009) ve API testleri |
| Müşteri linkinin tahmini ya da sızması | 256 bit HMAC-SHA256 anahtar; veritabanında yalnız SHA-256 özeti; `compare_digest`; günlüklerde maskeleme |
| CSRF ve oturum çalma | HttpOnly, Secure, SameSite=Strict çerez ve CSRF anahtarı (ADR-016) |
| Zararlı fotoğraf dosyası | Pillow ile yeniden kodlama ve meta verinin silinmesi (ADR-012) |
| Açığı olan bağımlılık | Sabit sürümler; CI'da pip-audit ve `npm audit` |

---

## 4. Faz 3 — Tasarım, Kodlama ve Kod İncelemesi

### 4.1. Faz 2'nin Gözden Geçirilmesi

**v1.** En önemli bulgu RV3-01'di. Faz 2'de öngörülen `client.showErrorDetails = false` ayarı, kurulu Streamlit sürümünde "yığın izini göster" anlamına geliyordu. Değer `"none"` yapıldı.

**v2.** Gözden geçirme belgesi [faz2-incelemesi](v2/faz3/faz2-incelemesi.md)'nde hazırlandı. Toplantı kaydı henüz doldurulmadı.

### 4.2. Mimari Seçenekler ve Karar

| Seçenek | Artı | Eksi |
| :--- | :--- | :--- |
| A. Streamlit (v1'in devamı) | Ekip biliyor; hızlı | Tasarım sistemi uygulanamaz; telefon ekranı ve oturumsuz müşteri sayfası zor |
| B. Python + HTML şablonları | Tek dil | Çevrimdışı telefon ve zengin pano için yine JavaScript gerekir |
| **C. FastAPI + React (seçildi)** | Tasarım koda birebir girer; telefon ve tablet ekranları iyi çalışır; API sözleşmesi test edilebilir | Öğrenme yükü; çerez, CSRF, XSS ve paket tedarik zinciri gibi ek güvenlik işleri |

Karar ekipçe 25.11.2026'da alındı ([mimari-ve-kararlar](v2/faz3/mimari-ve-kararlar.md)). Seçim, mimarinin güvenlik yükünü artırdı ama v1'in kalite kararları korundu:

- katmanlar
- kuruş tamsayı
- `Clock` ile zaman
- İstanbul günü
- giriş kuralları

| ADR | Karar |
| :--- | :--- |
| 001 (güncel) | `api → services → repository` katmanları; import-linter ile CI'da zorunlu |
| 003 (güncel) | Para kuruş, miktar yüzde birlik tamsayı, KDV kalem bazında |
| 009 | Rol ve sahiplik denetimi servis katmanında (`services/access.py`) |
| 010 | İş emri durum makinesi, 17 izinli geçiş |
| 011 | Oturumsuz müşteri linki; veritabanında yalnız anahtarın özeti |
| 012 | Fotoğraflar temizlenerek veritabanında saklanır |
| 013 | Müşteri kararı tek işlemde ve idempotent |
| 015 – 018 | React/TS/Vite ve tasarım belirteçleri; oturum çerezi ve CSRF; tek köken (FastAPI derlenmiş ön yüzü sunar); OpenAPI'den üretilen TypeScript türleri |
| 019 – 022 | Çevrimdışı çalışma, fatura bağdaştırıcısı (test modu), imza, teslimden sonra müşteri linki (öneri) |

Veri şeması ve kısıtların dayanakları [veri-semasi](v2/faz3/veri-semasi.md)'ndadır. Servis fonksiyonları, API yolları ve ön yüz modülleri [servis-arayuzleri](v2/faz3/servis-arayuzleri.md)'ndedir. SQLite tür dayatmadığı için sınırlar hem servis katmanında hem CHECK kısıtlarında tutulur. Servis fişi kapanıştan sonra tetikleyicilerle değiştirilemez.

### 4.3. Kodlama ve Kod İncelemesi

Kod `v2` dalında, use case başına dallarla geliştirildi ve PR'larla birleştirildi. Ölçeği göstermek için örnek PR'lar:

- #30 v2 altyapısı
- #61 araç kartı
- #63 atölye panosu ekleri
- #62 ve #64 yayın dosyaları

**v1 incelemeleri.** Bulgular KR-01 – KR-09 olarak Faz 3 Raporu'na işlendi. Örnekler:

- KR-01, KR-02: SQLite'ın uzunluk dayatmadığı canlı denemeyle görüldü. CHECK kısıtları eklendi.
- KR-08: tutar girişi tam TL'ye çevrildi (BR-01 v1.4).

**v2 incelemeleri** ([kod-inceleme-kayitlari](v2/faz3/kod-inceleme-kayitlari.md)). UC-06 ve UC-07 PR'larında 6 bulgu kaydedildi (KR-01 – KR-06). Hepsi düşük önemli hatadır ve veri riski taşımaz. Düzeltmeleri ertelendi. Her biri için bulguyu yakalayacak test önerildi. Bulgular yerelde yeniden üretilmedi.

---

## 5. Faz 4 — Test, Ölçüm ve Devreye Alma

### 5.1. Testler

Ölçüm 17.12.2026'da, `854c709` commit'inde yapıldı. Kaynak: [`docs/v2/faz4/olcum/testler.json`](v2/faz4/olcum/testler.json).

| Katman | Kapsam | Sonuç | Kapsama |
| :--- | :--- | :--- | :--- |
| Mimari kurallar (beyaz kutu) | Katman sınırları, yasaklı API'ler, rol denetimi | 108 test | — |
| Servis ve birim (beyaz kutu) | İş kuralları, durum makinesi, para, Hypothesis | 1.443 test | — |
| API (kara kutu) | HTTP sözleşmesi, yetki, hata kodları | 259 test | — |
| **Arka uç toplam** | | **1.810 geçti, 0 kaldı, 1 atlandı** | Satır %98,85 · dal %95,36 |
| Ön yüz (Vitest) | 62 dosya; bileşen, çevrimdışı kuyruk, API istemcisi | **405 geçti, 0 kaldı** | Satır %90,66 · dal %84,95 |

**Gereksinimden teste izlenebilirlik:**

- 29 BR'nin 29'u en az bir testte geçiyor.
- 32 FR'nin 30'u testli. FR-25 ve FR-31 testsiz.
- 17 NFR'nin 13'ü testli. NFR-01, NFR-02, NFR-03 ve NFR-09 testsiz.

**Kara kutu ve yayın testleri.** Pre-production ve production testleri bir Oracle Cloud makinesinde (Frankfurt, Caddy ve Let's Encrypt) yürütüldü ([yayin-test-raporu](v2/faz4/yayin-test-raporu.md)). Denenen alanlar:

- HTTPS ve çerez bayrakları
- rol ve sahiplik yetkisi
- müşteri linkinin teslimden sonra kapanması
- yedekten geri yükleme
- yük denemesi

5 düşük önemli bulgu kaydedildi:

| Bulgu | Açıklama |
| :--- | :--- |
| B-01 | HSTS başlığı eksik |
| B-02 | Yanıtta iki `Server` başlığı var |
| B-03 | Rapor uç noktasında parametre denetimi yetki denetiminden önce çalışıyor |
| B-04 | Demo verisinde fatura ayarı yok |
| B-05 | Yük altında ilk isteklerin yanıtı yaklaşık 7 sn sürüyor |

**v1 kullanıcı testi.** v1'de ekip dışı bir katılımcı ana akışı 2 dk 20 sn'de yardımsız tamamladı (TC-31). Katılımcı bir hata buldu (H4-02), hata düzeltildi.

**Yapılmayanlar:**

- KK-4 tam taraması ve keşif turu
- v2 kullanılabilirlik testi
- araçla sızma testi (ör. OWASP ZAP)
- README kurulumunun temiz makinede denenmesi

Bu maddeler bu raporda yapılmış gibi gösterilmez.

### 5.2. McCabe Karmaşıklığı

Kaynak: [`mccabe-ozet.json`](v2/faz4/olcum/mccabe-ozet.json). Fonksiyon ve modül listeleri aynı klasördedir.

| Katman | Araç | Fonksiyon | Ortalama | Ortanca | En yüksek | Eşik (> 10) üstü | Derece |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Arka uç | radon 6.0.1 | 530 | 2,57 | 2 | 10 | 0 | A: 495 · B: 35 |
| Ön yüz | ESLint `complexity` | 1.249 | 2,03 | 1 | 10 | 0 | A: 1.169 · B: 80 |

**Yorum.**

- **Eşik:** Hiçbir fonksiyon eşiği aşmıyor; xenon ve ESLint aşanı CI'da reddeder.
- **Ortalama:** Ortalamanın 2–2,6 arasında olması, iş kurallarının küçük ve ayrı test edilebilir fonksiyonlara bölündüğünü gösteriyor.
- **API katmanı:** Ortalama 1,86, en yüksek değer 5. İş kuralı servislerde kaldığı için bu katman ince.
- **Eşikteki fonksiyonlar:** Eşiğe tam oturan (10) fonksiyonlar bölünmeye ilk adaydır. Karmaşıklık, test sayısının alt sınırını da verir: değeri 10 olan bir fonksiyon en az 10 bağımsız yolla sınanmalıdır.
- **v1 ile karşılaştırma:** v1'de en yüksek değer 6'ydı. v2'de alan büyüdükçe en yüksek değer arttı ama ortalama düşük kaldı.

### 5.3. Devreye Alma

| Ortam | Adres | Amaç |
| :--- | :--- | :--- |
| **Canlı tanıtım** | <https://servisflow-07lr.onrender.com> | Demo ve değerlendirme. Render ücretsiz plan, Docker imajı |
| Pre-production / production testi | Oracle Cloud Always Free makinesi | Yayın testleri ([yayin-test-raporu](v2/faz4/yayin-test-raporu.md)) |
| v1 (geçmiş) | <https://servisflow.streamlit.app> | Faz 4 v1 yayını |

**Yayın biçimi:**

1. İmaj iki aşamada derlenir: Node ile ön yüz derlenir, Python imajına yalnız derlenmiş dosyalar kopyalanır.
2. FastAPI hem API'yi hem ön yüzü aynı kökenden sunar (ADR-017).
3. Açılışta sentetik demo verisi yüklenir.

**Bilinen kısıtlar:**

- Ücretsiz planda disk kalıcı değildir; yeniden başlatmada veriler demo hâline döner.
- Uygulama bir süre kullanılmazsa uyur; ilk açılış yaklaşık bir dakika sürebilir.
- Adres herkese açıktır; yalnız uydurma veri girilir.
- Gerçek fatura gönderimi yapılmaz; bağdaştırıcı test modundadır.

---

## 6. Faz 5 — Son Durum, Demo ve Öğrenilenler

### 6.1. Son Durum

| Gösterge | v1 | v2 |
| :--- | :--- | :--- |
| Use case | 7 / 7 | 14 tanımlı |
| Otomatik test | 258 | 1.810 arka uç + 405 ön yüz |
| Kapsama | %100 (`ui` hariç, satır + dal) | Arka uç satır %98,85, dal %95,36 · ön yüz satır %90,66, dal %84,95 |
| En yüksek McCabe | 6 | 10 (eşik 10, aşan yok) |
| Yayın | Streamlit Community Cloud | Render (Docker); testler Oracle Cloud'da |
| Açık maddeler | — | KR-01 – KR-06, B-01 – B-05, testsiz FR/NFR'ler, Bölüm 5.1'deki yapılmayan testler |

### 6.2. Demo

Demo canlı sitede, sentetik verilerle yapılır:

1. Yönetici girişi ve atölye panosu.
2. Danışman araç kabulü: fotoğraf ve imza.
3. İş emri ve kalemler.
4. Teknisyen telefonunda işi başlatma ve bulgu kaydı.
5. Müşteri linkinden ek işin onayı.
6. Teslim, tahsilat ve rapor.

Demo hesaplarının kullanıcı adı ve parolası depoya yazılmaz; ekipte tutulur. Demo tarihi ve gözlemler: `[ekip]`

### 6.3. Ekip Olarak Çıkarılan Dersler

1. **Kapsama doğruluk değildir.** v1'de %100 kapsamaya rağmen H4-02'yi ekip dışı bir kullanıcı buldu. v2'de bu yüzden testlerin yanında izlenebilirlik ölçüldü; iki FR'nin ve dört NFR'nin testsiz olduğu böyle görüldü.
2. **Belgeye değil kurulu sürüme bak.** `showErrorDetails = false` kararı kurulu sürümde ters çıktı (RV3-01). SQLite'ın uzunluk dayatmadığı canlı denemeyle görüldü.
3. **Kalite kararları mimariden bağımsız taşınabilir.** v1'den v2'ye arayüz tümüyle değişti. Kuruş tamsayı, `Clock`, katman kuralları ve giriş kuralları aynen taşındı. Önceki testlerin mantığı yeni kod için de kullanıldı.
4. **Kapsam büyüdükçe kanıt yükü büyür.** v2'de üç rol, müşteri linki ve fotoğraf yükleme geldi; tehdit sayısı 14'ten 32'ye çıktı. Her yeni özellik, yeni bir yetki ve doğrulama işi getirdi.
5. **Onay, yapılan doğrulamayı kaydeder.** Hazır onay metinlerinde gerçekleşmemiş doğrulamalar vardı (İP-8). Kural değişti: onay metni yalnız inceleyenin gördüğünü yazar.

### 6.4. Her Üyenin Öğrendikleri

Her üye kendi adıyla, en fazla 3–4 cümle yazar: ne öğrendi, hangi hatayı fark edip düzeltti, YZ desteği olmadan neyi açıklayabilir. Ayrıntılı "Öğrenmeyi Destekleme" bölümü ayrı DIR belgesinin sonundadır.

| Üye | Öğrendikleri |
| :--- | :--- |
| Ahmet Karavuş | `[kendisi yazacak]` |
| Alperhan Karşı | `[kendisi yazacak]` |
| Mehmet Kenan Dilberoğlu | `[kendisi yazacak]` |
| Ilgın Çutok | `[kendisi yazacak]` |
| Kerem Erden | `[kendisi yazacak]` |
| Mehmet Ünsalan | `[kendisi yazacak]` |
| Ahmet Selim Dostabakan | `[kendisi yazacak]` |

---

## 7. İş Paketi Bazında DIR Beyanları

Her YZ kullanımı İSTÜN DIR Rehberi V2'ye göre beyan edilir. D (Discover), I (Interact) ve R (Review) 1–5 arası tam sayıdır ve **DIR = Floor(0,8 × D × I × R)** ile hesaplanır. Puanları ekip verir. Gerekçeler, kontrol listesi kodları ve öğrenmeyi destekleme bölümleri ayrı **Yapay Zekâ Kullanım Beyanı** belgesindedir. Bu tablo onun özetidir.

| Faz | İş paketi | YZ aracı | D | I | R | DIR | Bant |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| 1 | İP-1 Faz 1 ilk taslak | OpenAI ChatGPT | 3 | 4 | 3 | 28 | 2 |
| 1 | İP-2 Kapsam daraltma ve Faz 1 v1.0 | Claude Code | 4 | 4 | 4 | 51 | 3 |
| 2 | İP-3 Faz 2 raporu ve kalite altyapısı | Claude Code | 4 | 4 | 4 | 51 | 3 |
| 3 | İP-4 Kod iskeleti ve ADR'ler | Claude Code | 4 | 4 | 4 | 51 | 3 |
| 3 | İP-5 UC-07 servis katmanı | Claude Code | 4 | 4 | 4 | 51 | 3 |
| 3 | İP-6 UC-01 – UC-06 servis katmanı | Claude Code | 4 | 4 | 4 | 51 | 3 |
| 3 | İP-7 Arayüz, KR-08, KR-09 | Claude Code, Playwright | 4 | 5 | 4 | 64 | 4 |
| 3 | İP-8 Kod incelemesi desteği | Claude Code, Claude Cowork | 4 | 3 | 4 | 38 | 3 |
| 4 | İP-9 McCabe ölçümü ve iyileştirme (v1) | Claude Code | 4 | 4 | 4 | 51 | 3 |
| 4 | İP-10 Devreye alma, TC-31, H4-02 (v1) | Claude Code | 4 | 4 | 5 | 64 | 4 |
| 1–3 | İP-11 v2 belgeleri: kapsam, gereksinimler, risk, mimari | Claude tabanlı ajan | 4 | 4 | 3 | 38 | 3 |
| 3 | İP-12 v2 kodlaması (UC-01 – UC-14) | Claude tabanlı ajan | 4 | 4 | 4 | 51 | 3 |
| 4 | İP-13 v2 test ölçümleri, McCabe ve yayın testleri | Claude tabanlı ajan | 4 | 4 | 3 | 38 | 3 |
| 4 | İP-14 Render yayını ve demo verisi (#62) | Claude Code | 4 | 4 | 3 | 38 | 3 |
| 5 | İP-15 Faz raporlarının v2 güncellemesi, final rapor ve sunum | Claude Code | 4 | 4 | 3 | 38 | 3 |

**Gelişim (v1 paketleri).** İlk paket (İP-1) Bant 2'de kaldı, çünkü negatif yönergeler ve kabul kriterleri tanımlanmamıştı. Sonraki paketlerde kurallar `CLAUDE.md`'de kalıcı hâle getirildi: kapsam genişletilmez, yapılmamış doğrulama yazılmaz, puanları ve kararları ekip verir, kişisel veri verilmez. Bu paketler Bant 3–4'e çıktı. Hiçbir pakette farklı modeller karşılaştırılmadı (B4 eksik).

**İP-15 (bu rapor).** Bu rapor Claude Code ile, `docs/v2/` belgeleri ve ölçüm dosyalarından özetlenerek hazırlandı. Sayılar ölçüm JSON'larıyla karşılaştırıldı. Bilinmeyen yerler `[ekip]` bırakıldı. İP-11 – İP-15'in puanları YZ önerisidir ve ekip onayına kadar taslaktır. v2 paketlerinde (İP-11 – İP-13) R puanının 3'te kalmasının nedeni, inceleme toplantı kayıtlarının ve KK-4 testlerinin eksik olmasıdır.

---

## 8. Referanslar

1. ISO/IEC 25010:2023, *Systems and software engineering — SQuaRE — Product quality model*.
2. ISO/IEC/IEEE 29148:2018, *Systems and software engineering — Life cycle processes — Requirements engineering*.
3. ISO/IEC/IEEE 29119-3:2021, *Software and systems engineering — Software testing — Part 3: Test documentation*.
4. McCabe, T. J. (1976). A Complexity Measure. *IEEE Transactions on Software Engineering, SE-2*(4), 308–320.
5. Shostack, A. (2014). *Threat Modeling: Designing for Security.* Wiley.
6. Galin, D. (2004). *Software Quality Assurance: From Theory to Implementation.* Addison-Wesley.
7. Nygard, M. (2011). *Documenting Architecture Decisions.*
8. OWASP Top 10 (2021); OWASP Password Storage, Session Management ve CSRF Prevention Cheat Sheet'leri.
9. Teknik belgeler: FastAPI, SQLAlchemy 2, React, Vite, Vitest, argon2-cffi, Pillow, pip-audit (PyPA), Radon, ESLint `complexity` kuralı, Playwright, Render ve Docker.
10. Bağrıyanık, S. *Yükseköğretimde Sorumlu Yapay Zekâ Kullanımına Dair Bir Öneri: DIR Çerçevesi* (İSTÜN DIR Rehberi V2) ve *Yapay Zekâ Kullanım Beyanı Şablonu*, ders materyali.
11. YAZ401 Yazılım Kalite Standartları ders yönergesi ve izlencesi, İstanbul Sağlık ve Teknoloji Üniversitesi, 2026–2027 Güz.
12. Q-Task: Kurumsal Görev, Kalite ve SLA Takip Sistemi, <https://github.com/alperhank/q-task-quality-system> (erişim: 22.10.2026).
13. Yapay zekâ araçları: OpenAI ChatGPT; Anthropic Claude (Claude Code, Claude Cowork). Kullanım Bölüm 7'de ve DIR belgesinde beyan edilmiştir.

---

## Ekler

### Ek A. Bağlantılar

- Depo: <https://github.com/servisflow/servisflow>. Güncel kod `v2` dalındadır: <https://github.com/servisflow/servisflow/tree/v2>
- Canlı sürüm: <https://servisflow-07lr.onrender.com>. Yalnız sentetik veri vardır; veriler kalıcı değildir.
- Faz raporları: [Faz 1](Faz1_Raporu.md) · [Faz 2](Faz2_Raporu.md) · [Faz 3](Faz3_Raporu.md) · [Faz 4](Faz4_Raporu.md). Her raporun Bölüm 0'ı v2 özetidir.
- v2 belgelerinin dizini: [`docs/v2/README.md`](v2/README.md)
- CI: `.github/workflows/ci.yml`, iki iş: `arka-uc` ve `on-yuz`

### Ek B. Kurulum, Çalıştırma ve Test Talimatı (v2)

Gereksinimler: Python 3.11 ya da üstü, Node.js 24, Git. Ayrıntılı talimat depodaki `README.md`'dedir.

```bash
git clone https://github.com/servisflow/servisflow.git
cd servisflow
git switch v2
python -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt
pip install -e .
cd frontend && npm ci && npm run build && cd ..
python -m servisflow.demo_data         # sentetik demo verisi; kullanıcı adlarını ekrana yazar
uvicorn servisflow.main:create_app --factory
```

Tarayıcıda <http://127.0.0.1:8000> açılır. Gerçek kullanım için demo verisi yerine ilk yönetici hesabı açılır:

```bash
python -m servisflow.create_manager --full-name "Ad Soyad" --username kullanici_adi
```

Testler ve kalite kontrolleri (CI ile aynı adımlar):

```bash
python tools/run_ci.py                 # iki işin bütün adımları
python tools/run_ci.py --job arka-uc   # yalnız arka uç: black, flake8, import-linter, bandit, pip-audit, xenon, pytest --cov
python tools/run_ci.py --job on-yuz    # yalnız ön yüz: ESLint, stylelint, tsc, Vitest, npm audit, derleme
python tools/prove_rules.py            # her kuralın bozuk örnekte kaldığının kanıtı
```

Docker ile çalıştırma (canlı sürümle aynı imaj): depo kökündeki `Dockerfile` derlenir. Konteyner `PORT` ortam değişkenindeki portu dinler.

### Ek C. Değişiklik Geçmişi

| Sürüm | Tarih | Değişiklik |
| :--- | :--- | :--- |
| v0.1 | 14.11.2026 | Faz 1–4 raporlarından ilk taslak (v1); ekip ve öğrenme bölümleri `[ekip]` |
| v1.0 taslak | 18.12.2026 | v2'ye göre yeniden yazıldı: v2 kapsamı, 14 UC, FastAPI + React mimarisi, Faz 4 v2 ölçümleri, Render canlı sürümü, v2 kurulum talimatı; v1 özetle korundu; DIR tablosuna İP-11 – İP-15 eklendi; taslak puanlar YZ önerisi (ekip onayı bekliyor) |
