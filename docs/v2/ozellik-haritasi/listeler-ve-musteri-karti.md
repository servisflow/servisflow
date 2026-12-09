# Listeler ve müşteri kartı

> **Durum:** v0.1 taslak · 10.12.2026 · UC-11 PR'ı: iş emri, araç ve müşteri listeleri, süzgeçler, sayfalama, boş durum, müşteri kartı, izin değişimi ve geçmişi, teknisyenin erişimi sürülür
>
> Danışman ve servis sahibi yan menüden İş emirleri (S14), Araçlar (S15) ve Müşteriler (S16) listelerini açar. Listeler sayfalıdır (20 satır), aramayla ve süzgeçlerle daralır. Satır ilgili sayfayı açar; müşteri adı müşteri kartını (S16b) açar. Kartta müşteri bilgisi, izinler, araçlar, iş emirleri ve açık bakiye vardır.

## Alt özellikler

- `menu`: `navigation "Ana menü"` masa personeline "Atölye panosu", "İş emirleri", "Araçlar", "Müşteriler" (servis sahibine ayrıca "Ayarlar") bağlantılarını verir. Teknisyende bu bağlantılar yoktur.
- `is-emirleri`: `table "İş emirleri"` sütunları İş emri (bağlantı), Araç (plaka ve araç), Müşteri (bağlantı), Durum, Açılış, Toplam, Kalan, Ödeme. Teslim edilmiş ve iptal edilmiş iş emirleri de listelenir; en yeni önce gelir.
- `suzgecler`: "Plaka, müşteri ya da telefon" araması, `combobox "Durum"`, `combobox "Ödeme"` (Tutar yok, Ödenmedi, Kısmi ödendi, Ödendi; KT-4), "Açılış başı" ve "Açılış sonu" (İstanbul günü). Süzgeç değişince sayfa 1'e döner.
- `sayfalama`: `navigation "Sayfalama"` "<n> kayıt · Sayfa <s> / <son>" yazar; "Önceki" ilk sayfada, "Sonraki" son sayfada kapalıdır.
- `bos-durum`: süzgeçlere uyan kayıt yoksa `heading "Süzgeçlere uyan iş emri yok."` (araçta "Aramaya uyan araç yok.", müşteride "Aramaya uyan müşteri yok.").
- `araclar`: `table "Araçlar"` Plaka (`link "Araç kartı <plaka>"`), Araç, Sahibi (bağlantı), Son km, Açık iş emri (numara ve durum), Son ziyaret.
- `musteriler`: `table "Müşteriler"` Müşteri (bağlantı), Tür, Telefon (maskeli), Araç, Açık iş, Bakiye.
- `musteri-karti`: "Müşteri bilgisi" formu (Ad soyad, Telefon, "İletişim izni (servis bilgilendirmesi)", "Kampanya izni (İYS)", `button "Kaydet"`), "Bakiye" kartı (Açık bakiye, Tür, iki iznin değeri ve zamanı, Müşteri kaydı), "Araçlar", "İş emirleri" tablosu (Kalan ve ödeme durumuyla) ve izin değiştiyse "İzin geçmişi". Açık bakiye müşterinin iş emri bakiyelerinin toplamıdır (FR-22).
- `izin`: izin değişince yeni değer ve zamanı kaydedilir, "İzin geçmişi" "<izin>: verildi · <zaman>" ya da "geri alındı" yazar; eski değer geçmişte kalır (UC-11 4a). Geçersiz telefon alanın altında "Telefon 5 ile başlayan 10 haneli bir numara olmalıdır." alır (BR-06).
- `yetki`: teknisyen liste ve müşteri kartı yollarına 403 alır.

## Kullanıcı nasıl ulaşır

- Masa personeli: yan menüden İş emirleri, Araçlar, Müşteriler; listelerdeki müşteri adından müşteri kartı.

## Sürücüyle sürme

Ön koşullar: `demo_data` ile servis ve personel; danışman (`murat`) API ile dört araç kaydeder, kabul açar, iki iş emrine teknisyen atar, Ford Focus'ta (16 TNS 554) onay ister ve Toyota Auris'i (06 KLM 913) Teslime hazır'a getirir. Tarayıcı 1440 × 1000.

- **Menü.** `murat` ile gir. `text --role navigation --name "Ana menü"`: "Atölye panosu", "İş emirleri", "Araçlar", "Müşteriler".
- **İş emirleri.** "İş emirleri" bağlantısı: `table "İş emirleri"` 4 satır, "4 kayıt · Sayfa 1 / 1". `select --label Durum --value "Onay bekliyor"`: "1 kayıt · Sayfa 1 / 1", satır "2026-0002 · 16 TNS 554 · Ford Focus 2015 · Derya Ak · Onay bekliyor · <açılış günü> · 1.800,00 ₺ · 1.800,00 ₺ · Ödenmedi". Durum "Hepsi", `select --label Ödeme --value Ödendi`: `heading "Süzgeçlere uyan iş emri yok."`.
- **Araçlar.** "Araçlar" bağlantısı: 6 satır. `fill --label "Plaka, müşteri ya da telefon" --value "16 tns"`: "1 kayıt · Sayfa 1 / 1", satır "16 TNS 554 · Ford Focus 2015 · Derya Ak · 84.260 km · 2026-0002 Onay bekliyor · <gün>".
- **Müşteriler ve kart.** "Müşteriler" bağlantısı: 6 satır. `click --role link --name "Derya Ak"`: kartta "Açık bakiye 1.800,00 ₺". "Kampanya izni (İYS)" işaretlenir, "Kaydet": "Müşteri bilgisi kaydedildi." ve "İzin geçmişi"nde "Kampanya izni: verildi · <zaman>".
- **Dar ekran.** 360 px'te `/is-emirleri`: sayfada yatay taşma yok; tablo kendi kabında kayar.
- **Teknisyen.** `hasan` ile gir: menüde listeler yok; `GET /api/lists/work-orders` 403.

## Tuzaklar

- Süzgeçler istek başına sorgu dizesine yazılır (`?page=1&paid=partial`); boş süzgeç gönderilmez.
- Tablo dar ekranda kendi kabında yatay kayar; sayfanın kendisi taşmaz.

## Erişilemeyenler

- Erişilemedi: 20'den çok kayıtla ikinci sayfa. Neden: demo verisinde 6 kayıt var. `tests/test_lists.py::test_sayfa_sinirlari` ve ön yüz testi "satırlar, ödeme durumu ve süzgeçle yeniden okuma" kapsar.
- Erişilemedi: müşteri kartında TCKN ya da VKN. Neden: alıcının vergi kimliği UC-09'un fatura kısmıyla gelir.

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 10.12.2026 | İlk sürüm: 10 alt özellik ve sürme adımları çalışan uygulamadan (Chromium) yazıldı; erişilemeyen 2 yol |
