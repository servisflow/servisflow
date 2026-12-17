# Sezgisel değerlendirme (Nielsen)

> Kaynak: FigJam süreç board'u · 5. Doğrulama (node 39:2835)

Gerçek kullanıcı testi henüz yapılmadı. Bu aşamada uzman değerlendirmesi (Nielsen'in 10 sezgisel ilkesi), persona görevleriyle [bilişsel gözden geçirme](bilissel-gozden-gecirme.md) ve WCAG [erişilebilirlik denetimi](erisilebilirlik-denetimi.md) yapıldı. Board'da düzeltilen bulgular yeşil, açık olanlar sarı. Önem ölçeği 0–4.

## Bulgular (değerlendirme anındaki durum)

| No | İlke | Bulgu | Ekran | Önem | Öneri | Durum |
|---|---|---|---|---|---|---|
| 1 | Sistem durumunun görünürlüğü | "Onay iste" sonrası buton değişmiyor; gönderildiği yalnız bildirim listesinden anlaşılıyor | S5 | 2 | Buton "Onay bekleniyor · tekrar gönder" durumuna geçsin; son gönderim saati yanında | Açık |
| 2 | Gerçek dünyayla eşleşme | Müşteri sayfasında personel terimi "Teşhis" kullanılıyordu | S10 | 1 | Müşteri diliyle "Ustamız inceledi" | Düzeltildi |
| 3 | Kullanıcı kontrolü ve özgürlük | Müşteri onayı gönderdikten sonra kararını değiştiremiyor | S9, S10 | 2 | İş başlamadan "Kararımı değiştir"; sonrası için servisi ara | Açık |
| 4 | Tutarlılık ve standartlar | Tasarım sisteminde pasif buton yoktu; S6'da elle boyanmıştı | S6 | 2 | Button'a Disabled varyantı eklendi | Düzeltildi |
| 5 | Hata önleme | Müşterinin bir öneriye karar vermeden gönderip gönderemeyeceği belirsiz | S9 | 3 | Her öneride karar zorunlu; kararsız öneri için satır içi uyarı ve pasif buton | Açık |
| 6 | Hata önleme | Kontrol listesi eksikken iş kapatılamıyor | S6 | — | İyi uygulama, korunmalı | Olumlu |
| 7 | Hatırlamak yerine tanıma | Gecikme yalnız kırmızı renkle anlatılıyordu | S1 | 1 | Saat yanına "gecikti" yazısı | Düzeltildi |
| 8 | Esneklik ve verimlilik | Panoda sürükle-bırak ve kart menüsü yok; Ctrl K dışında kısayol yok | S1 | 1 | Sürükle-bırakla durum değiştirme, kart menüsü | Açık |
| 9 | Sade ve estetik tasarım | İş emri ekranı uzun (1.395 px); kalemler kaydırma gerektiriyor | S5 | 2 | Bulgular katlanabilir; Bulgular ve Kalemler sekmeli | Açık |
| 10 | Hatalardan kurtulma | WhatsApp gönderim hatası, e-Fatura entegratör hatası ve bağlantı kopması tasarlanmadı | S5, S6 | 3 | "SMS ile tekrar dene", fatura kuyruğu ve uyarı bandı | Açık |
| 11 | Yardım ve belgeler | Kurulum listesi yalnız taslakta; ekran içi yardım yok | W8 | 1 | Kurulum sihirbazının detaylı tasarımı | Açık |
| 12 | Kullanıcı kontrolü | Teknisyen yeni öneri ekleyemiyor (eylem görünmüyor) | S8 | 2 | "+ Öneri ekle": işçilik / parça seçici | Açık |
| 13 | Kullanıcı kontrolü | "Onayla ve imzala" doğrudan durum sayfasına gidiyor; imza adımı yok | S9 | 2 | Alt sayfada ad ve imza adımı | Açık |

## v0.1 ekranlarındaki karşılığı

Değerlendirmeden sonra ekranlar tasarım sistemi kütüphanesiyle yeniden kuruldu (v0.1). Açık bulguların bugünkü durumu:

| No | v0.1'de ne yapıldı | Durum |
|---|---|---|
| 1 | S5c: "Onay isteği … WhatsApp ile gönderildi" bildirimi (Toast) ve Özet kartında son gönderim saati. Butonun kendisi "Onay bekleniyor" durumuna geçmiyor. | Kısmen |
| 3 | S9: Onayla / Şimdilik değil kararı imzaya kadar değiştirilebilir. Gönderimden sonra S10'da "Kararımı değiştir" yok. | Kısmen |
| 5 | Personel tarafında S5'te "kararı verilmeyen kalemlere başlanmaz" bandı ve S6'da "Tüm kalemler kararlı" kontrol maddesi var. Müşteri tarafında (S9) kararsız öneri uyarısı ve pasif buton çizilmedi. | Açık |
| 6 | S6: kapanış kontrol listesi korundu; eylem çubuğu eksik maddeyi yazıyor, buton pasif. | Olumlu, korundu |
| 8 | Sürükle-bırak ve kart menüsü yok. | Açık |
| 9 | S5 sekmelere bölündü: Bulgular, Kalemler (S5b), Fotoğraflar, Geçmiş. | Giderildi |
| 10 | Kütüphanede hata tonlu Banner ve Toast var ("Mesaj gönderilemedi. SMS ile tekrar deneyin." örneği). Ekranlarda yalnız S8'deki "Bağlantı zayıf" bandı çizildi; S5 ve S6 hata durumları ekran olarak yok. | Kısmen |
| 11 | S1b ilk gün: hoş geldin bandı ("Kurulumu tamamla") ve boş pano. Kurulum sihirbazının detaylı tasarımı yok. | Kısmen |
| 12 | S8: "Müşteriye öneri" kartı ve "Öneri ekle" düğmesi. İşçilik / parça seçicinin kendisi çizilmedi. | Büyük ölçüde |
| 13 | S9b: imza alt sayfası. S6'da teslim alan imzası için imza penceresi. | Giderildi |
