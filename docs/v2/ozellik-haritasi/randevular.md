# Randevular

> **Durum:** v0.1 taslak · 10.12.2026 · UC-08: gün ve hafta görünümü, yeni randevu, aynı gün ikinci randevu, Gelmedi, Geldi · Kabul başlat ve kabulün randevuya bağlanması, hazır mesaj
>
> Danışman ve yönetici menüde "Randevular"ı açar (S11). Takvim gün ya da hafta görünümündedir ve 30 dakikalık dilimlerle çalışır. Danışman aracı plakayla bulup bir saate randevu ekler; sistem randevuyu Bekleniyor durumunda kaydeder ve müşteriye gidecek hazır metni gösterir (K2: mesajı danışman gönderir). Araç gelince "Geldi · Kabul başlat" kabul formunu randevuya bağlı açar. Başlangıcı geçmiş ve gelmemiş randevu "Gecikti" metniyle görünür; danışman onu Gelmedi yapabilir (BR-19).

## Alt özellikler

- `arac-cubugu`: `radiogroup "Görünüm"` (Gün, Hafta), `button "Önceki gün"` / `"Önceki hafta"`, başlık ("Perşembe · 10.12.2026" ya da "07.12.2026 – 12.12.2026"), `button "Sonraki gün"`, `button "Bugün"` / `"Bu hafta"`, özet ("3 randevu · 1 geldi · 1 gelmedi") ve `button "Yeni randevu"`.
- `gun-gorunumu`: `region "<gün> randevuları"`: satırlar 08:00–17:30, her satır 30 dakika; bu aralığın dışındaki randevu aralığı genişletir. Her randevu bir düğmedir: saat, plaka, "araç · müşteri · talep" ve durum. Bugünse geçerli dilimde "Şimdi HH:MM" etiketi. Randevu yoksa "Bu gün randevu yok" ve `button "Yeni randevu"`.
- `durumlar`: "Bekleniyor" (mavi), "Bekleniyor · <n> dk gecikti" (sarı, uyarı simgesi), "Geldi" ya da kabul açıldıysa "Geldi · kabul açıldı" (yeşil), "Gelmedi" (gri, plaka üstü çizili). Hafta görünümünde kısa metin: "Bekleniyor", "Gecikti", "Geldi", "Gelmedi".
- `panel`: seçili randevu (`aria-pressed="true"`): "Randevu · HH:MM", plaka, araç, müşteri ve maskeli telefon, durum çipi, Zaman, Talep, Kaydeden (ad ve zaman), Bağlı kabul ("Yok" ya da `link "İş emri <numara>"`). Bekleniyor'da `button "Geldi · Kabul başlat"`, `link "WhatsApp'ta aç"`, `button "Metni kopyala"`, gecikmişse `button "Gelmedi"`, `button "Değiştir"`, `button "Randevuyu sil"`. Geldi ama kabul açılmadıysa `button "Kabul başlat"`. Altında "Hazır mesaj metni" kartı.
- `yeni-randevu`: `dialog "Yeni randevu"`: `searchbox "Araç"` (yardım: "Plaka, telefon ya da müşteri adıyla arayın"), bulunan araçlar listesi, seçilen araç kartı ve `button "Aracı değiştir"`, "Araç kayıtlı değil mi? Hızlı araç kaydı" bağlantısı, `Tarih` (yardım: gün adı), `combobox "Saat"` (07:00–21:30, yalnız :00 ve :30; yardım: "Bu saatte başka randevu yok" ya da "Bu saatte <n> randevu daha var"), `textbox "Talep"`, "Vazgeç" ve "Kaydet". Kayıttan sonra pencere kapanır ve yeni randevu panelde seçili açılır.
- `ayni-gun`: aynı araç için aynı günde bekleyen randevu varsa pencerede uyarı: "Bu araç için o gün randevu var: <plaka> için <tarih saat> randevusu kayıtlı. Saati değiştirin ya da mevcut randevuyu açın." ve `button "Randevuyu aç"`.
- `degistir-sil`: "Değiştir" aynı pencereyi `dialog "Randevuyu değiştir"` olarak açar (araç sabit). "Randevuyu sil" onay penceresi açar; yalnız Bekleniyor randevu değişir ya da silinir (BR-16).
- `gelmedi`: yalnız başlangıçtan sonra; satır "Gelmedi" olur.
- `kabul`: "Geldi · Kabul başlat" randevuyu Geldi yapar ve `/araclar/<id>/kabul?randevu=<id>`'ye gider; kabul kaydı randevuya bağlanır. Açık iş emri varsa panelde "Bu aracın açık iş emri var (<numara>). Kabul başlatılamaz; …" yazar.
- `hafta-gorunumu`: `table "Haftanın randevuları"`: pazartesiden cumartesiye sütunlar ("Pzt 07.12", "<n> randevu", bugünse "· bugün"), pazar yalnız randevu varsa; satırlar saat başı 08–17, dışarıdaki randevu aralığı genişletir. Karta tıklayınca o günün gün görünümünde randevu seçili açılır.

## Kullanıcı nasıl ulaşır

- Danışman ve yönetici: menüde "Randevular" (`/randevular`). Teknisyen menüde görmez; `/api/appointments` 403 verir.

## Sürücüyle sürme

Ön koşullar: `demo_data` (Fiat Egea 34 ABC 123, Ford Transit 06 DEF 456); bu iki araç için bugün, şimdiden 2 ve 1 saat önceye birer Bekleniyor randevu veritabanına yazılır (geçmiş saate arayüzden randevu verilemez). Masaüstü 1440 × 1000, saat dilimi İstanbul.

- **Gün görünümü.** `murat` ile `/randevular`: satırlar 01:00'dan başlar (dışarıdaki randevular), iki satır "Bekleniyor · <n> dk gecikti", "Şimdi HH:MM" etiketi.
- **Gelmedi.** 06 DEF 456 seçilir, "Gelmedi": satır "Gelmedi", plaka üstü çizili.
- **Kabul.** 34 ABC 123 seçilir, "Geldi · Kabul başlat": adres `/araclar/1/kabul?randevu=1`. Km 84300, şikâyet, dört fotoğraf, beyan, "Kabul et ve iş emri aç": `/is-emirleri/1`. Menüden "Randevular": satır "Geldi · kabul açıldı", panelde "Bağlı kabul" `link "İş emri 2026-0001"`.
- **Yeni randevu.** "Yeni randevu", araç "06 DEF", "06 DEF 456 · Ford Transit 2021" seçilir, saat 10:00, talep "Lastik değişimi", "Kaydet": panel "Randevu · 10:00"; hazır metin "Merhaba Örnek Lojistik Ltd., Örnek Oto Servis randevunuz 10.12.2026 10:00 için alındı. Plaka: 06 DEF 456. …" (şirkete unvanıyla hitap).
- **Aynı gün.** Aynı araç, 14:00, "Kaydet": uyarı "Bu araç için o gün randevu var: 06 DEF 456 için 10.12.2026 10:00 …"; "Randevuyu aç" 10:00 randevusunu seçer. Gelmedi olan 02:00 randevusu yeni randevuyu engellemez.
- **Açık iş emri.** 34 ABC 123 için yarın 09:00 randevusu (API ile); "Sonraki gün", randevu seçilir, "Geldi · Kabul başlat": panelde uyarı "Bu aracın açık iş emri var (2026-0001). Kabul başlatılamaz; önce açık iş emrini teslim edin ya da iptal edin."; sayfa değişmez.
- **Hafta.** "Hafta": "07.12.2026 – 12.12.2026", sütunlar "Pzt 07.12" … "Cmt 12.12", bugün "3 randevu · bugün"; kartlarda "Geldi", "Gelmedi", "Bekleniyor".
- **Dar ekran.** 390 px'te gün görünümünde yatay taşma yok.

## Tuzaklar

- Gelmedi düğmesi yalnız gecikmiş randevuda görünür; başlangıçtan önce sunucu da reddeder (409).
- Pencere tarihi tarayıcının yerel tarih alanıdır; Chromium başsız modda `aa/gg/yyyy` gösterebilir.
- Saat seçenekleri 07:00–21:30 arasıdır; bu aralığın dışındaki saat yalnız API ile verilebilir.

## Erişilemeyenler

- Erişilemedi: :15 başlangıç ve geçmiş saat arayüzden. Neden: saat listesi yalnız :00 ve :30 verir ve geçmiş saati seçmek için tarih alanı serbesttir ama sunucu reddeder. `tests/test_appointments.py::test_baslangic_iki_dilimden_biri_ve_gecmiste_degil` ve `test_api_ceyrek_saat_alan_hatasi` kapsar.
- Erişilemedi: "Gecikti" sınırının 1 saniyesi. Neden: çalışan uygulamada saat ileri alınamaz. `test_gecikti_siniri_baslangictan_bir_saniye_once_ve_sonra` kapsar.
- Erişilemedi: bildirim listesinde "randevudaki araç geldi" olayı. Neden: bildirim listesi (FR-31) henüz kodlanmadı.

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 10.12.2026 | İlk sürüm: 10 alt özellik ve sürme adımları çalışan uygulamadan (Chromium) yazıldı; erişilemeyen 3 yol |
