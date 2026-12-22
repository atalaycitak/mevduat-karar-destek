# İhtiyaç analizi

Bu sayfa kod yazılırken verilen kararların dayandığı ihtiyacı anlatır. **Bir banka çalışanıyla görüşülmedi.** İhtiyaçlar, bilanço yönetimi ekiplerinin herkese açık görev tanımlarından çıkarıldı ve varsayımdır.

## Kim, hangi kararı veriyor?

| | |
|---|---|
| Kullanıcı | Bilanço yönetiminde mevduat fiyatlamasına karar veren uzman |
| Karar | Hangi vadede faizi kaç puan değiştirmeli? |
| Bugünkü zorluk (varsayım) | Piyasa verisi, bilanço ve hesap ayrı yerlerde; yorum elle yazılıyor |
| Yanlış kararın bedeli | Eski mevduata da yeni faiz ödendiği için küçük bir artış pahalıya gelebilir |

## İhtiyaçlar ve karşılıkları

| İhtiyaç | Çözüm | Nasıl kontrol edilir |
|---|---|---|
| Verinin güncel ve doğru olduğunu bilmek | Otomatik yenileme, doğrulama, panelde son kontrol zamanı | Hatalı seri veritabanına girmez, panelde adıyla görünür |
| Kararın sonucunu tek cümlede görmek | Panelin en üstündeki sonuç cümlesi | Kaydırıcı oynayınca cümle değişir |
| Tek nokta yerine seçenekleri görmek | -3 ile +3 puan arasındaki eğri | Eğride seçili nokta işaretli |
| Riskleri de görmek | Vade uyumsuzluğu ve 30 günlük likidite karşılama | Elle hesaplanmış test örnekleri |
| Yapay zeka yorumuna güvenebilmek | Sayı ve yön denetimi, her sayının kaynağı | [Ölçüm raporu](model-karsilastirma.md) |

## Bilerek yapılmayanlar

- **Faiz önerisi yok.** Panel sonucu gösterir, kararı insan verir. Zorunlu karşılık ve müşteri davranışı modelde olmadığı için öneri yanıltıcı olurdu.
- **Esneklik tahmini yok.** Bunun için bankanın müşteri verisi gerekir. Kullanıcı kendi varsayımını girer.

## Gerçek bir ekiple ilk konuşulacaklar

1. Faiz kararı ne sıklıkla ve hangi vadelerde veriliyor?
2. Yeni faiz mevcut mevduatın ne kadarına, ne zaman yansıyor?
3. Hacim esnekliği için elde hangi geçmiş veri var?
4. Karar için hangi likidite ve faiz riski sınırları esas alınıyor?
