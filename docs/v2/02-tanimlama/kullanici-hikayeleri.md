# MVP kullanıcı hikâyeleri (MoSCoW)

> **Durum:** v0.2 · 06.12.2026 · kapsam sütunu eklendi: Must ve Should hikâyeleri kapsamda, Could hikâyeleri yalnız Figma ekranında görünen kısımlarıyla
>
> Kaynak: FigJam süreç board'u · 2. Tanımlama (node 21:1230)

**Must:** ilk sürümde olmazsa olmaz. **Should:** ilk sürümde olması iyi. **Could:** zaman kalırsa. **Won't:** bu sürümde yok.

Must hikâyelerinden ikisi veri modelinde değişiklik istedi: renkli ve fotoğraflı bulgu (M6) ve kalem bazlı onay durumu (M8). Bu değişiklikler [veri modelinin](../03-yapi/veri-modeli.md) Revizyon 2'sinde işlendi.

Öncelik sütunu board'daki önceliktir. Kapsam sütunu proje sorumlusunun 06.12.2026 kararını yazar: Figma tasarımındaki her ekran yapılır ([gereksinimler](../faz1/gereksinimler.md), K9).

| No | Rol | Hikâye | Öncelik | Ekran | Kapsam |
|---|---|---|---|---|---|
| M1 | Danışman | Aracı plaka, şasi ya da telefonla bulmak istiyorum; böylece kabulü saniyeler içinde başlatırım. | Must | Genel arama | Kapsamda (UC-02, UC-11) |
| M2 | Danışman | Kayıtlı olmayan aracı plakadan hızlıca eklemek istiyorum; böylece müşteri beklemez. | Must | Hızlı araç kaydı | Kapsamda (UC-02) |
| M3 | Danışman | Km, şikâyet, fotoğraflar ve imzayla dijital kabul belgesi oluşturmak istiyorum; böylece girişteki durum tartışma konusu olmaz. | Must | Araç kabul formu | Kapsamda (UC-03); imza dahil |
| M4 | Danışman | Kabulden iş emri açıp işçilik ve parça kalemleri eklemek istiyorum; böylece tutar baştan belli olur. | Must | İş emri | Kapsamda (UC-04, UC-12) |
| M5 | Teknisyen | Bana atanan işleri ve söz verilen saatleri görmek istiyorum; böylece sırayı bilirim. | Must | Teknisyen "İşlerim" | Kapsamda (UC-05, UC-14) |
| M6 | Teknisyen | Bulguyu renk, fotoğraf ve kısa notla kaydetmek istiyorum; böylece danışmana anlatmak zorunda kalmam. | Must | Arıza tespiti | Kapsamda (UC-05, UC-14) |
| M7 | Danışman | Ek işleri müşteriye WhatsApp ya da SMS linkiyle göndermek istiyorum; böylece telefonla kovalamam. | Must | İş emri: onay iste | Kapsamda (UC-06); sistem metni üretir, danışman gönderir (K2) |
| M8 | Araç sahibi | Ek işleri fotoğraflarıyla görüp kalem kalem onaylamak ya da ertelemek istiyorum; böylece görmediğim işe para ödemem. | Must | Müşteri onay sayfası | Kapsamda (UC-06) |
| M9 | Danışman | İş emirlerini durumlarına göre panoda görmek istiyorum; böylece atölyede ne olduğunu bir bakışta bilirim. | Must | Atölye panosu | Kapsamda (UC-04) |
| M10 | Danışman | İşi kapatırken servis fişi ve e-Arşiv / e-Fatura düzenlemek istiyorum; böylece ayrı programa geçmem. | Must | Teslim ve kapanış | Kapsamda (UC-07, UC-09); fatura gönderimi test modunda (K3) |
| M11 | Servis sahibi | Servisimi kaydedip personel eklemek istiyorum; böylece ekip aynı sistemi kullanır. | Must | Yeni servis kaydı | Kapsamda (UC-01); kurulum sihirbazı yok, ilk yönetici kurulum betiğiyle açılır (K1) |
| S1 | Araç sahibi | Aracımın durumunu linkten takip etmek ve hazır olunca mesaj almak istiyorum; böylece servisi aramam. | Should | Müşteri durum sayfası | Kapsamda (UC-13); mesajı danışman gönderir (K2) |
| S2 | Danışman | Tahsilatı (nakit, kart, havale) iş emrine işlemek ve açık bakiyeyi görmek istiyorum; böylece veresiye kaybolmaz. | Should | Teslim ve kapanış | Kapsamda (UC-09); çek/senet de var |
| S3 | Danışman | Telefonla gelen randevuları takvime girmek istiyorum; böylece atölyenin doluluğunu görürüm. | Should | Randevu takvimi | Kapsamda (UC-08) |
| S4 | Danışman | Teslimde sonraki bakım km ve tarihini kaydetmek istiyorum; böylece hatırlatma gider. | Should | Teslim ve kapanış | Kapsamda (UC-07); sistem hatırlatma göndermez (K2) |
| S5 | Servis sahibi | Günlük ciroyu, açık işleri ve alacakları tek ekranda görmek istiyorum; böylece akşam durumu bilirim. | Should | Yönetici panosu | Kapsamda (UC-10) |
| C1 | Danışman | Ruhsat fotoğrafından araç ve sahip bilgilerini doldurmak istiyorum; böylece yazım hatası olmaz. | Could | Hızlı araç kaydı | Kapsam dışı: Figma'da ekranı yok |
| C2 | Danışman | Sigorta/hasar dosyası bilgilerini (dosya no, şirket, eksper) iş emrine eklemek istiyorum; böylece kasko işleri tek yerde durur. | Could | İş emri | Kapsam dışı: Figma'da ekranı yok |
| C3 | Araç sahibi | Ertelediğim işler için sonraki ziyarette hatırlatılmak istiyorum; böylece aracım güvenli kalır. | Could | Hatırlatmalar | Kısmen: ertelenen işler araç kartında görünür ve "Yeni teklife ekle" ile önerilir (S3 ekranı, UC-02). Araç sahibine hatırlatma gitmez (K2). |
| C4 | Servis sahibi | Muhasebeciye ay sonunda salt okunur erişim vermek istiyorum; böylece veri istemek için beni aramaz. | Could | Ayarlar | Kapsam dışı: Figma'da ekranı yok |
| W1 | — | Stok ve parça siparişi, online randevu sitesi, çok şube, Logo/Mikro entegrasyonu. | Won't | — | Kapsam dışı |

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 24.11.2026 | Board'daki hikâyelerin metne aktarılması |
| v0.2 | 06.12.2026 | Kapsam sütunu eklendi. Proje sorumlusunun kararıyla Should hikâyeleri kapsama girdi; Could hikâyeleri yalnız Figma ekranında görünen kısımlarıyla kapsamda (K9) |
