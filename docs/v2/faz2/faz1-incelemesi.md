# Faz 2 · Faz 1 belgelerinin gözden geçirilmesi

> **Durum:** v0.1 · 25.11.2026 · **inceleme henüz yapılmadı.** Bu belge incelemenin yöntemini, girdilerini ve kayıt tablolarını içerir; bulgular ve kararlar inceleme toplantısında doldurulacak.

## 1. Yöntem

- **İncelenen belgeler:** [gereksinimler.md](../faz1/gereksinimler.md), [use-case-ler.md](../faz1/use-case-ler.md), [izlenebilirlik.md](../faz1/izlenebilirlik.md), [ekip-ve-roller.md](../faz1/ekip-ve-roller.md), [surec-ve-araclar.md](../faz1/surec-ve-araclar.md) (hepsi v0.1).
- **İnceleme türü:** Ekip içi teknik inceleme (walkthrough). İnceleme lideri Üye 7; her use case sahibi kendi use case'ine gelen bulguyu kabul ya da ret eder.
- **Ölçüt:** ISO/IEC/IEEE 29148'in iyi gereksinim özellikleri: tek anlamlı, doğrulanabilir, tutarlı, eksiksiz, izlenebilir. Kontrol listesi: [kalite kapıları](kalite-kapilari.md) Bölüm 3.1.
- **Önem dereceleri:** Yüksek = yanlış tutar, veri kaybı ya da güvenlik açığına yol açar · Orta = farklı yorumlanıp farklı kodlanabilir · Düşük = belge tutarsızlığı.

## 2. Yapılan otomatik denetimler

| Tarih | Denetim | Sonuç |
|---|---|---|
| 24–25.11.2026 | Belgeleri yazarken çalıştırılan tutarlılık betiği: tanımlı kodlar (16 BR, 15 FR, 13 NFR), her atfın tanımlı bir koda gitmesi, her Must hikâyesinin bir use case'e ve FR'ye, her FR ve BR'nin bir hikâyeye bağlanması, use case özeti ile izlenebilirlik matrisinin uyumu, ekran kodları, göreli bağlantılar | Sorun bulunmadı |
| 24–25.11.2026 | Mermaid diyagramlarının çizilmesi (tarayıcıda, Mermaid 10.9.1) | Hepsi hatasız çiziliyor; GitHub'daki çizim henüz görülmedi |

Bu denetimler belgelerin kendi içindeki tutarlılığını gösterir; içeriğin doğruluğunu göstermez. İçerik incelemesi Bölüm 4'te kayda geçer.

## 3. İncelemeye girdi: yazarın bildiği açık noktalar

Belgeler yazılırken fark edilen ve karara bağlanması gereken noktalar. Her biri için öneri yazılmıştır; karar inceleme toplantısınındır.

| No | Yer | Açık nokta | Öneri |
|---|---|---|---|
| **YN-01** | BR-09 | İş emri Açık durumdayken eklenen kalem onaylı başlıyor. Danışman ek işi teşhisten önce ekleyerek müşteri onayını atlatabilir (güvenlik riski R-08). | Açık durumda eklenen kalemler iş emrinde ve servis fişinde "kabulde istendi" olarak ayrı görünsün; Teşhis'e geçildikten sonra Açık'a dönüş zaten yok. Daha sıkı seçenek: kabul belgesine "istenen işler" alanı eklenip onaylı kalemler yalnız oradan türetilsin. |
| **YN-02** | BR-12 | Teşhis → İşlemde ("ek iş yok") geçişi, önerildi durumunda kalem varken engellenmiyor. | Önerildi kalem varken bu geçiş reddedilsin; teknisyen önce önerisini geri çeker ya da danışman onay ister. |
| **YN-03** | UC-05, BR-12 | İş emri Onay bekliyor durumundayken teknisyenin yeni bulgu ve kalem önerip öneremeyeceği tanımlı değil. | Önerebilir; kalem önerildi olarak eklenir ve aynı linkte görünür. |
| **YN-04** | FR-12 | Müşteri sayfayı açtıktan sonra yeni kalem eklenirse gönderim hangi kalemleri kapsar, belirsiz. | Gönderim yalnız sayfanın açıldığı anda gösterilen kalemleri kapsasın; sonradan eklenenler önerildi kalır ve sayfa yeniden açılınca görünür. |
| **YN-05** | FR-05, BR-08, risk R-18 | Fotoğraf dosya türü, boyutu ve sayısı sayısal olarak tanımlı değil; "uygun değil" doğrulanabilir değil. | JPEG ve PNG; dosya başına en fazla 10 MB; kabul başına en fazla 10, bulgu başına en fazla 5 fotoğraf. |
| **YN-06** | BR listesi | Metin alanlarının uzunluk sınırları yok (v1'de vardı). | Ad 100, şikâyet 1.000, bulgu notu 500, kalem açıklaması 200, gerekçe 200 karakter. |
| **YN-07** | NFR-09 | "Bulgu kaydı < 1 dk" NFR'de eşik olarak var, kullanılabilirlik testi planında ise yalnız amaç olarak geçiyor; başarı eşikleri arasında yok. | Kullanılabilirlik testi planının başarı eşiklerine eklensin. |
| **YN-08** | Kapsam kararları, ekip | Öneri durumundaki kapsam kararları (K1, K4, K5, K6, K8), use case sahipleri, rol tanımları ve iki doğrulanmamış varsayım (yönetmelik maddeleri, KDV oranları) karara bağlanmadı. | Toplantıda tek tek karara bağlansın. |

## 4. İnceleme bulguları

İnceleme toplantısında doldurulacak. YN maddeleri burada bulgu olarak ele alınır ve kararları yazılır; incelemede yeni çıkan bulgular RV-NN numarasıyla eklenir.

| No | Yer | Bulgu | İhlal edilen özellik | Önem | Karar |
|---|---|---|---|:---:|---|
| | | | | | |

**İnceleme tarihi ve katılanlar:** —

**İnceleme sonucu:** —

## 5. Güncellenen gereksinimler

Kabul edilen bulgular Faz 1 belgelerine v0.2 olarak işlendikten sonra değişen maddeler burada listelenecek.

| Kod | Yeni metin | Bulgu |
|---|---|---|
| | | |

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 25.11.2026 | İnceleme yöntemi, otomatik denetimler, YN-01 – YN-08, boş kayıt tabloları |
