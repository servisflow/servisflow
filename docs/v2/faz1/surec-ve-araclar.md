# Faz 1 · Süreç, araçlar ve plan

> **Durum:** v0.4 taslak · 06.12.2026 · kodlama sırasına UC-08 – UC-14 eklendi · ekip incelemesi bekliyor

## 1. Teknoloji yığını

Arka uç v1'in Python yığınını sürdürür; arayüz Streamlit yerine React ile yazılır (karar ve gerekçe: [mimari-ve-kararlar.md](../faz3/mimari-ve-kararlar.md)). Sürümler `requirements.txt`, `requirements-dev.txt` ve `frontend/package-lock.json` dosyalarında sabitlenir.

| Katman | Teknoloji | Gerekçe |
|---|---|---|
| Arka uç dili | Python 3.11 | v1'den; iş kuralları ve kalite araçları aynı kalır |
| API | FastAPI, Pydantic | Girdi doğrulaması şemayla; OpenAPI belgesi kendiliğinden üretilir |
| Veritabanı ve ORM | SQLite, SQLAlchemy 2 | Tek servis kurulumu (K1) için yeterli; ORM ile parametreli sorgu (v1 ADR-002) |
| Parola | Argon2id (`argon2-cffi`) | v1'den |
| Saat dilimi | `tzdata` | İstanbul günü hesabı her ortamda aynı |
| Rastgele anahtar | Python `secrets` (standart kütüphane) | Müşteri linki ve oturum anahtarları |
| Fotoğraf işleme | Pillow | Biçim denetimi ve meta veri temizliği (ADR-012) |
| Ön yüz | React, TypeScript, Vite | Tasarım sisteminin bileşenleri koda birebir taşınır; telefon ve tablet ekranları duyarlı web |
| Ön yüz stilleri | CSS değişkenleri ve CSS Modules | Tasarım sistemi token'ları CSS değişkeni olur (`--sf-color-…`); ek stil çatısı yok |

**Kalite araçları:**

- *Arka uç:* pytest ve pytest-cov (test ve kapsama), black ve flake8 (biçim ve stil), bandit (kod güvenliği), pip-audit (bağımlılık açıkları), radon ve xenon (McCabe), import-linter (katman sınırları), Hypothesis (özellik tabanlı test).
- *Ön yüz:* TypeScript katı modu, ESLint (`complexity` kuralı dahil) ve Prettier, Vitest ve Testing Library (bileşen testleri ve kapsama), `npm audit` (bağımlılık açıkları), stylelint (token kullanımı).
- *Sistem doğrulaması:* Playwright tabanlı sürücü ve özellik haritası; erişilebilirlik için axe-core ([doğrulama çerçevesi](../faz2/dogrulama-cercevesi.md)).
- *Biçimsel doğrulama:* TLA+ modeli (iş emri durumları ve ek iş onayı).
- *CI:* GitHub Actions.

**Tasarım ve belge araçları:** FigJam (süreç board'u), Figma (ekranlar, prototip ve ServisFlow DS kütüphanesi v0.1), Mermaid (diyagramlar depoda metin olarak). Bağlantılar [docs/v2/README.md](../README.md)'de.

**Yayın:** Arka uç, ön yüzün derlenmiş dosyalarını da sunan tek bir uygulama olarak yayınlanır (ADR-017). Hangi bulut ortamında yayınlanacağı Faz 4 kararıdır; v1'de kullanılan Streamlit Community Cloud bu yapıyı çalıştıramaz.

## 2. Mimari ön kabul

Katmanlı yapı v1'deki gibidir; Streamlit ekranlarının yerini bir API katmanı ve ayrı bir ön yüz alır:

```text
src/servisflow/api/         FastAPI uç noktaları; yalnız services'i çağırır, iş kuralı yok
src/servisflow/services/    İş kuralları, yetki denetimi, durum geçişleri; web çatısını içe aktarmaz
src/servisflow/repository/  SQLAlchemy modelleri ve sorgular; iş kuralı yok
frontend/src/components/    Tasarım sistemi bileşenleri (StatusBadge, LicensePlate, …)
frontend/src/pages/         Ekranlar; yalnız API istemcisini çağırır
```

v1'in mimari karar kayıtları (v1 Faz 3 Raporu, Bölüm 2.2) iş kuralları için geçerlidir. Arayüze bağlı olanlar (hata gösterimi, oturum) ve v2'nin yeni kararları [mimari-ve-kararlar.md](../faz3/mimari-ve-kararlar.md)'dedir. Özetle:

- **Yetki denetimi servis katmanındadır.** Ön yüzde bir düğmeyi gizlemek yetmez; her servis fonksiyonu rolü ve kaydın sahipliğini denetler (NFR-04).
- **Müşteri onay sayfası aynı uygulamadadır.** Ön yüzde oturum istemeyen bir sayfa, arka uçta yalnız link anahtarıyla çalışan ayrı bir API yolu.
- **Fotoğraflar veritabanında, meta verisi temizlenerek saklanır** (ADR-012).

## 3. Çalışma süreci

### 3.1. Aşamalar

1. **UX süreci (tamamlandı):** Keşif → Tanımlama → Yapı → Tasarım → Doğrulama → Tasarım sistemi v0.1. Çıktıları `docs/v2/` altındaki UX klasörlerinde.
2. **Ders fazları:** Her faz bir önceki fazın gözden geçirilmesiyle başlar; faz sonunda belge kapısından geçilir.

### 3.2. İş takibi

Scrumban, v1'deki GitHub Projects panosuyla: `Backlog → Ready → In Progress → Review → Done`. v2 işleri `v2` etiketiyle ayrılır. Her use case bir GitHub issue'sudur.

### 3.3. Dal ve PR akışı

| Dal | Amaç |
|---|---|
| `main` | Korumalı. v1'in son hâli `v1.0-streamlit` etiketiyle işaretli. |
| `v2` | v2'nin birleşme dalı. CI `kalite` işi bu dalda da çalışır. |
| İş dalları | `v2`'den açılır. Use case için `uc-0X-kisa-ad`, belge için kısa açıklayıcı ad (ör. `v2-faz1-gereksinimler`). |

Her değişiklik: iş dalı → PR (`v2`'ye) → CI yeşil → PR'ı açan dışında bir ekip üyesinin onayı → birleştirme. v2 tamamlanınca `v2` → `main` sürüm PR'ı açılır. `v2` dalı için de `main`'deki koruma kuralının açılması önerilir.

### 3.4. Kalite kapıları (özet)

Ayrıntılı tanımlar ve kontrol listeleri [kalite-kapilari.md](../faz2/kalite-kapilari.md)'de.

| Kapı | Ne zaman | Geçme koşulu |
|---|---|---|
| Belge kapısı | Her faz sonunda | Önceki fazın inceleme kaydı yazıldı, bulgular işlendi |
| Tasarım kapısı | Ekran koda geçmeden | Ekran tasarım sistemi bileşenleriyle kurulmuş; erişilebilirlik kontrolleri (NFR-10) geçiyor |
| Kod kapısı | Her PR'da | CI yeşil; doğrulayıcı raporu ve kanıt PR'da; bir onay; inceleme bulguları KR-NN olarak kayıtlı |
| Test kapısı | Faz 4 | Özellik haritasının tam taraması ve keşif turu yapıldı; kullanılabilirlik testi eşikleri (NFR-09) ölçüldü |
| Yayın kapısı | Sürümde | Kurulum talimatı çalışıyor; bulutta tam tarama yapıldı; bulut yayını kaydı ve bilinen kısıtlar yazılı |

### 3.5. Bitti tanımı

Bir iş, aşağıdakilerin hepsi sağlandığında biter:

- Kabul ölçütleri karşılandı; testleri yazıldı ve geçiyor
- Doğrulayıcı ilgili özellik dosyasını sürdü; kanıt PR'da; sonuç PASS ya da PASS+NOTES
- CI yeşil; PR onaylandı
- Ekran tasarım sistemine uygun
- İlgili belgeler (gereksinimler, izlenebilirlik, özellik haritası) güncellendi

### 3.6. İzlenebilirlik ve veri gizliliği

- Zincir: hikâye → UC → FR → özellik dosyası → GitHub issue → PR → test ([izlenebilirlik.md](izlenebilirlik.md)).
- Demo ve testlerde yalnız sentetik veri kullanılır.
- Öğrenci numaraları, ekip içi notlar ve rakip analizi depoya girmez; `teslim/` klasöründe (git dışı) tutulur. Rakip analizinde incelenen kaynaklar raporun kaynakçasında anılır.

## 4. Geliştirme ortamı

| Bileşen | Durum |
|---|---|
| Kod deposu | <https://github.com/servisflow/servisflow> |
| Klasörler | `src/servisflow/{api, services, repository}`, `tests/`, `frontend/`, `docs/v2/` |
| Bağımlılıklar | `requirements.txt` ve `requirements-dev.txt` (arka uç), `frontend/package.json` ve `package-lock.json` (ön yüz); sürümler sabit |
| Araç ayarları | `pyproject.toml` (pytest, satır ve dal kapsaması ≥ %80, black) · `.flake8` · `frontend/` altında TypeScript, ESLint, Prettier ve Vitest ayarları |
| CI | `.github/workflows/ci.yml`: arka uç işi (black → flake8 → bandit → pip-audit → radon/xenon → pytest ve kapsama) ve ön yüz işi (ESLint → TypeScript → Vitest ve kapsama → `npm audit` → derleme) |
| Gerekenler | Python 3.11+, Node.js 20+ |
| Kurulum | Arka uç: `pip install -r requirements.txt -r requirements-dev.txt`, `pip install -e .` · Ön yüz: `npm ci` (`frontend/` içinde) · Çalıştırma komutları iskelet PR'ında README'ye yazılır |

`src/` altındaki kod şu an v1'indir (Streamlit). v2 kodu Faz 3'te `v2` dalında yazılacak; Streamlit ekranları (`src/servisflow/ui/`) iskelet PR'ında kaldırılır.

## 5. Plan

Kapı bazlı plan: her adım, çıkış kapısından geçmeden sonrakine geçilmez. Hedef tarihleri ekip girecek. Ders izlencesindeki teslim haftaları: Faz 1 Hafta 4, Faz 2 Hafta 7, Faz 3 Hafta 9, Faz 4 Hafta 12, Faz 5 Hafta 14.

| Adım | Çıktılar | Çıkış kapısı | Hedef tarih |
|---|---|---|---|
| Faz 1 | Gereksinimler, use case'ler, izlenebilirlik, ekip ve roller, süreç ve araçlar | Belge kapısı; use case sahipleri atandı | — |
| Faz 2 | Faz 1 inceleme kaydı, kalite kapıları, test planı, güvenlik risk değerlendirmesi | Belge kapısı | — |
| Faz 3 | Faz 2 inceleme kaydı, mimari ve karar kayıtları, kod, kod inceleme kayıtları | Her PR'da kod kapısı; faz sonunda belge kapısı | — |
| Faz 4 | Faz 3 inceleme kaydı, test sonuçları, kullanılabilirlik testi, McCabe ölçümü, devreye alma | Test ve yayın kapıları | — |
| Faz 5 | Final raporu (en fazla 20 sayfa), demo, her üyenin öğrendikleri | Son inceleme | — |

**Faz 3 kodlama sırası** (use case bağımlılıkları):

```mermaid
flowchart LR
    U1["UC-01 Giriş ve personel"] --> U4
    U2["UC-02 Araç bulma ve kayıt"] --> U3["UC-03 Kabul"]
    U3 --> U4["UC-04 İş emri ve pano"]
    U4 --> U5["UC-05 Teknisyen"]
    U4 --> U6["UC-06 Ek iş onayı"]
    U5 --> U6
    U4 --> U7["UC-07 Teslim ve kapanış"]
    U6 --> U7
    U2 --> U8["UC-08 Randevu"]
    U8 --> U3
    U7 --> U9["UC-09 Tahsilat ve fatura"]
    U9 --> U10["UC-10 Raporlar"]
    U9 --> U11["UC-11 Listeler ve müşteri kartı"]
    U1 --> U12["UC-12 Paketler ve kontrol maddeleri"]
    U12 --> U4
    U6 --> U13["UC-13 Durum sayfası ve teslim özeti"]
    U9 --> U13
    U5 --> U14["UC-14 Çevrimdışı çalışma"]
```

UC-01 ile UC-02 aynı anda başlayabilir. UC-08 ile UC-12, ilk 7 use case'in kodlanmış kısmını yalnız genişletir; okları kabul ve iş emri ekranlarına yapılacak eki gösterir. UC-14, ADR-019'un biçimsel model denetiminden sonra başlar. UC-05 ve UC-06'nın veri ve servis arayüzleri UC-04'le birlikte erken sabitlenirse bu iki use case paralel ilerler. Her use case hem arka uç (servis ve API) hem ön yüz (ekran) işini kapsar; tasarım sistemi bileşenleri iskelet PR'ında başlar ve use case'lerle büyür.

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 25.11.2026 | İlk taslak: yığın, mimari ön kabul, süreç, kapılar, ortam, plan |
| v0.2 | 25.11.2026 | Arayüz yığını FastAPI + React oldu: yığın, araçlar, mimari ön kabul, ortam ve CI güncellendi; fotoğraf ön kabulü ADR-012'ye bağlandı |
| v0.3 | 04.12.2026 | [Doğrulama çerçevesine](../faz2/dogrulama-cercevesi.md) göre: kalite araçlarına import-linter, Hypothesis, stylelint, sürücü, axe-core ve TLA+ eklendi; kapı özeti, bitti tanımı ve izlenebilirlik zinciri güncellendi |
| v0.4 | 06.12.2026 | Kapsam genişlemesi ([gereksinimler](gereksinimler.md), K9): Faz 3 kodlama sırasına UC-08 – UC-14 ve bağımlılıkları eklendi |
