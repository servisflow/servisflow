# Tasarım sistemi · Aşama 0: Envanter ve kapsam

> Kaynak: FigJam süreç board'u · Tasarım sistemi · Aşama 0 (node 40:3275)

10 detaylı ekran ve 12 taslaktaki her öğe listelendi; kaç ekranda geçtiği ve sisteme girip girmeyeceği karara bağlandı. Kanıtlar en altta. Kütüphane ayrı bir Figma dosyası; adlar İngilizce, belgeler Türkçe.

Kütüphane (v0.1): https://www.figma.com/design/BdpNT5gP7u1E4O9a1sg0qn

## Arayüz envanteri

| Öğe | Tür | Geçtiği ekranlar | Ekran | Şu anki hali | Karar | Not |
|---|---|---|---|---|---|---|
| Renk token'ları | Temel | Tümü | 10 | Var | Sisteme al | Adlar İngilizce ve anlam odaklı olacak |
| Tipografi | Temel | Tümü | 10 | Var | Sisteme al | Inter geçici; ölçek sm / md / lg |
| Boşluk ve köşe | Temel | Tümü | 10 | Var | Sisteme al | |
| Gölge (elevation) | Temel | S1, S2, S4, S6 | 4 | Var (3 seviye) | Sisteme al | 2 seviye yeterli |
| İkonlar | Temel | Tümü | 10 | 24 elle SVG | Sisteme al | Lucide kütüphanesine bağlanacak |
| Boyut ve kenar kalınlığı | Temel | Tümü | 10 | Yok | Ekle | Kontrol 32/40/48, ikon 16/20/24 |
| Z-index ve opaklık | Temel | S2 | 1 | Yok (karartma elle %40) | Ekle | Pencere, alt sayfa ve toast için |
| Hareket (motion) | Temel | Prototip | — | Yok | Ekle | Süre ve hızlanma eğrisi |
| Kırılma noktaları ve ızgara | Temel | — | — | Yok | Ekle | Telefon, tablet, masaüstü |
| İçerik kuralları | Temel | Tümü; S9, S10 müşteri dili | 10 | Yok | Ekle | Terim sözlüğü; ₺, tarih, saat, plaka |
| Buton | Bileşen | S1–S10 | 10 | Var | Sisteme al | Eksik: hover, pressed, focus, loading |
| İkon buton | Bileşen | S1, S8, S9, S10 | 4 | Elle | Sisteme al | |
| Metin alanı | Bileşen | S4, S6, S8 | 3 | Var | Sisteme al | Eksik: disabled, read-only |
| Çok satırlı alan | Bileşen | S4, S8 | 2 | Elle | Sisteme al | |
| Seçim kutusu (select) | Bileşen | S1, S8 | 2 | Taklit (çip, metin alanı) | Sisteme al | |
| Tarih ve saat alanı | Bileşen | S4, S6 | 2 | Taklit (metin alanı) | Sisteme al | |
| Onay kutusu | Bileşen | S4, S6 | 2 | Elle | Sisteme al | |
| Seçim grubu (segmented) | Bileşen | S1, S4, S6, S7 | 4 | Elle, her seferinde | Sisteme al | En net aday |
| Sekmeler | Bileşen | S2, S3 | 2 | Elle, 2 farklı stil | Sisteme al | Tek stil seçilecek |
| Çip / etiket | Bileşen | S1, S4, S5, S6, kalem satırı | 5 | Elle, 5 farklı biçim | Sisteme al | Tek bileşende birleşecek |
| Durum rozeti | Bileşen | S1, S2, S3, S5, S6 | 5 | Var | Sisteme al | |
| Onay durumu | Bileşen | S5 | 1 | Var | Sisteme al | Tek ekranda ama ürünün dili |
| Bulgu göstergesi | Bileşen | S3, S5, S8, S9 | 4 | Var | Sisteme al | |
| Plaka | Bileşen | S1, S3–S10 | 9 | Var | Sisteme al | |
| Fotoğraf kutusu | Bileşen | S4, S8, S9 | 3 | Var | Sisteme al | Durumlar: boş, çekildi, hasar |
| Kart (kap) | Bileşen | S3–S6, S8–S10 | 7 | Elle | Sisteme al | |
| Tablo | Bileşen | S3, S5, S6 | 3 | Elle | Sisteme al | Kalem satırı bunun üstüne kurulur |
| Anahtar-değer satırı | Bileşen | S5, S6, S10 | 3 | Elle | Sisteme al | Özet ve tutar satırları |
| Uyarı bandı | Bileşen | S4, S6 | 2 | Elle | Sisteme al | Açık bulgu 10: hata durumları |
| Toast | Bileşen | — | 0 | Yok | Sisteme al | Açık bulgu 1: onay gönderildi |
| Boş durum | Bileşen | — | 0 | Yok | Sisteme al | Boş pano kolonu, boş liste |
| Pencere (dialog) | Bileşen | S2 | 1 | Elle | Sisteme al | |
| Alt sayfa (bottom sheet) | Bileşen | — | 0 | Yok | Sisteme al | Açık bulgu 13: imza adımı |
| Adımlar (stepper) | Bileşen | S5, S10, W8 | 3 | Elle, 2 yönde | Sisteme al | Durum diyagramının görsel karşılığı |
| Avatar | Bileşen | S1 | 1 | Elle | Bekle | Yalnız üst çubukta |
| Süre sayacı | Bileşen | S7 | 1 | Elle | Bekle | Teknisyen testinden sonra |
| İş kartı | Desen | S1, S2, S7 | 3 | Var | Desen | Danışman ve teknisyen içeriği ayrı |
| Kalem satırı | Desen | S5 | 1 | Var | Desen | |
| Onay kalemi | Desen | S9 | 1 | Var | Desen | Testten sonra değişebilir |
| Bulgu satırı | Desen | S5 | 1 | Elle | Desen | |
| Bulgu renk seçici | Desen | S8 | 1 | Elle | Desen | |
| Arama sonucu satırı | Desen | S2 | 1 | Elle | Desen | |
| Zaman çizelgesi | Desen | S5, S10 | 2 | Elle | Desen | Adımlar bileşeninden türetilir |
| Kapanış kontrol listesi | Desen | S6 | 1 | Elle | Desen | |
| Masaüstü panel | Şablon | S1–S6 | 6 | Var | Şablon | 1280 px altında kenar çubuğu daralır |
| Personel mobil | Şablon | S7, S8 | 2 | Elle (alt menü) | Şablon | Tablette iki kolon |
| Müşteri sayfası | Şablon | S9, S10 | 2 | Elle | Şablon | Geniş ekranda ortada, en fazla 480 px |
| Atölye panosu (bütünü) | Ekran | S1 | 1 | — | Dışarıda | Ekrana özgü |
| Yönetici panosu öğeleri | Ekran | W7 | taslak | — | Bekle | Detaylı tasarım yok |
| Kurulum listesi | Desen | W8 | taslak | — | Bekle | Detaylı tasarım yok |
| Koyu tema | Temel | — | — | — | Dışarıda | |

## v0.1 kapsamı

- Temeller: 10 grup (5'i var, 5'i eklenecek)
- Bileşenler: 24 (7'si var, 14'ü elle ya da taklitle yapılmış, 3'ü hiç yok)
- Desenler: 8 · Şablonlar: 3
- Bekleyen: avatar, süre sayacı, yönetici panosu öğeleri, kurulum listesi
- Dışarıda: atölye panosunun bütünü, koyu tema, animasyon kütüphanesi
- Kararlar: görsel kimlik testten sonra (renk ve font değerleri geçici) · ikonlar Lucide · ekranlar responsive · kütüphane ayrı dosya · adlar İngilizce, belgeler Türkçe

## İsimlendirme kuralları

- Token: kategori / rol / varyant / durum. Son parça her zaman açık yazılır: `color/bg/brand/default`, `color/bg/brand/hover`, `color/border/input/focus`
- İsimde renk değil anlam: `finding/urgent` doğru, `finding/kirmizi` yanlış
- Kodda önek: `--sf-color-bg-brand-default` (sf = ServisFlow)
- Koleksiyonlar: Primitives · Color (mod: Light) · Dimension (boşluk, boyut, köşe, kenar) · Elevation · Motion · Layout
- Yazı stilleri: display/md, heading/lg, heading/md, heading/sm, body/lg, body/md, body/sm, label/sm, plate/md
- Bileşen: İngilizce PascalCase (`StatusBadge`). Desenler `Pattern/…`, şablonlar `Template/…`
- Özellikler: variant, size (sm / md / lg), state (default / hover / pressed / focus / disabled / loading / error), showIcon, label, icon
- Katmanlar rol adıyla (label, icon, hint); "Frame 123" gibi ad kalmaz
- Açıklamalar, kullanım kuralları ve belgeler Türkçe

## Ad eşlemesi: belge (Türkçe) → Figma ve kod (İngilizce)

| Belgede | Figma / kod |
|---|---|
| Buton | Button |
| İkon buton | IconButton |
| Metin alanı | TextField |
| Çok satırlı alan | TextArea |
| Seçim kutusu | Select |
| Tarih ve saat alanı | DateTimeField |
| Onay kutusu | Checkbox |
| Seçim grubu | SegmentedControl |
| Sekmeler | Tabs |
| Çip | Chip |
| Durum rozeti | StatusBadge |
| Onay durumu | ApprovalBadge |
| Bulgu göstergesi | FindingIndicator |
| Plaka | LicensePlate |
| Fotoğraf kutusu | PhotoTile |
| Kart | Card |
| Tablo | Table |
| Anahtar-değer satırı | KeyValueRow |
| Uyarı bandı | Banner |
| Toast | Toast |
| Boş durum | EmptyState |
| Pencere | Dialog |
| Alt sayfa | BottomSheet |
| Adımlar | Stepper |
| İş kartı | Pattern/WorkOrderCard |
| Kalem satırı | Pattern/LineItemRow |
| Onay kalemi | Pattern/ApprovalItem |
| Masaüstü panel | Template/DesktopShell |

## Durum değerleri (token ve kodda)

| Grup | Belgede | Değer |
|---|---|---|
| İş emri | Açık / Teşhis / Onay bekliyor / İşlemde | `open` / `diagnosis` / `awaiting-approval` / `in-progress` |
| İş emri | Parça bekliyor / Teslime hazır / Teslim edildi / İptal | `awaiting-parts` / `ready` / `delivered` / `cancelled` |
| Kalem onayı | Önerildi / Onaylandı / Ertelendi / Reddedildi | `proposed` / `approved` / `deferred` / `declined` |
| Bulgu | Sorun yok / Yakında / Hemen | `ok` / `soon` / `urgent` |
| Örnek token | Onay bekliyor rozetinin zemini | `color/status/awaiting-approval/bg` |

## Kanıt: elle yapılmış ve tutarsız öğeler

Tasarım dosyasından kesitler (v0 ekranları).

**Çip / etiket: 5 farklı biçim**

![Çip / etiket: 5 farklı biçim](kanit/cip-bicimleri.png)

**Sekmeler: 2 farklı stil**

![Sekmeler: 2 farklı stil](kanit/sekme-stilleri.png)

**Seçim grubu: 4 ekranda elle yapıldı**

![Seçim grubu: 4 ekranda elle yapıldı](kanit/secim-grubu.png)

**Elle yapılmış diğer öğeler**

![Elle yapılmış diğer öğeler](kanit/elle-yapilan-ogeler.png)
