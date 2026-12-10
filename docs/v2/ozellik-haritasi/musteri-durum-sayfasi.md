# Müşteri durum sayfası ve teslim özeti

> **Durum:** v0.2 taslak · 10.12.2026 · UC-09 fatura PR'ı: teslim özetinde gönderilmiş faturanın PDF bağlantısı; önceki: Durum linki, durum sayfası, karar sayfası, teslim özeti, linkin 30 günü
>
> İş emrinin tek müşteri linki (BR-11) iş emrinin durumuna göre üç sayfadan birini açar. Onay bekleyen kalem varsa karar sayfası (S9, [ek-is-onayi](ek-is-onayi.md)). Teslim edilmemiş iş emrinde durum sayfası (S10): durum adımları, tahmini teslim, onaylanan ve ertelenen işler, sonraki bakım. Teslimden sonra 30 gün teslim özeti (S22): yapılan işler, toplam, ödeme durumu, sonraki bakım ve fatura bilgisi. Sayfada müşterinin telefonu, iç not ve personel adı yoktur.

## Alt özellikler

- `durum-linki`: danışman iş emri sayfasının Özet kartında link yoksa `button "Durum linki"`, link varsa `button "Linki göster"` ile `dialog "Müşteri linki"`ni açar. Link yoksa üretilir; durum değişmez. Mesaj "Merhaba, <servis> olarak <plaka> plakalı aracınızın durumunu buradan izleyebilirsiniz: <link>" (FR-29, K2).
- `durum-sayfasi`: teslim edilmemiş ve kararı beklenmeyen iş emrinde başlık durumu müşteri diliyle yazar ("Aracınız teslim alındı", "Ustamız aracınızı inceliyor", "Onayınız bekleniyor", "Aracınız işlemde", "Parça bekleniyor", "Aracınız teslime hazır"). "Tahmini teslim: <zaman>", `group "Aracınızın durumu"` (5 adım: Kabul edildi, Ustamız inceliyor, Onayınız bekleniyor, İşlemde, Teslime hazır; "Adım <n> / 5"), "Onayladığınız işler" (KDV dahil toplamla), "Ertelediğiniz işler" ve aracın son fişinden "Sonraki bakım".
- `karar-sayfasi`: onay bekleyen kalem varsa aynı link karar sayfasını verir ([ek-is-onayi](ek-is-onayi.md)).
- `teslim-ozeti`: teslimden sonra `heading "Aracınız teslim edildi"`, "Teslim: <zaman>", "Yapılan işler" (kalemler ve "Toplam (KDV dahil)"), "Ödeme" (Durum: KT-4 metni, Ödenen, Kalan), "Ertelediğiniz işler", "Sonraki bakım: <km> ya da <tarih>, hangisi önce gelirse." ve fatura gönderilmemişse "Faturanız hazırlanıyor. Hazır olunca bu sayfadan açabilirsiniz.", gönderilmişse `heading "Fatura"` ve `link "Faturayı aç (PDF)"` ([fatura](fatura.md)). Onay düğmesi yoktur; linkten karar 404 alır (BR-11, 3a).
- `sure`: link teslimden sonra 30 gün açıktır; 31. günde ve iptal edilmiş iş emrinde yalnız genel mesaj ve servis telefonu ([ek-is-onayi](ek-is-onayi.md) `gecersiz-link`).

## Kullanıcı nasıl ulaşır

- Danışman: iş emri sayfası, Özet kartında "Durum linki" ya da "Linki göster"; mesajı WhatsApp'ta açar ya da kopyalar.
- Araç sahibi: mesajdaki link (giriş yok).

## Sürücüyle sürme

Ön koşullar: `demo_data`; danışman API ile dört araç kaydeder ve kabul açar; Ford Focus'ta (2026-0002) onay ister; Toyota Auris'i (2026-0001) Teslime hazır'a getirir, durum linkini alır ve iş emrini kapatır (çıkış km 84.300, sonraki bakım 99.300 km ya da 10.06.2027). Telefon 360 × 800, masaüstü 1440 × 1000.

- **Teslim özeti.** Toyota linki: "Aracınız teslim edildi", "Teslim: <zaman>", "Yapılan işler" "Kontrol ve teşhis 1.800,00 ₺", "Yağ ve filtre seti 2.880,00 ₺", "Toplam (KDV dahil) 4.680,00 ₺"; "Ödeme" "Durum Ödenmedi", "Ödenen 0,00 ₺", "Kalan 4.680,00 ₺"; "Sonraki bakım: 99.300 km ya da 10.06.2027, hangisi önce gelirse."; "Bilgi: Faturanız hazırlanıyor. …". Onay düğmesi yok; 360 px'te yatay taşma yok.
- **Karar sayfası.** Ford linki: "Merhaba …" ve iki `button "Onayla: …"`.
- **Durum linki ve durum sayfası.** `murat` ile `/is-emirleri/3` (Honda Civic, Teşhis), `click --role button --name "Durum linki"`: pencerede "… aracınızın durumunu buradan izleyebilirsiniz: <link>". Link telefonda: "Ustamız aracınızı inceliyor", "Tahmini teslim: <zaman>", "Adım 2 / 5 Ustamız inceliyor", "Onayladığınız işler" "Kontrol ve teşhis 1.800,00 ₺", "Toplam (KDV dahil) 1.800,00 ₺".

## Tuzaklar

- Durum sayfasında önerilen ama onay istenmemiş kalem görünmez; fiyatı kesin değildir.
- Karar verildikten hemen sonra sayfa teşekkür notunu karar sayfasında gösterir; yenilenince durum sayfası gelir.

## Erişilemeyenler

- Erişilemedi: teslimden 30 ve 31 gün sonrası. Neden: çalışan uygulamada saat ileri alınamaz. `tests/test_approvals.py::test_teslimden_sonra_30_gun_ozet_acik_karar_kapali` (29, 30, 31 gün) kapsar.

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 10.12.2026 | İlk sürüm: 5 alt özellik ve sürme adımları çalışan uygulamadan (Chromium) yazıldı; erişilemeyen 2 yol |
| v0.2 | 10.12.2026 | UC-09 fatura PR'ı: teslim özetinde fatura bağlantısı; fatura PDF'i artık erişilebilir ve [fatura](fatura.md)'da sürülür |
