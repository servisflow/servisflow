# Faz 2 · Test planı

> **Durum:** v0.5 taslak · 07.12.2026 · biçimsel modelde D6 eklendi (UC-06: onay isteğini geri çekme) · ekip incelemesi bekliyor
>
> Plan, ISO/IEC/IEEE 29119-3'ün test planı başlıklarını sadeleştirerek izler. Katmanlar, kurallar ve kanıt standardı [dogrulama-cercevesi.md](dogrulama-cercevesi.md)'dedir. Bu plan tek tek test senaryosu listelemez. Senaryolar testlerin kendisinde ve özellik haritasında yaşar. Gereksinim kodları [gereksinimler.md](../faz1/gereksinimler.md)'den, use case'ler [use-case-ler.md](../faz1/use-case-ler.md)'den gelir. Test sonuçları henüz yok.

## 1. Kapsam

| Test edilecek | Test edilmeyecek (gerekçe) |
|---|---|
| BR-01 – BR-27 iş kuralları ve KT-1 – KT-5 | React, FastAPI ve diğer üçüncü taraf kütüphanelerin kendisi |
| FR-01 – FR-32 ve UC-01 – UC-14 akışları | WhatsApp ve SMS gönderimi (sistem dışı, K2); WhatsApp düğmesinin açtığı adres ve metin test edilir |
| NFR-01 – NFR-17 ölçümleri | Yük testi (tek servis, birkaç eşzamanlı kullanıcı) |
| Fatura bağdaştırıcısı test modunda: UBL-TR şema doğrulaması, tür seçimi, durumlar | Gerçek e-Fatura ve e-Arşiv gönderimi ve entegratörün kendisi (sözleşme yok, K3) |
| Çevrimdışı kuyruk: sürücüde ağ kesilerek, tekrar gönderim ve red yolları (KT-5) | Tarayıcının uzun süre açılmayan sitenin verisini silmesi (tarayıcı davranışı, ADR-019) |
| Güvenlik önlemleri ([risk değerlendirmesi](guvenlik-risk.md)) | Sızma testi (ders kapsamı dışında; güvenlik kuralları ve statik taramayla sınırlı) |
| Kullanılabilirlik ve erişilebilirlik (NFR-09, NFR-10) | Geniş tarayıcı uyumluluğu (masaüstünde güncel Chrome; mobilde 360 px görünüm ve en az 1 gerçek telefon) |

Üretimde test tekniklerinin neden kapsam dışı olduğu [çerçevenin 3.10. bölümündedir](dogrulama-cercevesi.md#310-test-teknikleri-listesinden-seçim).

## 2. Test seviyeleri

| Seviye | Neyi sınar | Nasıl | Çerçevedeki katman | Ne zaman |
|---|---|---|---|---|
| **Birim** | `services` fonksiyonları: doğrulama, normalizasyon, tutar ve KDV, durum geçişleri, yetki · ön yüz bileşenleri | pytest, Hypothesis; `FixedClock` ve bellekte temiz SQLite · Vitest ve Testing Library | 2 | Faz 3, kodla aynı PR'da |
| **Entegrasyon** | `services` ve `repository` birlikte: tekillik kısıtları, koşullu güncellemeler, onay işlemi, fotoğraf saklama · API yolları: yetki, oturum, CSRF, hata yanıtları | pytest; FastAPI `TestClient` | 2 | Faz 3, kodla aynı PR'da |
| **Sistem** | Özellik haritasındaki akışlar; masaüstü ve 360 px; erişilebilirlik | Sürücü (Playwright tabanlı) ve axe-core. Doğrulayıcı her PR'da ilgili özellik dosyasını, faz sonunda haritanın tamamını sürer. | 3a | Faz 3 (PR'da), Faz 4 (tam tarama) |
| **Model denetimi** | İş emri durumları ve ek iş onayı: değişmez D1 – D6. Çevrimdışı kuyruk ile sunucu arasındaki yarış (ADR-019) | TLA+ modeli ve `statechart`; modeller depo dışında durur, değişmezlerini depodaki testler zorlar | 3b | UC-06 kodundan sonra; çevrimdışı modeli UC-14 kodundan önce; faz sonunda yeniden |
| **Kabul** | Gerçek kullanıcıya yakın kişilerin görevleri yardımsız tamamlaması | [Kullanılabilirlik testi planı](../05-dogrulama/kullanilabilirlik-testi-plani.md) (5 katılımcı, 5 görev) | 5 | Faz 4 |

## 3. Test teknikleri

Tekniklerle test girdileri seçilir. Girdileri parametre tablosu olarak yaz. Her satırı bir BR'ye bağla ([çerçeve, Bölüm 3.3](dogrulama-cercevesi.md#33-test-yazma-kuralları)).

| Teknik | Uygulandığı yer |
|---|---|
| **Denklik sınıfları** | Plaka, şasi, telefon, arama girdileri, KDV oranları, dosya türleri, link anahtarları |
| **Sınır değer analizi** | Birim fiyat ve miktar, km, plaka uzunluğu, gecikme anı, çıkış km |
| **Durum geçiş testi** | İş emri durumları (16 izinli geçiş), kalem onay durumları, kabul kilidi, randevu ve fatura durumları |
| **Karar tablosu** | [Gereksinimlerdeki](../faz1/gereksinimler.md) KT-1 (müşteri kararı), KT-2 (bulgu kaydı), KT-3 (kapanış), KT-4 (ödeme durumu), KT-5 (çevrimdışı öğe); rol ve yetki matrisi |
| **Özellik tabanlı test** | Tutar yuvarlama (BR-03), plaka normalizasyonu (BR-04), telefon (BR-06) |
| **Hata tahmini** | Çift gönderim, iki sekmeden aynı işlem, başka kullanıcının kaydına kimlikle erişim, enjeksiyon girdileri |
| **Keşif (fuzz)** | Faz sonunda keşif turu: doğrulayıcı uygulamayı plansız, gerçek kullanıcı gibi kullanır |
| **Beyaz kutu (dal kapsaması)** | `services` fonksiyonlarının tüm dalları; `pytest --cov` (satır ve dal) |

## 4. Test ortamı ve verisi

- **Ortam:** Python 3.11 ve Node.js 20+; sabit sürümlü `requirements.txt`, `requirements-dev.txt` ve `frontend/package-lock.json`. CI Ubuntu'da çalışır; ekip yerelde Windows ve macOS kullanır. Sürücü Playwright'ın Chromium'unu kullanır.
- **Sürücü:** Sürücü yalnız kendi başlattığı uygulama örneğini sürer. Sürmeden önce `doctor` denetimini çalıştır.
- **Veritabanı:** Her test bellekte temiz bir SQLite ile başlar. Sürücü her çalıştırmada boş bir veri klasörü ve sentetik tohum verisi kullanır.
- **Zaman:** Servisler saati dışarıdan alır. Testlerde `FixedClock` kullan (örnek: `2026-11-24 09:00 Europe/Istanbul`).
- **Veri:** Yalnız sentetik müşteri, plaka, telefon ve fotoğraf. NFR-11 için 10.000 araçlık sentetik veri üreten bir yardımcı yazılır; dış kütüphane eklenmez.
- **Fotoğraflar:** Testler küçük görüntüler üretir. NFR-12 için EXIF'ine sentetik GPS bilgisi yazılmış bir örnek dosya kullanılır.
- **Mobil:** Sürücü 360 px görünümde sürer. Ekip en az 1 gerçek telefonda ayrıca dener.

## 5. Giriş, çıkış ve askıya alma kriterleri

| Kriter | Tanım |
|---|---|
| **Giriş** | İlgili use case'in gereksinimleri belge kapısından (KK-1) geçti. İskelet PR'ı birleşti: CI, sürücü ve `doctor` çalışıyor. |
| **Çıkış** | Birim ve entegrasyon: tüm testler geçer; kapsama NFR-02 eşiklerini sağlar. Sistem: tam taramada her özellik PASS ya da gerekçesi yazılı "erişilemedi"; Kritik ve Yüksek açık hata 0. Model: D1 – D6 denetlendi; modelin bulduğu her hata yolu gerçek kodda testle yeniden üretildi. Kabul: kullanılabilirlik eşikleri ölçüldü; karşılanmayan eşik için iyileştirme kararı yazılı. |
| **Askıya alma** | CI ya da `doctor` çalışmıyorsa ya da Kritik bir hata bir akışı tamamen engelliyorsa testleri durdur. Hata düzelince kaldığın yerden devam et. |

## 6. Hata yönetimi

1. Her hata için 1 GitHub issue'su aç (`bug` etiketi). Issue'yu proje panosunda izle.
2. Issue'ya şunları yaz: yeniden üretme yolu (sürücü komutları ya da adımlar), beklenen, gerçekleşen, ilgili özellik dosyası, kanıt (yalnız sentetik veriyle).
3. Önem derecesini seç. **Kritik:** veri kaybı, yanlış tutar, yetkisiz erişim ya da kişisel veri sızıntısı. **Yüksek:** bir use case tamamlanamıyor. **Orta:** geçici çözümü olan hata. **Düşük:** görsel ya da metin hatası.
4. Keşif turu bulgusuna "yeni" ya da "önceden var" etiketini de ekle.
5. Düzeltme PR'ında önce kalan testi commit et. Düzeltmeyi sonraki commit'e koy. Ucuz bir test yolu yoksa en yakın gerçek denetimi PR'a yaz.
6. Düzeltmeden sonra yeniden üretme yolunu tekrar çalıştır.
7. Aynı hata sınıfı 2. kez görünürse [kural tablosuna](dogrulama-cercevesi.md#32-kural-tablosu) bir satır ekle.

## 7. Sorumluluklar (öneri)

| Kim | Sorumluluk |
|---|---|
| Her use case sahibi | Kendi use case'inin testleri ve özellik dosyası; kendi PR'ları için doğrulayıcı raporu ve kanıt |
| Üye 7 · QA ve test lideri | Test planı; tam tarama ve keşif turu sonuç raporu; KK-1 ve KK-4 |
| Üye 6 · beyaz kutu | Kapsama ve McCabe ölçümü ve yorumu; mutasyon testi denemesi |
| Üye 5 · DevSecOps | CI; güvenlik kuralları (bandit, `pip-audit`, `npm audit`, oturum ve CSRF testleri); KK-5 |
| UC-04 ve UC-06 sahipleri | TLA+ modeli ve `statechart` |
| Üye 4 · UX ve QA/QC | Kullanılabilirlik testi; erişilebilirlik kuralları (axe-core, 360 px) ve gerçek telefon denetimi; özellik haritasının kullanıcı gözünden doğruluğu; KK-2 |
| Bahçıvan (her hafta 1 üye) | Kural tablosu, teknik borç, kötü kalıba lint kuralı |

## 8. Ölçülecek metrikler

Test geçme oranı · satır ve dal kapsaması · mutasyon skoru (denenirse) · modül bazında ortalama ve en yüksek McCabe · tam taramada PASS, FAIL ve "erişilemedi" sayıları · önem derecesine ve "yeni / önceden var" etiketine göre bulunan ve kapanan hata sayısı · kural tablosundaki sert kural sayısı (faz faz) · kullanılabilirlik testi görev başarısı, süre ve SEQ ortalaması.

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 25.11.2026 | İlk taslak: kapsam, seviyeler, teknikler, 3 karar tablosu, 62 test senaryosu |
| v0.2 | 25.11.2026 | Arayüz yığını FastAPI + React oldu: test seviyeleri ve ortam (Vitest, FastAPI `TestClient`, Playwright), TC-05, TC-44 ve TC-54 güncellendi; oturum, CSRF ve XSS için TC-63 – TC-65 eklendi |
| v0.3 | 04.12.2026 | [Doğrulama çerçevesine](dogrulama-cercevesi.md) göre sadeleşti: 65 senaryoluk liste kaldırıldı; karar tabloları gereksinimlere (KT-1 – KT-3) taşındı; seviyeler çerçevenin katmanlarına bağlandı; model denetimi, özellik tabanlı test ve keşif turu eklendi; hata yönetimi ve sorumluluklar TC numarasız yeniden yazıldı |
| v0.4 | 06.12.2026 | Kapsam genişlemesine göre ([gereksinimler](../faz1/gereksinimler.md), K9): kapsam BR-01 – BR-27, FR-01 – FR-32, UC-01 – UC-14, NFR-01 – NFR-17 oldu; fatura bağdaştırıcısı ve çevrimdışı kuyruk satırları eklendi; karar tablosu tekniğine KT-4 ve KT-5 eklendi; model denetimi satırı çevrimdışı modeli ve modellerin depo dışında durduğunu yazar |
| v0.5 | 07.12.2026 | Biçimsel modele D6 eklendi (yazılan karar, karar verenin gördüğü fiyat içindir; UC-06'da onay isteğini geri çekme ile geldi): D1 – D5 anan satırlar D1 – D6 oldu |
