# ServisFlow — Araç Bazlı Servis İş Takibi ve Dönemsel Brüt İş Bedeli Raporlama

> **Durum:** Faz 1 ve Faz 2 tamamlandı. Faz 3 sürüyor: yedi use case'in servis katmanı ve ekranları `main`'de, uygulama uçtan uca çalışıyor. `v2` dalında v2 iskeleti (FastAPI + React) var; teknoloji, depo düzeni ve kurulum bölümleri v2'yi anlatır.  
> **Ders:** Yazılım Kalite Standartları · **Ekip:** 7 kişi · **Son güncelleme:** 04.12.2026

**ServisFlow**, küçük bir oto serviste her araç için **To-Do uygulaması mantığında yapılacak işler listesi** tutan, işler **✓** ile tamamlandığında tutarlarını tamamlanma gününe yazan ve **günlük / haftalık / aylık / yıllık brüt iş bedelini** raporlayan sade bir web uygulamasıdır.

Proje bilinçli olarak **dar bir MVP** olarak tasarlanmıştır: amaç çok özellik eklemek değil, az sayıda özelliği **ölçülebilir kalite hedefleriyle, test edilmiş ve izlenebilir biçimde** geliştirmektir.

## 🎯 Somut işleyiş

**Örnek (temsili kayıtlar):**

1. `Müşteri ekle` → **Can GPT** kaydı oluşturulur.
2. `Araç ekle` → **34 BJK 321 — Isuzu 10 Long** bu müşteriye bağlanır.
3. Araç servise geldiğinde `Yeni servis ziyareti` açılır; **tarih/saat sistem tarafından otomatik** kaydedilir.
4. Ziyarete yapılacak işler eklenir:

   | ✓ | İş başlığı | Not | Tutar |
   | :---: | :--- | :--- | ---: |
   | ☐ | Ön sol teker | Bilya, keçe, bijon + işçilik | 1.600 TL |
   | ☐ | Yağ değişimi | Motor yağı + filtre | 1.200 TL |

5. İş bitince yanındaki **✓** işaretlenir. Sistem **tamamlanma zamanını** atar, işin tutarını kilitler ve iş **tamamlandığı günün** raporunda **yalnızca bir kez** görünür.
6. Araç başka gün tekrar gelirse **yeni bir servis ziyareti** açılır; önceki ziyaretlerin geçmişi korunur.

## 📅 Dönemsel brüt iş bedeli

Raporlar, **tüm araçlardaki ✓ yapılmış işleri** `completed_at` tarihine göre toplar. Gün sınırları `Europe/Istanbul` takvimine göredir.

| Tamamlanma günü | İş | O günün brüt iş bedeli |
| :--- | :--- | ---: |
| 22 Ekim | Ön sol teker ✓ | 1.600 TL |
| 23 Ekim | Yağ değişimi ✓ | 1.200 TL |
| **İki günü kapsayan hafta** | | **2.800 TL** |

- Açık (✓ yapılmamış) işler rapora girmez.
- ✓ iki kez tıklansa da tutar **ikiye katlanmaz** (idempotent tamamlama).
- Dün açılıp bugün ✓ yapılan iş **bugüne** yazılır.

> **Finansal tanım:** Bu metrik *tamamlanan işlerin brüt bedelidir*; tahsil edilmiş para, net kâr veya muhasebe geliri değildir.

## 📋 Yedi kullanım durumu

| UC | Kullanım durumu | Odak kalite özelliği (ISO/IEC 25010) |
| :--- | :--- | :--- |
| **UC-01** | Kimlik Doğrulama ve Güvenli Oturum Yönetimi | Güvenlik |
| **UC-02** | Müşteri Kaydı, Girdi Doğrulama ve Arama | Fonksiyonel uygunluk |
| **UC-03** | Araç Kaydı, Plaka Normalizasyonu ve Tekillik Denetimi | Veri bütünlüğü |
| **UC-04** | Servis Ziyareti (İş Emri) Açılışı ve Otomatik Zaman Damgalama | İşlemsel doğruluk |
| **UC-05** | Görev Tabanlı İş Listesi Yönetimi (ekle / düzenle / sil) | Kullanılabilirlik, doğruluk |
| **UC-06** | İdempotent Görev Tamamlama (✓) ve Tutar Kilitleme | Güvenilirlik, tutarlılık |
| **UC-07** | Araç Servis Geçmişi ve Zaman Dilimi Duyarlı Dönemsel Raporlama | Doğruluk, kullanılabilirlik |

## 👥 Ekip

| Üye | İsim | Proje rolü | Sahibi olduğu use case |
| :--- | :--- | :--- | :--- |
| 1 | Ahmet Karavuş | Kimlik Doğrulama ve Güvenlik Geliştiricisi | UC-01 |
| 2 | Alperhan Karşı | İş Analisti / Gereksinim Mühendisi | UC-02 |
| 3 | Mehmet Kenan Dilberoğlu | Scrum Master / Backend | UC-03 |
| 4 | Ilgın Çutok | UI/UX / Dokümantasyon | UC-04 |
| 5 | Kerem Erden | Yazılım Mimarı / DevSecOps | UC-05 |
| 6 | Mehmet Ünsalan | Backend / Beyaz Kutu Testleri | UC-06 |
| 7 | Ahmet Selim Dostabakan | Ekip Lideri / QA ve Test Lideri | UC-07 |

### Use case sorumluları (Faz 3 itibarıyla)

| Use case | Sahibi (yönerge: kişi başı en az 1 UC) | Geliştiren | İnceleyen (PR onayı) |
| :--- | :--- | :--- | :--- |
| UC-01 | Ahmet Karavuş | Kerem Erden (servis #15, giriş ekranı #18) | Ahmet Selim Dostabakan (#15, #18) |
| UC-02 | Alperhan Karşı | Kerem Erden (servis #15, ekran #19) | Ahmet Selim Dostabakan (#15, #19) |
| UC-03 | Mehmet Kenan Dilberoğlu | Kerem Erden (servis #15, ekran #19, plaka önerisi #20) | Ahmet Selim Dostabakan (#15, #19, #20) |
| UC-04 | Ilgın Çutok | Kerem Erden (servis #15, ekran #19) | Ahmet Selim Dostabakan (#15, #19) |
| UC-05 | Kerem Erden | Kerem Erden (servis #15, ekran #19, tam TL #20) | Ahmet Selim Dostabakan (#15, #19, #20) |
| UC-06 | Mehmet Ünsalan | Kerem Erden (servis #16, ekran #19) | Ahmet Selim Dostabakan (#16, #19) |
| UC-07 | Ahmet Selim Dostabakan | Ahmet Selim Dostabakan (servis #11, #17); Kerem Erden (rapor ekranı #19) | Kerem Erden (#11, #17); Ahmet Selim Dostabakan (#19) |

Her use case'in bir sahibi vardır ve sahiplik değişmedi. Kodu fiilen yazan ve inceleyen üyeler ayrıca gösterilir; ayrıntılı kayıt Faz 3 Raporu 3.3 ve 3.4'tedir. UC-01 – UC-04 sahipleri Faz 3 sırasında GitHub organizasyonuna eklenmediği, UC-06 sahibi de bu dönemde ulaşılamadığı için bu use case'leri Kerem Erden geliştirdi (YZ destekli).

## 🔄 Veri ilişkileri

```mermaid
flowchart LR
    A[Müşteri] -->|1..N| B[Araç]
    B -->|1..N| C[Servis ziyareti]
    C -->|1..N| D[İş: Ön sol teker ☐/✓]
    C -->|1..N| E[İş: Yağ değişimi ☐/✓]
    D --> F[completed_at + kilitli tutar]
    E --> F
    F --> G[Günlük / haftalık / aylık / yıllık toplam]
```

**Tablolar:** `User`, `Customer`, `Vehicle`, `ServiceVisit`, `ServiceTask`. Tutarlar **kuruş cinsinden tamsayı** saklanır; zaman damgaları UTC tutulur, raporlar İstanbul saatine çevrilerek hesaplanır.

## 🚫 Kapsam dışı (bilinçli olarak)

Stok/envanter, parça bazlı fiyat satırları, çoklu rol ve yetki matrisi, ödeme/tahsilat, fatura/KDV, çoklu şube, SMS/WhatsApp bildirimleri, mobil uygulama.

## 🛠️ Teknoloji ve kalite araç seti

| Katman | Araç |
| :--- | :--- |
| Arka uç | Python 3.11+, FastAPI, Uvicorn, Pydantic |
| Ön yüz | React, TypeScript (katı mod), Vite, React Router |
| Veri | SQLite, SQLAlchemy |
| Parola güvenliği | Argon2id (`argon2-cffi`) |
| Fotoğraf işleme | Pillow |
| Test ve kapsama | pytest, pytest-cov, Hypothesis · Vitest, Testing Library |
| Karmaşıklık | radon (McCabe raporu), xenon (CI eşiği) · ESLint `complexity` |
| Stil ve statik analiz | black, flake8, import-linter · ESLint (Prettier dahil), stylelint, `tsc` |
| Güvenlik taraması | bandit (kaynak kod) · pip-audit ve `npm audit` (bağımlılıklar) |
| Süreç | GitHub Projects (Scrumban), PR + code review, GitHub Actions (CI) |

**Mimari:** Katmanlı monolit. `api` katmanı (FastAPI uç noktaları) yalnız `services`'i çağırır. `services` katmanı (iş kuralları) yalnız `repository`'yi çağırır ve web çatısını içe aktarmaz. `repository` katmanı veritabanına erişir. Ön yüz (`frontend/`) yalnız API'yi çağırır. FastAPI, ön yüzün derlenmiş dosyalarını da sunar; uygulamanın tek kökeni vardır. Kararlar: [mimari ve kararlar](docs/v2/faz3/mimari-ve-kararlar.md), ADR-001 ve ADR-017.

**Kalite hedefleri:** Arka uçta (`api`, `services`, `repository`) satır ve dal kapsaması ≥ %80, ön yüzde ≥ %70. Fonksiyon başına McCabe ≤ 10. bandit'te yüksek önemli bulgu 0. Her PR'da PR'ı açan dışında en az 1 onay. CI yeşil olmadan birleştirme yok. Ayrıntı: [kalite kapıları](docs/v2/faz2/kalite-kapilari.md).

## 📂 Depo düzeni

v2'nin başlıca klasörleri ve dosyaları:

```text
servisflow/
├── src/servisflow/
│   ├── api/                 # FastAPI uç noktaları, hata gövdesi, CSRF, güvenlik başlıkları
│   ├── services/            # İş kuralları; web çatısını içe aktarmaz
│   ├── repository/          # SQLAlchemy modelleri, kod değerleri, veritabanı bağlantısı
│   ├── main.py              # Bileşim kökü: ayarları ortamdan okur, katmanları bağlar
│   ├── create_manager.py    # İlk yönetici hesabını açar
│   ├── demo_data.py         # Boş veritabanına sentetik demo verisi yükler
│   └── openapi.py           # OpenAPI belgesini dosyaya yazar (ön yüzün API türleri için)
├── frontend/
│   ├── src/
│   │   ├── components/      # Tasarım sistemi bileşenleri (Button, TextField …)
│   │   ├── pages/staff/     # Personel ekranları
│   │   ├── styles/          # Tasarım token'ları (tokens.css) ve genel stil
│   │   └── api/             # API istemcisi ve OpenAPI'den üretilen türler
│   └── driver/              # Doğrulama sürücüsü (npm run driver)
├── tests/                   # pytest testleri
│   └── architecture/        # Mimari testler: durum yazımı, yetki, şema
├── tools/                   # check_docs, check_forbidden_api, run_ci, prove_rules
├── docs/
│   ├── v2/                  # v2 belgeleri: faz belgeleri, UX süreci, özellik haritası
│   └── Faz1_Raporu.md …     # v1 faz raporları ve sunum notları
├── pyproject.toml           # Paket, pytest, coverage, black ve import-linter ayarları
├── .flake8                  # flake8 ayarları
├── requirements.txt, requirements-dev.txt
└── .github/workflows/ci.yml # CI: arka-uc ve on-yuz işleri
```

## 🚀 Kurulum

Gerekenler: Python 3.11 ya da üstü, Node.js 24 ve Git. CI, Python 3.11 ve Node.js 24 kullanır. v2'nin kodu `v2` dalındadır; `main` dalı v1'in son hâlidir.

1. Depoyu klonla ve `v2` dalına geç:

   ```bash
   git clone https://github.com/servisflow/servisflow.git
   cd servisflow
   git switch v2
   ```

2. Arka ucun bağımlılıklarını kur:

   ```bash
   python -m venv .venv
   source .venv/bin/activate            # Windows: .venv\Scripts\activate
   pip install -r requirements.txt -r requirements-dev.txt
   pip install -e .
   ```

3. Ön yüzü derle. `npm run build` derlemeyi `frontend/dist` klasörüne yazar. FastAPI bu klasörü sunar.

   ```bash
   cd frontend
   npm ci
   npm run build
   cd ..
   ```

4. Hesap aç. Aşağıdaki 2 betik yalnız personeli olmayan veritabanına yazar. Bu yüzden ikisinden yalnız birini çalıştır. Veritabanı dosyası yoksa betik onu kurar.

   - Gerçek kullanım için ilk yönetici hesabını aç. Parola terminalde 2 kez sorulur ve ekranda görünmez. Parola 8–128, kullanıcı adı 3–50 karakterdir.

     ```bash
     python -m servisflow.create_manager --full-name "Ad Soyad" --username kullanici_adi
     ```

   - Deneme için sentetik demo verisini yükle. Betik servis ayarlarını, 4 personeli, 2 müşteriyi ve 2 aracı yazar. Kullanıcı adlarını ve ortak parolayı ekrana yazar.

     ```bash
     python -m servisflow.demo_data
     ```

5. Uygulamayı başlat:

   ```bash
   uvicorn servisflow.main:create_app --factory
   ```

6. Tarayıcıda http://127.0.0.1:8000 adresini aç. Oturum yoksa giriş ekranı açılır.

   > **Uyarı:** Aynı kullanıcı adıyla 3 kez üst üste hatalı parola girme. 3. hatadan sonra giriş CAPTCHA ister. CAPTCHA ekranı UC-01 ile gelir; iskelette o kullanıcı adıyla giriş artık açılmaz. Bu olursa yeni bir veritabanı dosyasıyla başla.

`frontend/dist/index.html` yoksa uygulama yalnız API'yi sunar. O durumda diğer adresler 404 döner.

Bu adımlar uygulamayı yerel makinede çalıştırır. Yayın ortamı Faz 4 kararıdır ([mimari ve kararlar](docs/v2/faz3/mimari-ve-kararlar.md#3-yeni-kararlar), ADR-017).

### Ortam değişkenleri

| Değişken | Varsayılan | Ne belirler |
| :--- | :--- | :--- |
| `SERVISFLOW_DB_URL` | Depo kökündeki `servisflow.db` (SQLite) | Veritabanı adresi, SQLAlchemy biçiminde. Örnek: `sqlite:///servisflow-v2.db` |
| `SERVISFLOW_FRONTEND_DIST` | `frontend/dist` (depo kökünde) | FastAPI'nin sunduğu ön yüz derlemesinin klasörü |
| `SERVISFLOW_LINK_KEY_FILE` | `servisflow-link.key` (depo kökünde; yoksa ilk açılışta oluşur) | Müşteri linki anahtarlarını türeten gizli anahtarın dosyası (ADR-011). Veritabanının dışında tutulur ve commit edilmez; silinirse danışmanın sonraki "Onay iste"si linki yeniler |

`create_manager`, `demo_data` ve `uvicorn` aynı `SERVISFLOW_DB_URL` değerini okur. Değişkeni bu komutlardan önce aynı terminalde ayarla:

```bash
export SERVISFLOW_DB_URL=sqlite:///servisflow-v2.db       # bash
$env:SERVISFLOW_DB_URL = "sqlite:///servisflow-v2.db"    # PowerShell
```

`sqlite:///` sonrasındaki göreli yol, komutu çalıştırdığın klasöre göredir.

> **v1 veritabanı notu:** v1 de depo kökündeki `servisflow.db` dosyasını kullanır. Bu dosya v1'den kaldıysa v2 onu açmaz. Uygulama ve betikler "Bu veritabanı dosyası ServisFlow v2 şemasına uymuyor" hatasıyla durur ve dosyaya dokunmaz. `SERVISFLOW_DB_URL`'i yeni bir dosyaya yönlendir ya da eski dosyayı başka bir klasöre taşı. v2 şemasının sürümü değişince de aynı hata gelir, çünkü göç aracı yoktur (ADR-014). O durumda da yeni bir veritabanı dosyası kullan.

### Windows notları

- `pip install -e .` *WinError 145 (The directory is not empty)* ile durursa sorun koddan değil, geçici klasörü kilitleyen antivirüsten kaynaklanır. `python -m pip install --upgrade pip setuptools` komutundan sonra kurulumu tekrarla. Geçici çözüm olarak `$env:PYTHONPATH = "src"` ile paketi kurmadan depo kökünden çalıştır.
- `black`'in derlenmiş paketi uzun dosya yollarında kurulamayabilir. Bu durumda paketi kaynaktan kur: `pip install --no-binary black black==26.10.1`.

### Geliştirme modu

Ön yüzü değiştirirken Vite geliştirme sunucusunu kullan. Vite, `/api` isteklerini http://127.0.0.1:8000 adresindeki FastAPI'ye yönlendirir. Böylece geliştirmede de tek köken vardır (ADR-017).

1. Birinci terminalde API'yi başlat:

   ```bash
   uvicorn servisflow.main:create_app --factory
   ```

2. İkinci terminalde Vite'ı başlat:

   ```bash
   cd frontend
   npm run dev
   ```

3. Vite'ın yazdığı adresi aç. Varsayılan adres http://localhost:5173'tür.

API'deki bir istek ya da yanıt şeması değişince ön yüzün API türlerini (`frontend/src/api/schema.d.ts`) yeniden üret. `openapi.json` geçici bir dosyadır; onu commit etme.

```bash
python -m servisflow.openapi openapi.json
cd frontend
npm run gen:api -- ../openapi.json
```

### Kalite kapıları ve doğrulama

[`tools/run_ci.py`](tools/run_ci.py), [`.github/workflows/ci.yml`](.github/workflows/ci.yml) dosyasındaki her adımı aynı sırayla yerelde çalıştırır:

```bash
python tools/run_ci.py                  # arka-uc ve on-yuz işlerinin her adımı
python tools/run_ci.py --job arka-uc    # yalnız arka uç işi
python tools/run_ci.py --job on-yuz     # yalnız ön yüz işi
```

Her push ve pull request'te aynı adımları GitHub Actions çalıştırır. Adımlar ve eşikler [kalite kapılarının](docs/v2/faz2/kalite-kapilari.md) 2. bölümündedir.

[`tools/prove_rules.py`](tools/prove_rules.py), [doğrulama çerçevesinin](docs/v2/faz2/dogrulama-cercevesi.md) 3.2. bölümündeki her sert kuralın bilerek bozulmuş bir örnekte kaldığını gösterir:

```bash
python tools/prove_rules.py
```

Doğrulama sürücüsü uygulamayı kullanıcı gibi kullanır ve kanıt toplar. Komutlar ve özellik dosyaları [özellik haritasındadır](docs/v2/ozellik-haritasi/README.md).

```bash
cd frontend
npm run driver -- <komut>
```

📄 Faz 1 raporu: [`docs/Faz1_Raporu.md`](docs/Faz1_Raporu.md) · Faz 2 raporu: [`docs/Faz2_Raporu.md`](docs/Faz2_Raporu.md) · Faz 3 raporu: [`docs/Faz3_Raporu.md`](docs/Faz3_Raporu.md) · Faz 4 raporu: [`docs/Faz4_Raporu.md`](docs/Faz4_Raporu.md) · Final rapor (taslak): [`docs/Faz5_Final_Raporu.md`](docs/Faz5_Final_Raporu.md)

## 🗓️ Ders fazları

| Faz | Teslim | Beklenen çıktı |
| :--- | :--- | :--- |
| **1** | Hafta 4 | Ekip, kapsam, teknoloji, ortamlar, süreç, 7 use case, gereksinimler |
| **2** | Hafta 7 | Faz 1 review, test planı, kalite kapıları, risk değerlendirmesi |
| **3** | Hafta 9 | Mimari ve teknik kararlar, kodlama, code review |
| **4** | Hafta 12 | Kara/beyaz kutu, kullanıcı testleri, McCabe, deployment |
| **5** | Hafta 14 | En fazla 20 sayfalık final raporu, DIR, kaynakça ve demo |

## 🤖 DIR ve kaynaklar

- v0.3 (22.10.2026): README ve Faz 1 raporu **ChatGPT** yardımıyla taslak olarak hazırlandı.
- v0.4 (24.10.2026): Ekip kararıyla kapsam daraltıldı (stok, parça satırları, çoklu rol ve audit log çıkarıldı); belgeler **Claude (Anthropic)** yardımıyla yeniden düzenlendi.

İnsan değerlendirmesi ve DIR skorlaması ekipçe yapılacaktır; gerçekleşmemiş testler veya incelemeler yapılmış gibi gösterilmez.

> Demo ve testlerde sentetik müşteri ve plaka verileri kullanılır; gerçek müşteri verileri sisteme girilmez.
