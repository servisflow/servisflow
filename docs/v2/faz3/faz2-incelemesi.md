# Faz 3 · Faz 2 belgelerinin gözden geçirilmesi

> **Durum:** v0.3 · 04.12.2026 · **inceleme henüz yapılmadı.** Yöntem, girdiler ve kayıt tabloları; bulgular ve kararlar inceleme toplantısında doldurulacak.

## 1. Yöntem

- **İncelenen belgeler:** [faz1-incelemesi.md](../faz2/faz1-incelemesi.md) v0.1, [dogrulama-cercevesi.md](../faz2/dogrulama-cercevesi.md) v0.2, [kalite-kapilari.md](../faz2/kalite-kapilari.md) v0.3, [test-plani.md](../faz2/test-plani.md) v0.3, [guvenlik-risk.md](../faz2/guvenlik-risk.md) v0.3 ve [izlenebilirlik.md](../faz1/izlenebilirlik.md) v0.4.
- **İnceleme türü ve önem dereceleri:** [Faz 1 incelemesindeki](../faz2/faz1-incelemesi.md) ile aynı. Risk puanlarını Üye 5, test planını Üye 7 ayrıca gözden geçirir.
- **Ölçütler:** Kalite kapıları ölçülebilir mi; her özellik dosyasının kanıtı tek anlamlı mı; zorlanabilen her kuralın bir aracı var mı; her yüksek riskin önlemi bir teste ya da kapıya bağlı mı?

## 2. Yapılan otomatik denetimler

| Tarih | Denetim | Sonuç |
|---|---|---|
| 25.11.2026 | Tutarlılık betiği: senaryoların sıralı numaralandırılması, her senaryonun gereksinim atıflarının tanımlı olması, her senaryonun izlenebilirlik tablolarında geçmesi ve matristeki use case'iyle uyuşması, tehditlerin risk puanı ve matristeki yeri, belgeler arası bağlantılar | Sorun bulunmadı. Betiğin hata yakaladığı, kasıtlı olarak bozulmuş bir kopyada denendi; bu sırada betiğin kapsama denetimindeki bir boşluk bulunup düzeltildi. Arayüz yığını değiştikten sonra (v0.2 belgeler) yeniden çalıştırıldı. |

## 3. İncelemeye girdi: yazarın bildiği açık noktalar

| No | Yer | Açık nokta | Öneri |
|---|---|---|---|
| **YN-01** | Risk R-15; süreç belgesi Bölüm 2 | Fotoğrafların saklanma biçimi Faz 3'te değişti (dosya sistemi yerine veritabanı, ADR-012); R-15'in önlemi ve süreç belgesindeki ön kabul eskimişti. | **v0.2 belgelerde işlendi:** R-15 ve süreç belgesi ADR-012'ye göre güncellendi. İncelemede yalnız doğrulanması yeterli. |
| **YN-02** | KK-2 | Tasarım kapısı her ekran için Figma ekranı istiyor; giriş (P1), hızlı araç kaydı (P4) ve ayarlar (P11) ekranlarının detaylı tasarımı yok. | Bu üç ekran tasarım sistemi bileşenleriyle doğrudan ön yüzde kurulsun; kontrol listesi çalışan ekran üzerinde uygulansın ve bu durum kapı kaydına yazılsın. |
| **YN-03** | Özellik haritası ve testler | Önceliği yok; iş yükü dağılırken neyin önce test edileceği belli değil. | Yüksek risklerin doğrulamaları (R-01, R-05, R-11, R-20, R-25, R-26) ile tutar hesapları (BR-03, KT-1, fiş toplamı) öncelik 1 olsun. |
| **YN-04** | NFR-11 ölçümü | Performans ölçümünün yapılacağı ortam tanımlı değil; sonuç makineye göre değişir. | Yerel ölçümde makinenin özellikleri sonuçla birlikte yazılsın; ölçüm CI'da koşulmasın. |
| **YN-05** | Gerçek telefon denetimi | Kontrast ve 360 px artık otomatik denetleniyor (axe-core, sürücü). Gerçek telefondaki denetimin kayıt biçimi yok. | Gözlem kanıt kurallarına göre (ekran görüntüsü, cihaz ve tarayıcı adı) tam tarama sonuç tablosuna eklensin. |
| **YN-06** | Risk puanları, kapı sorumluları | Puanlar ve "kapıyı açan" kişiler önerilere dayanıyor; ekip-ve-roller kesinleşmeden kapılar da kesinleşmez. | Faz 1 ve Faz 2 incelemeleri aynı toplantıda yapılabilir. |
| **YN-07** | KK-1 | Faz 2'nin belge kapısı, Faz 1 incelemesinin yapılmış olmasını şart koşuyor; Faz 1 incelemesi henüz yapılmadı. | Faz 1 incelemesi yapılıp bulgular Faz 1 belgelerine işlenmeden Faz 2'nin kapısı geçilmiş sayılmasın. |
| **YN-08** | Tüm Faz 1 ve Faz 2 belgeleri | Arayüz yığını 25.11.2026'da Streamlit'ten FastAPI + React'e değişti. Belgeler v0.2'ye güncellendi: NFR-14, oturum, CSRF ve XSS için yeni test senaryoları (senaryo listesi v0.3'te kalktı, YN-09), R-25 – R-29, CI'ya ön yüz işi, yeni proje riskleri. | İncelemede yığın değişikliğinin etkileri ayrıca ele alınsın: ön yüz kapsama hedefi (%70), sürücüyle doğrulamanın zamanlaması (YN-09 ile değişti), P-03'ün önlemleri. |
| **YN-09** | Doğrulama çerçevesi; test planı, kalite kapıları, izlenebilirlik, güvenlik risk | 04.12.2026'da [doğrulama çerçevesi](../faz2/dogrulama-cercevesi.md) eklendi. 65 senaryoluk liste kalktı; karar tabloları gereksinimlere taşındı; kod incelemesi listesinin zorlanabilir maddeleri kural tablosuna geçti; doğrulayıcı raporu KK-3'e girdi. | İnceleme çerçeveyi ve güncellenen belgeleri birlikte ele alsın. Özellikle kural tablosundaki araçlar ve D1 – D5 değişmezleri gözden geçirilsin. |

## 4. İnceleme bulguları

İnceleme toplantısında doldurulacak.

| No | Yer | Bulgu | Önem | Karar |
|---|---|---|:---:|---|
| | | | | |

**İnceleme tarihi ve katılanlar:** —

**İnceleme sonucu:** —

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 25.11.2026 | İnceleme yöntemi, otomatik denetim, YN-01 – YN-07, boş kayıt tablosu (commit edilmedi) |
| v0.2 | 25.11.2026 | Arayüz yığını değişikliğinden sonra: YN-01 işlendi, YN-02 ve YN-03 güncellendi, YN-08 eklendi |
| v0.3 | 04.12.2026 | Doğrulama çerçevesinden sonra: incelenen belgelerin sürümleri, ölçütler, YN-03, YN-04, YN-05 ve YN-08 güncellendi; YN-09 eklendi |
