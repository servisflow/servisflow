# Teknisyen: çevrimdışı çalışma, iş sayacı ve yapıldı

> **Durum:** v0.1 taslak · 10.12.2026 · UC-14 ve UC-05 eki: kuyruk, çevrimdışı bandı, bekleyen ve reddedilen öğeler, iş sayacı, yapıldı işareti, çevrimdışı yeniden açma
>
> Teknisyenin iş detayında (`/islerim/<id>`) iş sayacı ve onaylı kalemde "Yapıldı işaretle" vardır; ikisi de telefonun kuyruğundan, benzersiz bir anahtarla gider. Bağlantı yokken ekranın üstünde çevrimdışı bandı çıkar, durum düğmeleri kapanır, bulgu fotoğraflarıyla kuyruğa girer. Bağlantı gelince kuyruk sırayla gönderilir; sunucu her öğeyi KT-5'e göre kaydeder ya da nedeniyle reddeder. Reddedilen öğe telefonda kalır; hiçbir öğe kendiliğinden silinmez (BR-23, ADR-019).

## Alt özellikler

- `sayac`: `region "Çalışma süresi"`, "Telefonda sayıyor", süre ("00:42 · çalışıyor" ya da "00:00") ve `button "Başlat"` / `button "Duraklat"`. Başlat yalnız Teşhis, İşlemde ve Onay bekliyor'da açıktır.
- `yapildi`: "İş emrindeki kalemler"de onaylı kalemin yanında `button "Yapıldı işaretle"` (İşlemde ve Onay bekliyor'da açık); işaretlenince "Yapıldı" ya da gönderilene kadar "Yapıldı · bekliyor".
- `cevrimdisi-bant`: bağlantı yokken `Bilgi` bandı "Çevrimdışısınız": "Son eşitleme HH:MM. Ekrandaki durum o anki bilgidir; danışman bu arada değiştirmiş olabilir. Yaptıklarınız telefonda saklanıyor; bağlantı gelince kendiliğinden gönderilir.".
- `durum-kapali`: "Durumu değiştir" kartında "Bağlantı gerekiyor: durum değişikliğini sunucu denetler." ve kapalı geçiş düğmeleri.
- `bekleyenler`: `region "Gönderilmeyi bekleyen · <n>"`, "Sırayla gönderilir; hiçbiri kendiliğinden silinmez", her öğe etiket ("Bulgu: <not> · <n> fotoğraf", "Süre başlatıldı · HH:MM", "Süre duraklatıldı · HH:MM", "İş işaretlendi: <kalem>"), zaman ve "Bekliyor" çipi; kuyruk sırasıyla.
- `cevrimdisi-bulgu`: bağlantı yokken "Bulguyu kaydet" bulguyu fotoğraflarıyla kuyruğa alır: "Bulgu telefonda saklandı; bağlantı gelince gönderilecek.".
- `reddedilenler`: `region "Gönderilemeyenler"`, kırmızı bant "<n> değişiklik gönderilemedi", her öğede "Reddedildi: <neden>" ve "Gönderilemedi" çipi; `link "Danışmanı ara"` (`tel:` servis telefonu), `button "Yeniden dene"` (iş yenilenir, güncel atama yazılır, öğe sona alınır), `button "Telefondan sil"` → `dialog "Telefondan sil"` (Vazgeç / Sil).
- `yeniden-acma`: çevrimdışıyken sayfa yenilenince uygulama kabuğu (service worker), işin son görülen kopyası ve kuyruk açılır.

## Kullanıcı nasıl ulaşır

- Teknisyen: İşlerim → iş. Bağlantı durumunu tarayıcı bildirir; ayrı bir düğme yoktur.

## Sürücüyle sürme

Ön koşullar: `demo_data`; danışman API ile dört araç kaydeder ve kabul açar; Honda Civic (2026-0003) Ayşe'ye atanmış, Teşhis. Telefon 390 × 900; Playwright `context.setOffline` ile bağlantı kesilir.

- **Sayaç.** `ayse` ile `/islerim/3`; service worker sayfayı yönetir. "Başlat": "· çalışıyor" ve "Duraklat"; teknisyen iş yanıtında `timer_running_since` dolu.
- **Çevrimdışı.** Bağlantı kesilir: bant "Çevrimdışısınız" ve "Bağlantı gerekiyor…". "Sarı · yakında", not "Ön balatalar 2 mm", bir fotoğraf, "Bulguyu kaydet": "Bulgu telefonda saklandı…". "Duraklat". `region "Gönderilmeyi bekleyen · 2"`: "Bulgu: Ön balatalar 2 mm · 1 fotoğraf … Bekliyor | Süre duraklatıldı · … Bekliyor". Sunucuda bulgu 0.
- **Yeniden açma.** Çevrimdışıyken sayfa yenilenir: iş başlığı ve "Gönderilmeyi bekleyen · 2" yeniden görünür.
- **Bağlantı geldi.** Bağlantı açılır: bekleyen listesi boşalır, bulgu listede; sunucuda bulgu tam 1.
- **Red.** Bağlantı kesilir, "Yeşil · sorun yok" bulgusu kuyruğa girer; danışman API ile işi Hasan'a atar; bağlantı açılır: "1 değişiklik gönderilemedi", "Reddedildi: İş emri başka bir teknisyene atandı ya da atama değişti.". "Telefondan sil" → "Sil": öğe kalkar; sunucuda bulgu yine 1.

## Tuzaklar

- Bağlantı varken bulgu doğrudan kaydedilir ve alan hataları formda görünür; yalnız ağ yokken kuyruğa girer.
- Ekrandaki iş, son eşitlemedeki bilgidir; danışmanın sonraki değişikliği bağlantı gelince görünür.
- Kabul fotoğrafları önbellekte değilse çevrimdışı görünmez.
- Çıkışta işlerin telefondaki kopyası silinir; kuyruktaki öğeler silinmez ve yalnız aynı teknisyen girince gönderilir.

## Erişilemeyenler

- Erişilemedi: gönderim sırasında bağlantının kopması ve aynı öğenin ikinci kez gelmesi. Neden: istek ortasında bağlantı kesmek sürücüyle güvenilir yapılamıyor. `tests/test_sync.py::test_apply_item_same_key_twice_one_effect` ve `syncQueue.test.ts` kapsar.
- Erişilemedi: iptalde ve atama değişince sayacın sunucuda durması ekranda. `test_reassign_and_cancel_pause_running_timer` kapsar.
- Erişilemedi: "Yeniden dene" ile kaydedilen öğe. Neden: sürüşte iş başka teknisyende kaldı. `JobSync.test.tsx` ve `test_apply_item_from_previous_assignment_rejected` kapsar.

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 10.12.2026 | İlk sürüm: 8 alt özellik ve sürme adımları çalışan uygulamadan (Chromium, çevrimdışı kip) yazıldı; erişilemeyen 3 yol |
