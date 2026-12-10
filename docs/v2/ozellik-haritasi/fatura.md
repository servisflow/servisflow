# Fatura

> **Durum:** v0.1 taslak · 10.12.2026 · UC-09'un fatura kısmı: fatura kartı, alıcı, taslak, test modunda gönderim, Hata ve düzeltme, faturalar listesi ve detayı, PDF ve UBL-TR, müşteri linkinde fatura
>
> Danışman, teslim edilmiş iş emrinin teslim ekranında (S6) "Fatura" kartından faturayı oluşturur. Kart alıcının TCKN'sini ya da VKN'sini ister; müşterinin kayıtlı fatura kimliği varsa maskeli gösterir. Fatura servis fişinin onaylı kalemlerinden Taslak olarak oluşur; numara ve ETTN o anda atanır. "Gönder" faturayı test modundaki bağdaştırıcıya verir: Gönderildi (test) ya da Hata. Gönderilen fatura değişmez. Ekranlarda ve API yanıtlarında numara maskelidir; maskesiz değer yalnız PDF'te ve UBL-TR belgesindedir (BR-20).

## Alt özellikler

- `fatura-karti`: teslim ekranının yan sütununda `heading "Fatura"`. Teslimden önce yalnız "Fatura teslimden sonra servis fişinin onaylı kalemlerinden oluşturulur." yazar.
- `engel`: servisin unvanı, VKN'si, vergi dairesi ya da seri öneki yoksa kart "Servisin fatura bilgisi eksik: unvan, VKN, vergi dairesi ve seri öneki Ayarlar'da girilmelidir." yazar ve `link "Ayarlar"` gösterir (UC-09 4b).
- `alici`: kayıtlı alıcı yoksa form: `textbox "TCKN ya da VKN"` (yardım: "Kişide 11 haneli TCKN, şirkette 10 haneli VKN."), `textbox "Ad soyad ya da unvan"`, `textbox "Vergi dairesi"` (yardım: "VKN ile zorunlu.") ve `button "Fatura oluştur"`. Geçersiz numara alanın altında "TCKN 11, VKN 10 haneli olmalı ve denetim basamağı tutmalıdır." alır (BR-20). Kayıtlı alıcı varsa "Kayıtlı alıcı", maskeli "TCKN" ya da "VKN" ve `button "Fatura oluştur"`, `button "Başka alıcı"`.
- `taslak`: kartta tür (`e-Fatura` ya da `e-Arşiv`) ve durum çipi, "Fatura no" (`SFA2026000000001` biçimi: önek, yıl, 9 haneli sıra), "Alıcı", maskeli "TCKN / VKN", "Düzenlenme", "Toplam (KDV dahil)"; `button "Gönder"`, `button "Alıcıyı düzelt"`, `link "PDF'i aç"`, `link "UBL-TR belgesi"`, "Test modu: fatura GİB'e ve alıcıya gönderilmez." ve `link "Fatura detayı"`.
- `gonderim`: "Gönder" sonrası "Gönderildi (test)"; düzenleme düğmeleri kaybolur (BR-21). Test modunun reddettiği alıcıda durum "Hata" olur ve hata metni kırmızı bilgi kutusunda görünür; düğme "Yeniden gönder" olur (UC-09 7a).
- `duzeltme`: Hata'daki faturada "Alıcıyı düzelt" aynı alıcı formunu açar; kayıttan sonra numara ve ETTN aynı kalır, alıcı ve tür değişir.
- `liste`: menüde `link "Faturalar"` (`/faturalar`, yalnız yönetici ve danışman). Tablo: Fatura no (detaya bağlantı), Araç (plaka ve iş emri numarası), Alıcı (ad ve maskeli numara), Tür, Tarih, Toplam, Durum. Fatura yoksa "Henüz fatura yok".
- `detay`: `/faturalar/<id>`: `link "İş emri <numara>"` (teslim ekranına), `table "Fatura kalemleri"` (Açıklama, Miktar, Birim fiyat, KDV, Tutar), "Toplamlar" (Mal ve hizmet toplamı, KDV, Ödenecek tutar) ve yan sütunda fatura kartının aynısı.
- `belgeler`: PDF tek sayfa A4'tür: satıcı unvanı, VKN ve vergi dairesi, adres; tür, numara, tarih, ETTN; alıcı ve maskesiz TCKN ya da VKN; kalemler; toplamlar; altta "Test modu: bu belge GİB'e gönderilmemiştir (ADR-020).". UBL-TR belgesi `application/xml` olarak iner.
- `musteri-faturasi`: gönderilmiş faturada müşteri linkinin teslim özeti "Faturanız hazırlanıyor" yerine `heading "Fatura"` ve `link "Faturayı aç (PDF)"` gösterir ([musteri-durum-sayfasi](musteri-durum-sayfasi.md)).

## Kullanıcı nasıl ulaşır

- Danışman ve yönetici: iş emri sayfası, "Servis fişi" (teslim edilmiş iş emri) → teslim ekranının "Fatura" kartı; ya da menüde "Faturalar".
- Araç sahibi: teslim özeti, "Faturayı aç (PDF)".
- Teknisyen: erişemez; `/api/invoices` 403 verir ve menüde "Faturalar" yoktur.

## Sürücüyle sürme

Ön koşullar: `demo_data`; danışman API ile dört araç kaydeder ve kabul açar; Toyota Auris'in (2026-0001) durum linkini alır ve iş emrini kapatır. Masaüstü 1440 × 1000, müşteri sayfası 390 × 844. Kimlik numaraları sentetiktir: `12345678950` (geçerli TCKN), `10000000146` (geçerli, test modu gönderimi reddeder), `4540536920` (test modunun kayıtlı kullanıcısı, VKN).

- **Engel.** `murat` ile `/is-emirleri/1/teslim`: "Servisin fatura bilgisi eksik: …" ve "Ayarlar" bağlantısı. Yönetici Ayarlar'da unvan "Örnek Otomotiv Ltd. Şti.", vergi dairesi "Kadıköy", VKN `4540536920`, önek `SFA` girer (bu sürüşte `PUT /api/settings` ile).
- **Geçersiz numara.** Sayfa yenilenir; TCKN `12345678951`, ad "Aylin Er", "Fatura oluştur": alanın altında "TCKN 11, VKN 10 haneli olmalı ve denetim basamağı tutmalıdır.".
- **Taslak ve Hata.** TCKN `10000000146`, "Fatura oluştur": "Taslak", "e-Arşiv", "SFA2026000000001". "Gönder": "Hata" ve "Alıcının kimlik numarası doğrulanamadı (test modu).".
- **Düzeltme ve gönderim.** "Alıcıyı düzelt", TCKN `12345678950`: "1••••••••50". "Yeniden gönder": "Gönderildi (test)"; "Gönder" ve "Alıcıyı düzelt" yok. Sayfanın HTML'inde maskesiz numara yok.
- **Belgeler.** `GET /api/invoices/1/pdf` 200 `application/pdf`; PDF'te Türkçe harfler ve maskesiz TCKN. `GET /api/invoices/1/ubl` 200 `application/xml`.
- **Liste ve detay.** Menüde "Faturalar": tek satır "SFA2026000000001 · 06 KLM 913 · 2026-0001 · Aylin Er · 1••••••••50 · e-Arşiv · 10.12.2026 · 4.680,00 ₺ · Gönderildi (test)". Numaraya tıklanır: kalemler "Kontrol ve teşhis 1 saat 1.500,00 ₺ %20" ve "Yağ ve filtre seti 1 takım 2.400,00 ₺ %20"; toplamlar 3.900,00 ₺, 780,00 ₺, 4.680,00 ₺ (servis fişiyle aynı).
- **Müşteri linki.** Toyota linki: "Aracınız teslim edildi" ve "Fatura" kartında "Faturayı aç (PDF)"; bağlantı 200 `application/pdf`.
- **Teknisyen.** `hasan` ile `GET /api/invoices`: 403.

## Tuzaklar

- Fatura kartı teslimden önce kapanış formunun içindedir; bu yüzden teslimden önce formu yoktur.
- PDF'te sağa hizalama yaklaşık genişlikle yapılır; uzun etiketler birkaç punto kayabilir.
- Kayıtlı alıcı müşteri başınadır; "Başka alıcı" ile oluşturulan fatura müşterinin kayıtlı alıcısını da değiştirir.

## Erişilemeyenler

- Erişilemedi: e-Fatura türü arayüzde. Neden: demo verisinde VKN'li şirket müşterisi yok. `tests/test_invoices.py::test_kayitli_kullanici_e_fatura_degilse_e_arsiv` kapsar.
- Erişilemedi: GİB XSD şema doğrulaması. Neden: depoda GİB'in XSD dosyaları yok; `test_ubl_tr_belgesi_zorunlu_alanlari_ve_toplamlari_tasir` yapısal denetim yapar (ADR-020 güncellemesi).
- Erişilemedi: müşteri linkinde 31. günden sonra fatura. Neden: çalışan uygulamada saat ileri alınamaz. `test_linkte_fatura_yalniz_gonderilince_ve_30_gun_acik` kapsar.

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 10.12.2026 | İlk sürüm: 10 alt özellik ve sürme adımları çalışan uygulamadan (Chromium) yazıldı; erişilemeyen 3 yol |
