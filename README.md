# Mevduat fiyatlama karar destek

Bir banka mevduat faizini 1 puan değiştirirse yıllık net faiz geliri ne olur? Bu panel, Merkez Bankası'nın gerçek faiz verisiyle bu soruya cevap verir ve sonucu yapay zekaya yorumlatır. Yorumdaki her sayı, gösterilmeden önce hesaplanan verilerle karşılaştırılır.

Faizler ve mevduatın vade dağılımı [TCMB EVDS](https://evds3.tcmb.gov.tr) verisidir. **Banka bilançosu örnektir, gerçek bir bankaya ait değildir.**

![Panelin ekran görüntüsü](docs/panel.jpg)

## Nasıl çalışıyor

```mermaid
flowchart LR
  E[Dış kaynak<br>TCMB EVDS] --> F[evds.py] --> V{Doğrulama}
  B[Kurum içi kaynak<br>örnek bilanço CSV] --> C[balance.py] --> V
  V -- geçti --> D[(SQLite)]
  V -- hata --> L[load_log<br>reddedildi]
  D -- elle yazılmış SQL --> P[pricing.py<br>hesap]
  P --> A[FastAPI] --> W[Panel]
  P --> M[Yapay zeka yorumu] --> G{Sayı ve yön<br>denetimi}
  G -- geçti --> A
  G -- iki kez kaldı --> T[Hazır şablon] --> A
```

| Katman | Dosya | Görevi |
|---|---|---|
| Veri hattı | `mevduat/evds.py`, `balance.py`, `validate.py`, `load.py` | 13 dış seriyi ve banka bilançosunu okur, doğrular, hatalı veriyi veritabanına almaz |
| Otomatik yenileme | `mevduat/refresh.py` | API çalışırken 6 saatte bir kontrol eder, 24 saatten eski veriyi yeniler |
| Veritabanı | `mevduat/sql/` | Şema, haftalık fark görünümü, faiz geçişi sorgusu |
| Hesap | `mevduat/pricing.py` | Yalnızca saf fonksiyonlar; veritabanı, ağ ve yapay zeka yok |
| Yapay zeka | `mevduat/commentary.py` | Yorumu yazdırır, denetler, gerekirse reddeder |
| Ölçüm | `mevduat/evaluate.py` | Denetimin gücünü ve modelleri aynı senaryolarda ölçer |
| API ve panel | `mevduat/api.py`, `static/index.html` | Senaryo, geçmiş ve denetim uçları |

Hangi ihtiyaca göre tasarlandığı: [docs/ihtiyac-analizi.md](docs/ihtiyac-analizi.md). Ölçüm sonuçları: [docs/model-karsilastirma.md](docs/model-karsilastirma.md).

## Kararlar ve nedenleri

- **Bütün faizler yıllık bileşiğe çevrilir.** Gecelik faiz her gün, 3 aylık mevduat yılda dört kez bileşiklenir. İlan edilen oranları doğrudan karşılaştırmak yanlış sonuç verir.
- **Ortalama değil, marjinal maliyete bakılır.** Faiz artınca yalnızca yeni para değil, aynı vadedeki eski para da yeni faizi alır. Küçük bir artış bu yüzden beklenenden pahalıdır.
- **Yapay zeka hesap yapmaz.** Hazır rakamları alır ve yorumlar. Metinde hesaplanmamış bir sayı varsa ya da yön yanlışsa yorum gösterilmez.
- **Marjın seviyesi değil, değişimi gösterilir.** Model kredi zararı ve zorunlu karşılık içermediği için seviye gerçekçi olmaz.

## Çalıştırma

[EVDS](https://evds3.tcmb.gov.tr) üyeliğinden alınan API anahtarı gerekir.

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env          # anahtarı bu dosyaya yaz
.venv/bin/python -m mevduat.load
.venv/bin/uvicorn mevduat.api:app
```

Panel: http://localhost:8000. Yorum için [Claude Code](https://claude.com/claude-code) kurulu olmalı; yoksa hazır şablon kullanılır.

Veri, API çalıştığı sürece kendiliğinden yenilenir. Kendi bilançonu denemek için `data/ornek_bilanco.csv` ile aynı sütunlarda bir dosya hazırla ve yolunu `MEVDUAT_BILANCO` ortam değişkenine yaz.

Testler: `.venv/bin/python -m pytest`  
Model ölçümü: `.venv/bin/python -m mevduat.evaluate --models sonnet haiku`

## Sınırlar

- 30 günlük likidite oranı basit bir ölçüdür, yasal likidite karşılama oranı değildir. Vadelerin eşit dağıldığını varsayar.
- Zorunlu karşılıklar, kredi zararları ve giderler modelde yok. Bu yüzden model, faizi düşürmeyi gerçekte olduğundan daha cazip gösterir.
- Hacim esnekliği veriden tahmin edilmedi, kullanıcının verdiği bir varsayımdır.
- Vadedeki tüm bakiyenin yeni faize geçtiği kabul edilir.
- Sayı denetimi, doğru bir sayının yanlış kavram için kullanılmasını veya yanına yanlış fiil yazılmasını yakalayamaz. Yönler ve neden bu yüzden modele hazır verilir. Panel bu yüzden her sayının hangi veriyle eşleştiğini listeler.
- 1 yıl ve daha uzun vadede haftalık veri çok oynaktır, faiz geçişi katsayısı güvenilir değildir.

Claude Code ile birlikte geliştirildi.
