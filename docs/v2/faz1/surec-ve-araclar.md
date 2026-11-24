# Faz 1 · Süreç, araçlar ve plan

> **Durum:** v0.1 taslak · 25.11.2026 · ekip incelemesi bekliyor

## 1. Teknoloji yığını

v1'in yığını korunur; sürümler `requirements.txt` ve `requirements-dev.txt` dosyalarında sabittir.

| Katman | Teknoloji | Gerekçe |
|---|---|---|
| Dil ve arayüz | Python 3.11, Streamlit 1.67.0 | Tek dilde arayüz ve iş mantığı; ekip v1'den tanıyor. Telefon ve tablet ekranları mobil web olarak çalışır. |
| Veritabanı ve ORM | SQLite, SQLAlchemy 2.1.8 | Tek servis kurulumu (K1) için yeterli; ORM ile parametreli sorgu |
| Parola | Argon2id (`argon2-cffi` 25.1.0) | OWASP'ın önerdiği parola özetleme |
| Saat dilimi | `tzdata` 2026.6 | İstanbul günü hesabı her ortamda aynı |
| Rastgele anahtar | Python `secrets` (standart kütüphane) | Müşteri linki anahtarı (BR-11) |
| Fotoğraf işleme | Faz 3 kararı | Konum bilgisinin silinmesi (NFR-12) ve boyut sınırı |

**Kalite araçları:** pytest 9.2.0 ve pytest-cov 7.1.0 (test ve kapsama), black 26.10.1 ve flake8 7.5.0 (biçim ve stil), bandit 1.9.4 (kod güvenliği), pip-audit 2.10.1 (bağımlılık açıkları), radon 6.0.1 ve xenon 0.9.3 (McCabe), GitHub Actions (CI).

**Tasarım ve belge araçları:** FigJam (süreç board'u), Figma (ekranlar, prototip ve ServisFlow DS kütüphanesi v0.1), Mermaid (diyagramlar depoda metin olarak). Bağlantılar [docs/v2/README.md](../README.md)'de.

**Yayın:** Streamlit Community Cloud (v1'de kullanıldı). Bulutta veritabanı ve dosyalar geçici diskte durur; v2'de fotoğraflar da eklendiği için bu kısıt Faz 2 risk değerlendirmesine taşınır.

## 2. Mimari ön kabul

Katmanlı monolit, v1 ile aynı:

```text
src/servisflow/ui/          Streamlit ekranları; yalnız services'i çağırır
src/servisflow/services/    İş kuralları, yetki denetimi, durum geçişleri; Streamlit içe aktarmaz
src/servisflow/repository/  SQLAlchemy modelleri ve sorgular; iş kuralı yok
```

v1'in mimari karar kayıtları (v1 Faz 3 Raporu, Bölüm 2.2: saat soyutlaması, tamsayı kuruş, yalnız ORM, idempotent güncelleme, hata türleri, giriş) v2'de de geçerlidir. v2 için yeni ön kabuller Faz 3'te karar kaydına dönüşecek:

- **Yetki denetimi servis katmanındadır.** Bir düğmeyi ekranda gizlemek yetmez; her servis fonksiyonu rolü ve kaydın sahipliğini denetler (NFR-04).
- **Müşteri onay sayfası aynı uygulamadadır.** Link anahtarıyla açılan, oturum istemeyen ayrı bir sayfa.
- **Fotoğraflar veritabanı dışında dosya olarak saklanır;** kayıtta dosya yolu tutulur.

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

Her değişiklik: iş dalı → PR (`v2`'ye) → CI `kalite` yeşil → PR'ı açan dışında bir ekip üyesinin onayı → birleştirme. v2 tamamlanınca `v2` → `main` sürüm PR'ı açılır. `v2` dalı için de `main`'deki koruma kuralının açılması önerilir.

### 3.4. Kalite kapıları (özet)

Ayrıntılı tanımlar ve kontrol listeleri Faz 2'de yazılacak.

| Kapı | Ne zaman | Geçme koşulu |
|---|---|---|
| Belge kapısı | Her faz sonunda | Önceki fazın inceleme kaydı yazıldı, bulgular işlendi |
| Tasarım kapısı | Ekran koda geçmeden | Ekran tasarım sistemi bileşenleriyle kurulmuş; erişilebilirlik kontrolleri (NFR-10) geçiyor |
| Kod kapısı | Her PR'da | CI `kalite` yeşil, bir onay, inceleme bulguları KR-NN olarak kayıtlı |
| Test kapısı | Faz 4 | Test planındaki senaryolar koşuldu; kullanılabilirlik testi eşikleri (NFR-09) ölçüldü |
| Yayın kapısı | Sürümde | Kurulum talimatı çalışıyor, bulut yayını kaydı ve bilinen kısıtlar yazılı |

### 3.5. Bitti tanımı

Bir iş, aşağıdakilerin hepsi sağlandığında biter:

- Kabul ölçütleri karşılandı; testleri yazıldı ve geçiyor
- CI `kalite` yeşil; PR onaylandı
- Ekran tasarım sistemine uygun
- İlgili belgeler (gereksinimler, izlenebilirlik) güncellendi
- YZ kullanımı YZ kullanım belgesine işlendi

### 3.6. İzlenebilirlik ve veri gizliliği

- Zincir: hikâye → UC → FR → GitHub issue → PR → test ([izlenebilirlik.md](izlenebilirlik.md)).
- Demo ve testlerde yalnız sentetik veri kullanılır.
- Öğrenci numaraları, ekip içi notlar ve rakip analizi depoya girmez; `teslim/` klasöründe (git dışı) tutulur. Rakip analizinde incelenen kaynaklar raporun kaynakçasında anılır.

## 4. Geliştirme ortamı

| Bileşen | Durum |
|---|---|
| Kod deposu | <https://github.com/servisflow/servisflow> |
| Klasörler | `src/servisflow/{ui, services, repository}`, `tests/`, `docs/v2/` |
| Bağımlılıklar | `requirements.txt` (uygulama), `requirements-dev.txt` (kalite araçları); sürümler sabit |
| Araç ayarları | `pyproject.toml`: pytest, satır ve dal kapsaması ≥ %80, `ui` kapsama dışı, black · `.flake8` · `.streamlit/config.toml`: kullanıcıya yalnız genel hata mesajı |
| CI | `.github/workflows/ci.yml`: `main` ve `v2` dallarında black → flake8 → bandit → pip-audit → radon/xenon → pytest ve kapsama |
| Kurulum | `pip install -r requirements.txt -r requirements-dev.txt`, `pip install -e .`, `streamlit run src/servisflow/ui/app.py` |

`src/` altındaki kod şu an v1'indir; v2 kodu Faz 3'te `v2` dalında use case dallarıyla yazılacak.

## 5. Plan

Kapı bazlı plan: her adım, çıkış kapısından geçmeden sonrakine geçilmez. Hedef tarihleri ekip girecek. Ders izlencesindeki teslim haftaları: Faz 1 Hafta 4, Faz 2 Hafta 7, Faz 3 Hafta 9, Faz 4 Hafta 12, Faz 5 Hafta 14.

| Adım | Çıktılar | Çıkış kapısı | Hedef tarih |
|---|---|---|---|
| Faz 1 | Gereksinimler, use case'ler, izlenebilirlik, ekip ve roller, süreç ve araçlar | Belge kapısı; use case sahipleri atandı | — |
| Faz 2 | Faz 1 inceleme kaydı, kalite kapıları, test planı, güvenlik risk değerlendirmesi | Belge kapısı | — |
| Faz 3 | Faz 2 inceleme kaydı, mimari ve karar kayıtları, kod, kod inceleme kayıtları | Her PR'da kod kapısı; faz sonunda belge kapısı | — |
| Faz 4 | Faz 3 inceleme kaydı, test sonuçları, kullanılabilirlik testi, McCabe ölçümü, devreye alma | Test ve yayın kapıları | — |
| Faz 5 | Final raporu (en fazla 20 sayfa), demo, her üyenin öğrendikleri, YZ kullanım belgesi | Son inceleme | — |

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
```

UC-01 ile UC-02 aynı anda başlayabilir. UC-05 ve UC-06'nın veri ve servis arayüzleri UC-04'le birlikte erken sabitlenirse bu iki use case paralel ilerler.

## Değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| v0.1 | 25.11.2026 | İlk taslak: yığın, mimari ön kabul, süreç, kapılar, ortam, plan |
