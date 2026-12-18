# ServisFlow — Araç Bazlı Servis İş Takibi ve Dönemsel Brüt İş Bedeli Raporlama

> **Durum:** v2 (FastAPI + React) Faz 4'e kadar tamamlandı; final rapor ve demo (Faz 5) hazırlanıyor. Varsayılan dal `v2`'dir; `main` dalı v1'in (Streamlit) son hâlidir.  
> **Ders:** Yazılım Kalite Standartları · **Ekip:** 7 kişi · **Son güncelleme:** 18.12.2026

**ServisFlow v2**, bağımsız bir oto servis için web tabanlı servis yönetim uygulamasıdır. Aracı plakayla bulup fotoğraflı, imzalı ve kilitli bir kabul belgesiyle teslim alır. Teknisyenin bulgularını renk ve fotoğrafla kaydeder. Ek işleri müşteriye bir linkle kalem kalem onaylatır. Randevuyu, tahsilatı, faturayı ve servis sahibinin raporlarını da tutar.

Kapsam, Figma tasarımındaki ekranlardır (K9). Ayrıntı: [gereksinimler](docs/v2/faz1/gereksinimler.md), [use case'ler](docs/v2/faz1/use-case-ler.md), [v2 belge dizini](docs/v2/README.md).

## 🔁 v1 ve v2

| | v1 (`main` dalı) | v2 (`v2` dalı, varsayılan) |
| :--- | :--- | :--- |
| Teknoloji | Python, Streamlit | FastAPI + React (TypeScript) |
| Kullanıcı | Tek kullanıcı (işletme sorumlusu) | 3 personel rolü (servis sahibi, danışman, teknisyen) ve giriş yapmadan linkle karar veren araç sahibi |
| Use case | 7 | 14 |
| Belgeler | [`docs/Faz1_Raporu.md`](docs/Faz1_Raporu.md) … [`docs/Faz5_Final_Raporu.md`](docs/Faz5_Final_Raporu.md) | [`docs/v2/`](docs/v2/README.md) |

v1'de doğrulanan kararlar v2'de korunur: tamsayı kuruş, UTC saklama ve İstanbul günü, plaka normalizasyonu, tek koşullu güncellemeyle idempotent işlemler, CAPTCHA'lı giriş ve genel hata mesajları.

## 🎯 Somut işleyiş

Örnek senaryo (veriler sentetiktir; tam hâli [gereksinimler](docs/v2/faz1/gereksinimler.md) Bölüm 1'de):

1. Danışman aracı plakayla bulur. Giriş km'sini, şikâyeti ve altı açı fotoğrafını kaydeder. Araç sahibi kabul beyanını imzalar; kabul belgesi kilitlenir ve iş emri **Açık** durumunda açılır.
2. Danışman teknisyeni atar; iş emri **Teşhis**'e geçer.
3. Teknisyen telefonundan renkli ve fotoğraflı bulgu girer, işçilik ve parça kalemi önerir. Telefon çevrimdışıyken de çalışır.
4. Danışman kalemleri fiyatlandırır (KDV dahil) ve "Onay iste" der. Sistem linki ve hazır mesajı üretir; iş emri **Onay bekliyor**'a geçer.
5. Araç sahibi linkten her kaleme ayrı karar verir ve imzalar. Onaylanan toplam kaydedilir; iş emri **İşlemde**'ye geçer.
6. İş bitince teslim kontrolü yapılır, araç sahibi teslimi imzalar ve servis fişi üretilir. Tahsilat girilir; fatura UBL-TR ve PDF olarak üretilip **test modunda** gönderilir.

## 📋 Use case'ler

| UC | Kullanım durumu | Odak kalite özelliği (ISO/IEC 25010) |
| :--- | :--- | :--- |
| **UC-01** | Giriş, servis ayarları ve personel | Güvenlik |
| **UC-02** | Araç bulma, hızlı kayıt ve araç kartı | Fonksiyonel doğruluk, performans |
| **UC-03** | Dijital araç kabulü | Bütünlük, kullanılabilirlik |
| **UC-04** | İş emri, kalemler ve atölye panosu | Fonksiyonel doğruluk, güvenilirlik |
| **UC-05** | Teknisyen: işlerim ve bulgu kaydı | Kullanılabilirlik, güvenlik |
| **UC-06** | Ek iş onayı | Güvenlik, güvenilirlik, kullanılabilirlik |
| **UC-07** | Teslim ve kapanış | Bütünlük, fonksiyonel doğruluk |
| **UC-08** | Randevu takvimi | Fonksiyonel doğruluk, kullanılabilirlik |
| **UC-09** | Tahsilat ve fatura | Fonksiyonel doğruluk, bütünlük, gizlilik |
| **UC-10** | Raporlar ve yönetici panosu | Fonksiyonel doğruluk |
| **UC-11** | Listeler ve müşteri kartı | Kullanılabilirlik, gizlilik |
| **UC-12** | Hazır paketler ve kontrol maddeleri | Fonksiyonel doğruluk |
| **UC-13** | Müşteri durum sayfası ve teslim özeti | Güvenlik, kullanılabilirlik |
| **UC-14** | Teknisyen: çevrimdışı çalışma | Güvenilirlik |

Her use case'in uygulamada nasıl doğrulandığı [özellik haritasındadır](docs/v2/ozellik-haritasi/README.md).

## 👥 Ekip

| Üye | İsim | Proje rolü |
| :--- | :--- | :--- |
| 1 | Ahmet Karavuş | Kimlik Doğrulama ve Güvenlik Geliştiricisi |
| 2 | Alperhan Karşı | İş Analisti / Gereksinim Mühendisi |
| 3 | Mehmet Kenan Dilberoğlu | Scrum Master / Backend |
| 4 | Ilgın Çutok | UI/UX / Dokümantasyon |
| 5 | Kerem Erden | Yazılım Mimarı / DevSecOps |
| 6 | Mehmet Ünsalan | Backend / Beyaz Kutu Testleri |
| 7 | Ahmet Selim Dostabakan | Ekip Lideri / QA ve Test Lideri |

v2 use case sahipliği ve katkı ilkeleri: [ekip ve roller](docs/v2/faz1/ekip-ve-roller.md). v1'de kimin neyi geliştirip incelediği: [Faz 3 Raporu](docs/Faz3_Raporu.md) 3.3 ve 3.4.

## 🔄 Veri modeli

Başlıca kayıtlar: müşteri, araç, randevu, araç kabulü ve fotoğraflar, iş emri ve kalemleri, bulgu, onay ve onay linki, imza, servis fişi, tahsilat, fatura, personel. Tutarlar **kuruş cinsinden tamsayı** saklanır; zaman damgaları UTC tutulur, gün sınırları İstanbul saatine göredir. Fiziksel şema: [veri şeması](docs/v2/faz3/veri-semasi.md).

## 🚫 Kapsam dışı (bilinçli olarak)

Mesaj gönderimi (WhatsApp ya da SMS API'si; sistem yalnız hazır metni üretir), gerçek e-Fatura/e-Arşiv gönderimi (yalnız test modu), fatura iptali ve iade, stok ve parça/araç katalogları, çok kiracılı kayıt, çoklu şube, mağazadan kurulan mobil uygulama (uygulama mobil web olarak çalışır). Tam liste: [gereksinimler](docs/v2/faz1/gereksinimler.md) Bölüm 2.3.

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

Gerekenler: Python 3.11 ya da üstü, Node.js 24 ve Git. CI, Python 3.11 ve Node.js 24 kullanır. Varsayılan dal `v2` olduğu için klonlayınca v2 gelir; `main` dalı v1'in son hâlidir.

1. Depoyu klonla:

   ```bash
   git clone https://github.com/servisflow/servisflow.git
   cd servisflow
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

   > **Not:** Aynı kullanıcı adıyla 3 kez üst üste hatalı parola girilirse giriş ekranı CAPTCHA sorar (FR-01, ADR-006).

`frontend/dist/index.html` yoksa uygulama yalnız API'yi sunar. O durumda diğer adresler 404 döner.

Bu adımlar uygulamayı yerel makinede çalıştırır. Bulut yayını aşağıdadır.

### Canlı demo

v2, Oracle Cloud'da yayında: <https://130-162-224-223.sslip.io>. Ayrıntılar ve yapılan testler: [yayın ve test raporu](docs/v2/faz4/yayin-test-raporu.md).

- Veriler sentetiktir. Demo hesaplarının parolası herkese açıktır; bu yüzden gerçek veri girme.
- Yayın tek makinede çalışır ve otomatik yedek alınmaz. Adres makinenin IP adresinden türer; makine değişirse adres de değişir.
- Yayın raporu taslaktır (v0.1) ve KK-5 yayın kapısının geçildiğini göstermez.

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

📄 v2 belgeleri: [`docs/v2/README.md`](docs/v2/README.md) (Faz 1–4 belgeleri ve durumları).  
📄 v1 raporları: [Faz 1](docs/Faz1_Raporu.md) · [Faz 2](docs/Faz2_Raporu.md) · [Faz 3](docs/Faz3_Raporu.md) · [Faz 4](docs/Faz4_Raporu.md) · [Final (taslak, v1)](docs/Faz5_Final_Raporu.md)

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

- v2: Geliştirme ve belgelerde YZ desteği kullanıldı. v2 için iş paketi bazında DIR beyanları henüz yazılmadı (eksik); final raporda ekip tarafından yazılacak.

İnsan değerlendirmesi ve DIR skorlaması ekipçe yapılacaktır; gerçekleşmemiş testler veya incelemeler yapılmış gibi gösterilmez.

> Demo ve testlerde sentetik müşteri ve plaka verileri kullanılır; gerçek müşteri verileri sisteme girilmez.
