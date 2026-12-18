# ServisFlow v2 belgeleri

Bu klasör ServisFlow v2'nin belge setidir ve iki bölümden oluşur:

- **Faz belgeleri** (`faz1/` …): dersin her fazında istenen çıktılar. Proje raporu bunları özetler ve bunlara bağlantı verir.
- **UX süreci belgeleri** (`02-tanimlama/` … `06-tasarim-sistemi/`): FigJam süreç board'undaki çalışmanın metin hâli. Faz belgeleri bunlara dayanır.

v2'deki UC, FR, BR ve NFR numaraları v1 raporlarındakilerden bağımsızdır. Diyagramlar Mermaid ile yazıldığı için GitHub'da doğrudan çizilir ve değişiklikleri satır satır izlenebilir.

- Süreç board'u (FigJam): https://www.figma.com/board/spNyr7Pdxc1nDNZjVLXZo7
- Tasarım dosyası (Figma): https://www.figma.com/design/kZ6F2vbq4dkTqJMqDK90CM
- Tasarım sistemi kütüphanesi (Figma): https://www.figma.com/design/BdpNT5gP7u1E4O9a1sg0qn

Board'daki aşamalar soldan sağa, yukarıdan aşağıya okunur: Keşif → Tanımlama → Yapı → Tasarım → Doğrulama → Tasarım sistemi.

## Faz belgeleri

| Faz | Belge | İçerik | Durum |
|---|---|---|---|
| Faz 1 | [gereksinimler.md](faz1/gereksinimler.md) | Problem ve senaryo, kapsam kararları (K1 – K9), roller ve yetkiler, iş kuralları ve karar tabloları (KT-1 – KT-5, KT-5a), FR, NFR, veri kapsamı, terimler | v0.11 taslak |
| Faz 1 | [use-case-ler.md](faz1/use-case-ler.md) | 14 use case ve diyagram | v0.6 taslak |
| Faz 1 | [izlenebilirlik.md](faz1/izlenebilirlik.md) | Hikâye → UC → FR → BR → NFR → ekran → özellik dosyası, karar tablosu ve değişmez | v0.5 |
| Faz 1 | [ekip-ve-roller.md](faz1/ekip-ve-roller.md) | Ekip, roller, v1'den devam eden use case sahipliği, katkı ilkeleri | v0.2 taslak |
| Faz 1 | [surec-ve-araclar.md](faz1/surec-ve-araclar.md) | Teknoloji yığını, kalite araçları, mimari ön kabul, süreç, kalite kapıları, bitti tanımı, ortam, plan | v0.4 taslak |
| Faz 2 | [faz1-incelemesi.md](faz2/faz1-incelemesi.md) | Faz 1'in gözden geçirilmesi: yöntem, otomatik denetimler, açık noktalar, bulgu kaydı | v0.1 · inceleme yapılmadı |
| Faz 2 | [kalite-kapilari.md](faz2/kalite-kapilari.md) | Beş kalite kapısı, CI kontrolleri (arka uç ve ön yüz), yargı maddelerinden oluşan kontrol listeleri, dal koruma | v0.5 taslak |
| Faz 2 | [test-plani.md](faz2/test-plani.md) | Kapsam, seviyeler, teknikler, ortam, giriş ve çıkış kriterleri, hata yönetimi, sorumluluklar, metrikler | v0.5 taslak |
| Faz 2 | [dogrulama-cercevesi.md](faz2/dogrulama-cercevesi.md) | Lauren Tan'ın yaklaşımına dayanan doğrulama çerçevesi: katmanlar, kural tablosu, test yazma ve kanıt kuralları, özellik haritası, biçimsel doğrulama hedefi, kararlar | v0.19 taslak |
| Faz 2 | [guvenlik-risk.md](faz2/guvenlik-risk.md) | Veri akışı ve güven sınırları, 32 tehdit ve doğrulama katmanları, risk matrisi, kalan riskler, proje riskleri | v0.6 taslak |
| Faz 3 | [faz2-incelemesi.md](faz3/faz2-incelemesi.md) | Faz 2'nin gözden geçirilmesi: yöntem, otomatik denetim, açık noktalar, bulgu kaydı | v0.3 · inceleme yapılmadı |
| Faz 3 | [mimari-ve-kararlar.md](faz3/mimari-ve-kararlar.md) | Mimari seçenekler (FastAPI + React seçildi), v1 kararlarının güncellemeleri, ADR-009 – ADR-022, kodlama planı | v0.13 taslak |
| Faz 3 | [veri-semasi.md](faz3/veri-semasi.md) | MVP'nin fiziksel şeması: genel bakış diyagramı ve kısıtların dayanakları; şemanın kaynağı kod | v0.20 taslak |
| Faz 3 | [servis-arayuzleri.md](faz3/servis-arayuzleri.md) | Servis fonksiyonları, API yolları ve ön yüz modülleri | v0.28 taslak |
| Faz 3 | [kod-inceleme-kayitlari.md](faz3/kod-inceleme-kayitlari.md) | KR-NN kayıt kuralları ve tablosu | v0.4 · 6 kayıt |
| Faz 4 | [yayin-test-raporu.md](faz4/yayin-test-raporu.md) | Oracle Cloud yayın ortamı, pre-production ve production testleri, bulgular, KK-5 durumu, bilinen kısıtlar | v0.1 taslak |

Henüz yazılmayanlar: Faz 4'ün diğer belgeleri ve Faz 5 belgeleri.

## Özellik haritası

Harita, çalışan uygulamayı sürücüyle doğrulamanın kaynağıdır ([doğrulama çerçevesi](faz2/dogrulama-cercevesi.md), Bölüm 3.6, karar A1). Sürücünün kodu `frontend/driver/` klasöründedir. Her use case PR'ı kendi özellik dosyasını ekler.

| Belge | İçerik | Durum |
|---|---|---|
| [README.md](ozellik-haritasi/README.md) | 14 özellik dosyasının dizini, ön koşullar, sürme kuralları ve sürücü komutları, kanıt kuralları, özellik dosyası sözleşmesi | v0.27 taslak |
| [giris-ve-personel.md](ozellik-haritasi/giris-ve-personel.md) | UC-01: giriş, CAPTCHA, çıkış, parola değişikliği, servis ayarları ve personel yönetimi; erişilemeyen yollar | v0.9 taslak |
| [arac-bulma-ve-kayit.md](ozellik-haritasi/arac-bulma-ve-kayit.md) | UC-02: genel arama, boş sonuç, sınırda kesilen sonuç, hızlı kayıt ve ardından kabul formu, tireli plaka, alan hataları, aynı plaka, araç kartı ve sonraki bakım, danışman ve teknisyen hesabı; erişilemeyen yollar | v0.9 taslak |
| [arac-kabulu.md](ozellik-haritasi/arac-kabulu.md) | UC-03: kayıttan ve karttan kabul, eksik açı, fotoğraf olmayan dosya, beyan, kabul ve iş emri sayfası, açık iş emri, teknisyen; erişilemeyen yollar | v0.5 taslak |
| [is-emri-ve-pano.md](ozellik-haritasi/is-emri-ve-pano.md) | UC-04: atölye panosu ve gecikme, atama ve plan, kalemler ve tutarlar, önerilen kalemi düzenleme ve silme, durum değiştirme, iptal, geçmiş, bulgular, teknisyenin yönlendirilmesi, teslim bağlantısı; erişilemeyen yollar | v0.9 taslak |
| [teknisyen-isler-ve-bulgu.md](ozellik-haritasi/teknisyen-isler-ve-bulgu.md) | UC-05: İşlerim, iş detayı, bulgu ve KT-2, fiyatsız kalem önerisi, teknisyenin geçişleri, başka teknisyenin işi; erişilemeyen yollar | v0.5 taslak |
| [ek-is-onayi.md](ozellik-haritasi/ek-is-onayi.md) | UC-06: Onay iste ve hazır mesaj, müşteri onay sayfası, kalem kararları, imza, Kararınız alındı, telefonla karar, geçersiz, iptal ve teslim edilmiş link; erişilemeyen yollar | v0.4 taslak |
| [teslim-ve-kapanis.md](ozellik-haritasi/teslim-ve-kapanis.md) | UC-07: Teslim et, kapanış kontrolü (KT-3), çıkış km ve sonraki bakım, teslim alan imzası, kapanış, servis fişi, araç kartında ertelenen işler, teslimden sonra link, fatura kartı; erişilemeyen yollar | v0.5 taslak |
| [listeler-ve-musteri-karti.md](ozellik-haritasi/listeler-ve-musteri-karti.md) | UC-11: iş emri, araç ve müşteri listeleri, süzgeçler, sayfalama, müşteri kartı ve izinler; erişilemeyen yollar | v0.1 taslak |
| [musteri-durum-sayfasi.md](ozellik-haritasi/musteri-durum-sayfasi.md) | UC-13: Durum linki, durum sayfası, teslim özeti ve fatura bağlantısı, linkin 30 günü; erişilemeyen yollar | v0.2 taslak |
| [fatura.md](ozellik-haritasi/fatura.md) | UC-09: fatura kartı, alıcı ve TCKN/VKN denetimi, taslak, test modunda gönderim, Hata ve düzeltme, Faturalar listesi ve detayı, PDF ve UBL-TR, müşteri linkinde fatura; erişilemeyen yollar | v0.1 taslak |
| [randevular.md](ozellik-haritasi/randevular.md) | UC-08: gün ve hafta görünümü, yeni randevu, aynı gün ikinci randevu, Gelmedi, Geldi · Kabul başlat, açık iş emri, hazır mesaj; erişilemeyen yollar | v0.1 taslak |
| [raporlar.md](ozellik-haritasi/raporlar.md) | UC-10: dönem seçimi, sayı kartları, günlük ciro, teknisyen yükü, geciken işler, açık bakiyeler, boş ve hata durumu, telefon genişliği, rol; erişilemeyen yollar | v0.1 taslak |
| [paketler-ve-kontrol-maddeleri.md](ozellik-haritasi/paketler-ve-kontrol-maddeleri.md) | UC-12: Ayarlar sekmesi, paket ekleme ve düzenleme, pasifleştirme, kontrol maddeleri ve hazır notlar, iş emrine paket ekleme, bulguda madde ve hazır not; erişilemeyen yollar | v0.1 taslak |
| [cevrimdisi-calisma.md](ozellik-haritasi/cevrimdisi-calisma.md) | UC-14: iş sayacı, yapıldı, çevrimdışı bandı ve kuyruk, bekleyen ve reddedilen öğeler, Telefondan sil, çevrimdışı yeniden açma; erişilemeyen yollar | v0.1 taslak |

## UX süreci belgeleri

| Aşama | Belge | İçerik | Board'daki kaynak | Ders fazı |
|---|---|---|---|---|
| 2. Tanımlama | [personalar.md](02-tanimlama/personalar.md) | 4 proto-persona | 2. Tanımlama (21:1230) | Faz 1 · gereksinim |
| 2. Tanımlama | [yolculuk-haritasi.md](02-tanimlama/yolculuk-haritasi.md) | Araç sahibinin 7 aşamalı yolculuğu | 2. Tanımlama (21:1230) | Faz 1 · gereksinim |
| 2. Tanımlama | [problem-ve-deger.md](02-tanimlama/problem-ve-deger.md) | Problem, değer önerisi, "Nasıl sağlarız?", başarı ölçütleri | 2. Tanımlama (21:1230) | Faz 1 · kapsam |
| 2. Tanımlama | [kullanici-hikayeleri.md](02-tanimlama/kullanici-hikayeleri.md) | MoSCoW önceliklendirmeli MVP hikâyeleri | 2. Tanımlama (21:1230) | Faz 1 · gereksinim |
| 3. Yapı | [veri-modeli.md](03-yapi/veri-modeli.md) | 30 varlıklı ERD ve üç revizyon | Veri modeli + Revizyon 1 ve 2 notları | Faz 1 · gereksinim, Faz 3 · tasarım |
| 3. Yapı | [is-emri-durumlari.md](03-yapi/is-emri-durumlari.md) | İş emri durum diyagramı | İş Emri Durumları (19:1209) | Faz 3 · tasarım |
| 3. Yapı | [ana-akis.md](03-yapi/ana-akis.md) | Araç kabulden teslime kulvarlı akış | Ana Akış (19:1210) | Faz 1 · gereksinim |
| 3. Yapı | [ekran-envanteri.md](03-yapi/ekran-envanteri.md) | 3 yüzey, 25 ekran, hikâye ve Figma ekranı eşlemesi | 3. Yapı devam (21:1251) | Faz 3 · tasarım |
| 3. Yapı | [site-haritasi.md](03-yapi/site-haritasi.md) | Yüzeyler ve ekranlar arası geçişler | 3. Yapı devam (21:1251) | Faz 3 · tasarım |
| 3. Yapı | [ek-akislar.md](03-yapi/ek-akislar.md) | Müşteri onayı, randevu, yeni servis kaydı akışları | 3. Yapı devam (21:1251) | Faz 1 · gereksinim |
| 4. Tasarım | [tasarim-ozeti.md](04-tasarim/tasarim-ozeti.md) | Tasarım sistemi özeti, prototip akışları, kararlar, 22 ekran | 4. Tasarım (37:2835) | Faz 3 · tasarım |
| 5. Doğrulama | [sezgisel-degerlendirme.md](05-dogrulama/sezgisel-degerlendirme.md) | Nielsen ilkelerine göre 13 bulgu ve v0.1'deki karşılıkları | 5. Doğrulama (39:2835) | Faz 2 · inceleme |
| 5. Doğrulama | [erisilebilirlik-denetimi.md](05-dogrulama/erisilebilirlik-denetimi.md) | WCAG 2.2 kontrolleri | 5. Doğrulama (39:2835) | Faz 2 · inceleme |
| 5. Doğrulama | [bilissel-gozden-gecirme.md](05-dogrulama/bilissel-gozden-gecirme.md) | Persona görevleriyle gözden geçirme | 5. Doğrulama (39:2835) | Faz 2 · inceleme |
| 5. Doğrulama | [kullanilabilirlik-testi-plani.md](05-dogrulama/kullanilabilirlik-testi-plani.md) | Amaç, katılımcı, görev, ölçüt ve sonuç şablonu | 5. Doğrulama (39:2835) | Faz 2 · test planı, Faz 4 · kullanıcı testi |
| Tasarım sistemi | [envanter-ve-kapsam.md](06-tasarim-sistemi/envanter-ve-kapsam.md) | Arayüz envanteri, v0.1 kapsamı, v0.2'de kapanacak boşluklar, isimlendirme, ad eşlemesi, durum değerleri | Tasarım sistemi · Aşama 0 (40:3275) | Faz 3 · tasarım |

## Notlar

- Görüşme yapılamadığı için personalar proto-persona'dır; gerçek kullanıcı testi henüz yapılmadı.
- Keşif aşamasının rakip analizi ve rakip ekran örnekleri telif nedeniyle depoya eklenmedi.
- İsim, plaka ve tutarlar örnek veridir.
- İş emri ve ek iş onayının TLA+ modeli ve statechart'ı teslim edilen ürünün parçası değildir; depo dışında, ekibin teslim klasöründe durur. Değişmezlerini (D1 – D6) depodaki testler zorlar ([doğrulama çerçevesi](faz2/dogrulama-cercevesi.md), Bölüm 3.7).
