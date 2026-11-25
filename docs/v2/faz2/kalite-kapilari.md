# Faz 2 · Kalite kapıları

> **Durum:** v0.1 taslak · 25.11.2026 · ekip incelemesi bekliyor

Kalite kapısı, bir çıktının sonraki aşamaya geçmesi için sağlaması gereken ölçülebilir koşullar kümesidir. v1'de dört kapı vardı (gereksinim, PR, test, devreye alma); v2'de ekranların koda geçmeden önce denetlendiği bir **tasarım kapısı** eklendi. Kapıların bir kısmını CI otomatik denetler; kalanını kontrol listesiyle bir ekip üyesi denetler. Kapıyı açan kişi, çıktıyı üretenden farklıdır.

## 1. Kapılar

| Kapı | Ne zaman | Geçiş koşulları | Denetim | Kapıyı açan (öneri) |
|---|---|---|---|---|
| **KK-1 Belge kapısı** | Her faz kapanmadan önce | Önceki fazın inceleme kaydı yazıldı · Yüksek önemli bulgular kapandı · her Must hikâyesi bir use case'e, FR'ye ve test senaryosuna bağlı · belgelerin durum satırı ve değişiklik geçmişi güncel · açık soruların her birinin sahibi var | İnceleme toplantısı, Bölüm 3.1 kontrol listesi, izlenebilirlik matrisi | Üye 7 ve ilgili belge sahibi |
| **KK-2 Tasarım kapısı** | Bir ekran koda geçmeden önce | Bölüm 3.2 kontrol listesinin tamamı | Figma ekranı ve kontrol listesi | Üye 4 ve use case sahibi |
| **KK-3 Birleştirme (PR) kapısı** | Her PR, `v2`'ye ya da `main`'e birleşmeden önce | CI'daki 7 kontrolün tamamı geçer (Bölüm 2) · PR'ı açan dışında bir ekip üyesinin onayı · ilgili issue bağlı · inceleme bulguları KR-NN olarak kayıtlı | GitHub Actions, dal koruma kuralı, Bölüm 3.3 kontrol listesi | PR'ı açan dışındaki üye |
| **KK-4 Test tamamlama kapısı** | Faz 4 sonu | Test planındaki tüm TC'ler koşuldu · Kritik ve Yüksek açık hata 0 · kullanılabilirlik testi eşikleri ölçüldü, karşılanmayan eşik için iyileştirme kararı yazılı · McCabe raporu modül bazında yorumlandı | Test sonuç tablosu, GitHub issue'ları, radon raporu | Üye 7 |
| **KK-5 Yayın kapısı** | `v2` → `main` sürüm PR'ından ve bulut yayınından önce | KK-4 geçildi · `v2`'de CI yeşil · temiz bir makinede README'deki kurulum denendi · depoda gizli bilgi yok · bulut yayını yapıldı ve bilinen kısıtlar (geçici disk) yazıldı · demo verisi sentetik | Kurulum denemesi, GitHub secret scanning, yayın kaydı | Üye 5 ve Üye 7 |

## 2. KK-3'ün otomatik kontrolleri (CI)

`.github/workflows/ci.yml`, `main` ve `v2` dallarına her push'ta ve PR'da çalışır.

| Sıra | Kontrol | Araç | Eşik | Bağlı gereksinim |
|:---:|---|---|---|---|
| 1 | Biçim | black | Fark 0 | NFR-01 |
| 2 | Stil ve statik hata | flake8 | Uyarı 0 | NFR-01 |
| 3 | Kod güvenliği | bandit | Yüksek önemli bulgu 0 | NFR-03 |
| 4 | Bağımlılık güvenliği | pip-audit | Bilinen açığı olan bağımlılık 0 | NFR-03 |
| 5 | Karmaşıklık | radon ve xenon | Fonksiyon başına McCabe ≤ 10 | NFR-01 |
| 6 | Testler | pytest | Başarısız test 0 | Tüm FR |
| 7 | Kapsama | pytest-cov | `ui` hariç satır ve dal kapsaması ≥ %80 | NFR-02 |

Kontrollerden biri başarısızsa PR birleştirilemez. Bir eşik yalnız ekip kararıyla ve gerekçesi PR'a yazılarak geçici olarak düşürülebilir.

## 3. Kontrol listeleri

### 3.1. Belge kapısı (KK-1)

- Belge, dersin o faz için istediği maddeyi karşılıyor mu?
- Her gereksinim tek anlamlı, doğrulanabilir, tutarlı, eksiksiz ve izlenebilir mi (ISO/IEC/IEEE 29148)?
- Atıf yapılan her kod (UC, FR, BR, NFR, TC) tanımlı mı; bağlantılar çalışıyor mu?
- Gerçekleşmemiş bir test, inceleme ya da ölçüm yapılmış gibi yazılmış mı?
- Öneri durumundaki kararlar açıkça "öneri" olarak işaretli mi?
- Belgede öğrenci numarası, gerçek müşteri verisi ya da rakip ekran görüntüsü var mı?

### 3.2. Tasarım kapısı (KK-2)

- Ekran, Figma'da ServisFlow DS bileşenleriyle kurulmuş ve bağlı olduğu use case ile FR belli mi?
- Durum, onay ve bulgu adları gereksinimlerle aynı mı (ör. "Teslime hazır", "Şimdilik değil")?
- Boş, hata ve yükleniyor hâlleri tasarlanmış mı?
- Renk hiçbir yerde tek bilgi kaynağı değil mi; durum, bulgu ve gecikme metinle de yazıyor mu?
- Metin kontrastı ≥ 4,5:1, arayüz bileşenleri ≥ 3:1 mi?
- Teknisyen ve müşteri ekranları 360 px genişlikte yatay kaydırmasız mı?
- İçerik kuralları uygulanmış mı: tutar `4.680,00 TL`, tarih `24.11.2026 14:30`, plaka `34 ABC 123` biçiminde?
- Streamlit uygulamasında renkler tema ayarından (`.streamlit/config.toml`) geliyor mu, ekranda sabit renk yazılmış mı?

### 3.3. Kod incelemesi (KK-3)

İnceleyen, onay vermeden önce şunlara bakar:

- Yeni iş kuralı için birim testi var mı; sınır değerler ve karar tablosundaki kurallar test edilmiş mi?
- **Yetki:** Servis fonksiyonu rolü ve kaydın sahipliğini kendisi denetliyor mu (ekranda gizlemek yetmez)?
- **Durum geçişi:** İzin tablosuna göre ve tek koşullu güncellemeyle mi yapılıyor; geçişin zamanı ve yapanı kaydediliyor mu?
- **Onay ve kapanış:** Tek veritabanı işleminde mi; ikinci istek etkisiz mi; onay tutarı anlık kopya mı?
- **Müşteri linki:** Anahtar `secrets` ile mi üretiliyor; geçersiz anahtarın yanıtı her durumda aynı mı?
- **Para:** Tamsayı kuruş mu; `float` yok mu; yuvarlama BR-03'e uygun mu?
- **Zaman:** Saat dışarıdan mı alınıyor (`datetime.now()` yok); UTC mi saklanıyor?
- **Veritabanı:** Yalnız ORM ya da parametreli sorgu mu; metin birleştirmeyle SQL var mı?
- **Kişisel veri:** TCKN veya VKN tutuluyor mu; günlüklere kişisel veri yazılıyor mu?
- **Fotoğraf:** Tür içerikten mi denetleniyor; boyut sınırı var mı; konum bilgisi siliniyor mu?
- **Hata:** Kullanıcıya yalnız genel mesaj mı gidiyor?
- YZ kullanımı, YZ kullanım belgesine işlenmiş mi?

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
