# Hazır paketler ve kontrol maddeleri

> **Durum:** v0.1 taslak · 10.12.2026 · UC-12: Ayarlar sekmesi, paket ve kontrol maddesi tanımı, iş emrine paket ekleme, bulguda kontrol maddesi ve hazır not
>
> Servis sahibi Ayarlar'ın "Paketler ve kontrol maddeleri" sekmesinde (S17c) hazır paketleri ve kontrol maddelerini tanımlar. Danışman aktif paketi iş emrine ekler: her paket kalemi ayrı bir kalem olur; Açık iş emrinde onaylı, sonra önerildi başlar (BR-09, BR-25). Teknisyen bulgu eklerken aktif kontrol maddesini ve maddenin hazır notunu seçer; teknisyen paket ve fiyat görmez.

## Alt özellikler

- `sekme`: `/ayarlar`, `tab "Paketler ve kontrol maddeleri"` (yalnız servis sahibi). Solda "Hazır paketler" ve seçili paketin ayrıntısı, sağda "Kontrol maddeleri".
- `paket-listesi`: her paket bir satır: ad, kalem özeti ("İşçilik 1 sa · Motor yağı 5W-30 4 lt"), "<toplam> · KDV dahil", pasifse "Pasif" çipi, `button "Pasifleştir"` / `"Etkinleştir"`, `button "<ad> paketini düzenle"`. Seçili satır `aria-pressed="true"`.
- `paket-ayrintisi`: "Paket: <ad>", `table "<ad> kalemleri"` (Kalem, Tür, Miktar, Birim fiyat, KDV), "Paket toplamı (KDV dahil)" ve onay kuralı notu.
- `paket-penceresi`: `dialog "Paket ekle"` / `"Paketi düzenle"`: `textbox "Paket adı"`, her kalem için iş emri kalem alanlarının aynısı (Kalem türü, Açıklama ya da Parça adı, Süre ya da Miktar, Birim, Saat ücreti ya da Birim fiyat, KDV oranı), `button "Kalem <n>'i kaldır"`, `button "Kalem ekle"`, "Vazgeç", "Kaydet". Sunucunun kalem hatası o kalemin alanının altına yazılır.
- `kontrol-maddeleri`: her madde `checkbox "<ad>"` (işaretli: açık), "Açık" ya da "Kapalı", `button "<ad> maddesini düzenle"`; `button "Madde ekle"` → `dialog "Madde ekle"` (`textbox "Madde adı"`, `textbox "Hazır notlar"`: her satır bir not). Kapalı madde yeni bulgularda görünmez.
- `is-emrine-paket`: iş emri sayfasındaki Kalemler bölümünde, kalem eklenebiliyorsa ve aktif paket varsa `combobox "Hazır paket"` ("<ad> · <toplam> KDV dahil") ve `button "Paketi ekle"`. Eklenen kalemler listede ayrı satırlardır; Açık'ta "Onaylandı", Teşhis'te "Önerildi".
- `bulguda-madde`: teknisyenin "Bulgu ekle" formunda, aktif madde varsa `combobox "Kontrol maddesi"` ("Seçilmedi" ve aktif maddeler) ve seçili maddenin hazır notları `group "Hazır notlar"` içinde çip olarak; çip notu doldurur. Kaydedilen bulguda "Kontrol maddesi: <ad>" yazar.

## Kullanıcı nasıl ulaşır

- Servis sahibi: Ayarlar → "Paketler ve kontrol maddeleri".
- Danışman: iş emri sayfası → Kalemler → "Hazır paket".
- Teknisyen: İşlerim → iş → "Bulgu ekle".

## Sürücüyle sürme

Ön koşullar: `demo_data`; danışman API ile dört araç kaydeder ve kabul açar (Golf 2026-0004 Açık, Honda 2026-0003 Ayşe'ye atanmış Teşhis). Masaüstü 1440 × 1000, teknisyen 390 × 1000.

- **Paket.** `yonetici` ile Ayarlar → "Paketler ve kontrol maddeleri" → "Paket ekle": ad "Periyodik bakım · benzinli"; kalem 1 işçilik "Periyodik bakım işçiliği", 1 saat, 1500; "Kalem ekle"; kalem 2 parça "Motor yağı 5W-30", 4 lt, 160; "Kaydet": satır "İşçilik 1 sa · Motor yağı 5W-30 4 lt", "2.568,00 ₺ · KDV dahil"; ayrıntı tablosu ve "Paket toplamı (KDV dahil) 2.568,00 ₺".
- **Kontrol maddeleri.** "Madde ekle": "Fren balataları ve diskler", hazır notlar "Balata 3 mm" ve "Disk çizik"; ikinci madde "Egzoz ve emisyon"; ikincinin kutusu kaldırılır: "Kapalı".
- **İş emrine paket.** `murat` ile `/is-emirleri/4` (Açık): "Hazır paket" → paket, "Paketi ekle": "Periyodik bakım işçiliği … Onaylandı", "Motor yağı 5W-30 4 lt 160,00 ₺ 768,00 ₺ … Onaylandı". `/is-emirleri/3` (Teşhis): aynı kalemler "Önerildi".
- **Bulguda madde.** `ayse` ile `/islerim/3`: "Sarı · yakında", "Kontrol maddesi" seçenekleri "Seçilmedi | Fren balataları ve diskler" (kapalı madde yok), madde seçilir, "Balata 3 mm" çipi notu doldurur, fotoğraf, "Bulguyu kaydet": bulguda "Kontrol maddesi: Fren balataları ve diskler". Teknisyen ekranında "₺" yok; `GET /api/packages` 403.

## Tuzaklar

- Kutuyu işaretlemek sunucu yanıtından sonra değişir; sürücü `check` yerine `click` ve "Açık"/"Kapalı" metnini bekler.
- Paket düzenlenince eklenmiş iş emri kalemleri değişmez; yeni eklemeler yeni kalemleri alır.
- Paket kalemlerinin fiyatı varsayılandır; iş emrindeki önerilen kalem sonra düzenlenebilir.

## Erişilemeyenler

- Erişilemedi: sınır dışı kalem fiyatının satır hatası arayüzde. Neden: sürüşte geçerli değerler girildi. `Packages.test.tsx` ve `tests/test_catalog.py::test_sinir_disi_kalem_alan_hatasi_sirasiyla` kapsar.
- Erişilemedi: sıra sürükle-bırak. Neden: kodlanmadı; maddeler eklenme sırasıyla listelenir.

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 10.12.2026 | İlk sürüm: 7 alt özellik ve sürme adımları çalışan uygulamadan (Chromium) yazıldı; erişilemeyen 2 yol |
