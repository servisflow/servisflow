# MVP kullanıcı hikâyeleri (MoSCoW)

> Kaynak: FigJam süreç board'u · 2. Tanımlama (node 21:1230)

**Must:** ilk sürümde olmazsa olmaz. **Should:** ilk sürümde olması iyi. **Could:** zaman kalırsa. **Won't:** bu sürümde yok.

Must hikâyelerinden ikisi veri modelinde değişiklik istedi: renkli ve fotoğraflı bulgu (M6) ve kalem bazlı onay durumu (M8). Bu değişiklikler [veri modelinin](../03-yapi/veri-modeli.md) Revizyon 2'sinde işlendi.

| No | Rol | Hikâye | Öncelik | Ekran |
|---|---|---|---|---|
| M1 | Danışman | Aracı plaka, şasi ya da telefonla bulmak istiyorum; böylece kabulü saniyeler içinde başlatırım. | Must | Genel arama |
| M2 | Danışman | Kayıtlı olmayan aracı plakadan hızlıca eklemek istiyorum; böylece müşteri beklemez. | Must | Hızlı araç kaydı |
| M3 | Danışman | Km, şikâyet, fotoğraflar ve imzayla dijital kabul belgesi oluşturmak istiyorum; böylece girişteki durum tartışma konusu olmaz. | Must | Araç kabul formu |
| M4 | Danışman | Kabulden iş emri açıp işçilik ve parça kalemleri eklemek istiyorum; böylece tutar baştan belli olur. | Must | İş emri |
| M5 | Teknisyen | Bana atanan işleri ve söz verilen saatleri görmek istiyorum; böylece sırayı bilirim. | Must | Teknisyen "İşlerim" |
| M6 | Teknisyen | Bulguyu renk, fotoğraf ve kısa notla kaydetmek istiyorum; böylece danışmana anlatmak zorunda kalmam. | Must | Arıza tespiti |
| M7 | Danışman | Ek işleri müşteriye WhatsApp ya da SMS linkiyle göndermek istiyorum; böylece telefonla kovalamam. | Must | İş emri: onay iste |
| M8 | Araç sahibi | Ek işleri fotoğraflarıyla görüp kalem kalem onaylamak ya da ertelemek istiyorum; böylece görmediğim işe para ödemem. | Must | Müşteri onay sayfası |
| M9 | Danışman | İş emirlerini durumlarına göre panoda görmek istiyorum; böylece atölyede ne olduğunu bir bakışta bilirim. | Must | Atölye panosu |
| M10 | Danışman | İşi kapatırken servis fişi ve e-Arşiv / e-Fatura düzenlemek istiyorum; böylece ayrı programa geçmem. | Must | Teslim ve kapanış |
| M11 | Servis sahibi | Servisimi kaydedip personel eklemek istiyorum; böylece ekip aynı sistemi kullanır. | Must | Yeni servis kaydı |
| S1 | Araç sahibi | Aracımın durumunu linkten takip etmek ve hazır olunca mesaj almak istiyorum; böylece servisi aramam. | Should | Müşteri durum sayfası |
| S2 | Danışman | Tahsilatı (nakit, kart, havale) iş emrine işlemek ve açık bakiyeyi görmek istiyorum; böylece veresiye kaybolmaz. | Should | Teslim ve kapanış |
| S3 | Danışman | Telefonla gelen randevuları takvime girmek istiyorum; böylece atölyenin doluluğunu görürüm. | Should | Randevu takvimi |
| S4 | Danışman | Teslimde sonraki bakım km ve tarihini kaydetmek istiyorum; böylece hatırlatma gider. | Should | Teslim ve kapanış |
| S5 | Servis sahibi | Günlük ciroyu, açık işleri ve alacakları tek ekranda görmek istiyorum; böylece akşam durumu bilirim. | Should | Yönetici panosu |
| C1 | Danışman | Ruhsat fotoğrafından araç ve sahip bilgilerini doldurmak istiyorum; böylece yazım hatası olmaz. | Could | Hızlı araç kaydı |
| C2 | Danışman | Sigorta/hasar dosyası bilgilerini (dosya no, şirket, eksper) iş emrine eklemek istiyorum; böylece kasko işleri tek yerde durur. | Could | İş emri |
| C3 | Araç sahibi | Ertelediğim işler için sonraki ziyarette hatırlatılmak istiyorum; böylece aracım güvenli kalır. | Could | Hatırlatmalar |
| C4 | Servis sahibi | Muhasebeciye ay sonunda salt okunur erişim vermek istiyorum; böylece veri istemek için beni aramaz. | Could | Ayarlar |
| W1 | — | Stok ve parça siparişi, online randevu sitesi, çok şube, Logo/Mikro entegrasyonu. | Won't | — |
