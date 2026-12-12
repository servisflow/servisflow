# Raporlar ve yönetici panosu

> **Durum:** v0.1 taslak · 10.12.2026 · UC-10: dönem seçimi, sayı kartları, günlük ciro, teknisyen yükü, geciken işler, açık bakiyeler, telefon genişliği ve rol denetimi
>
> Servis sahibi menüde "Raporlar"ı açar (S12; telefonda aynı sayfa S12m düzeninde). Seçilen dönemde ciro, teslim sayısı, ortalama teslim süresi ve ek iş onay oranı; bugünün durumu olarak açık ve geciken iş emri, teknisyen yükü ve açık bakiye görünür. Bütün sayılar kayıtlardan hesaplanır; hiçbiri saklanmaz (BR-27). Danışman ve teknisyen raporu açamaz.

## Alt özellikler

- `donem`: `radiogroup "Dönem"` (Bugün, Bu hafta, Bu ay; varsayılan Bu hafta, pazartesiden pazara), aralık metni ("07.12.2026 – 13.12.2026 · son güncelleme HH:MM") ve `button "Yazdır"`.
- `kartlar`: "Ciro · onaylı kalemler (KDV dahil)" (tutar; "<Dönem> teslim edilen <n> iş emri · önceki dönem <tutar>"), "Açık iş emri" (sayı; `link` `/is-emirleri`'ye gider), "Geciken iş emri" ("<n> gecikti"; 0'dan büyükse kırmızı ve uyarı simgesi), "Ortalama teslim süresi" ("1,8 gün", "2 sa 30 dk", "< 1 dk"; teslim yoksa "—" ve "Bu dönemde teslim yok"), "Ek iş onay oranı" ("%50" ve "Karar verilen <n> kalemden <a> onaylandı, <d> ertelendi"; karar yoksa "—" ve "Bu dönemde müşteri kararı yok"), "Tahsil edilecek" (tutar; "<n> iş emri · en eskisi <g> gün"; 0'dan büyükse sarı ve uyarı simgesi).
- `gunluk-ciro`: `region "Günlük ciro"`: günde bir çubuk; 7 güne kadar her çubuğun üstünde tutar, altında gün adı ("Pzt" … "Paz"); ayda tutar ve tarih ekran okuyucu için metin olarak durur.
- `teknisyen-yuku`: `region "Teknisyen iş yükü"`: aktif teknisyen başına "<n> iş · <saat> sa" (onaylı işçilik), en çok işi olan önce; atanmamış açık iş emri varsa son satır "Atanmamış · <n> iş teknisyen bekliyor"; `link "Atölye panosunu aç"`.
- `geciken-isler`: `table "Geciken işler"` (Plaka, Durum, Söz verilen, Gecikme); yoksa "Geciken iş yok.".
- `acik-bakiyeler`: `table "Açık bakiyeler"` (Müşteri → müşteri kartı, İş emri → teslim ekranı, Kalan, Gün); yoksa "Açık bakiye yok.".
- `durumlar`: yüklenirken "Rapor hesaplanıyor…"; hata "Rapor hesaplanamadı" ve `button "Yeniden dene"`; dönemde teslim, açık iş ve açık bakiye yoksa "Bu dönem için veri yok" ve "Atölye panosunu aç".

## Kullanıcı nasıl ulaşır

- Servis sahibi: menüde "Raporlar" (`/raporlar`). Danışmanın ve teknisyenin menüsünde yoktur; `/api/reports/dashboard` 403 verir.

## Sürücüyle sürme

Ön koşullar: `demo_data`; danışman API ile dört araç kaydeder ve kabul açar, Toyota Auris'i (2026-0001) kapatır (4.680,00 ₺), Ford Focus'ta (2026-0002) telefonla bir kalemi onaylar, birini erteler. Masaüstü 1440 × 1000, telefon 360 × 800.

- **Bu hafta.** `yonetici` ile `/raporlar`: "07.12.2026 – 13.12.2026 · son güncelleme …"; "Ciro … 4.680,00 ₺ / Bu hafta teslim edilen 1 iş emri · önceki dönem 0,00 ₺", "Açık iş emri 3", "0 gecikti", "Ek iş onay oranı %50 / Karar verilen 2 kalemden 1 onaylandı, 1 ertelendi", "Tahsil edilecek 4.680,00 ₺ / 1 iş emri · en eskisi 0 gün" (sarı). Günlük ciroda yalnız perşembe çubuğu 4.680,00 ₺. Teknisyen yükü "Ayşe Örnek 1 iş · 1 sa", "Hasan Örnek 1 iş · 2 sa", "Atanmamış 1 iş teknisyen bekliyor". Açık bakiyeler "Aylin Er · #2026-0001 · 4.680,00 ₺ · 0".
- **Bu ay ve Bugün.** "Bu ay": "01.12.2026 – 31.12.2026", 31 çubuk. "Bugün": "10.12.2026 · son …", ciro 4.680,00 ₺.
- **Telefon.** 360 px'te kartlar iki sütun, yatay taşma yok.
- **Rol.** `murat` (danışman) ile `GET /api/reports/dashboard`: 403; menüde "Raporlar" yok.

## Tuzaklar

- Açık iş, geciken iş, teknisyen yükü ve açık bakiye dönemden bağımsızdır; bugünün durumudur.
- Teknisyen satırındaki saat onaylı işçilik kalemlerinin toplamıdır, kayıtlı çalışma süresi değildir (süre sayacı BR-24 henüz yok).
- Yalnız "Açık iş emri" kartı listeye gider; diğer kartların bağlantısı yoktur.

## Erişilemeyenler

- Erişilemedi: geciken işin tablo satırı. Neden: demo verisindeki söz zamanları gelecektedir. `tests/test_reports.py::test_acik_geciken_is_ve_teknisyen_yuku` ve `ReportsPage.test.tsx` kapsar.
- Erişilemedi: boş dönem ve hata durumu. Neden: demo verisinde teslim ve açık iş var; sunucu hatası üretilemez. `ReportsPage.test.tsx` kapsar.
- Erişilemedi: iki tarih seçerek aralık. Neden: Figma S12'de yalnız Bugün, Bu hafta ve Bu ay vardır; API iki tarihi alır.

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 10.12.2026 | İlk sürüm: 7 alt özellik ve sürme adımları çalışan uygulamadan (Chromium) yazıldı; erişilemeyen 3 yol |
