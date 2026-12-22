# Denetim ve model karşılaştırması

Ölçüm tarihi: 23.12.2026. Komut: `python -m mevduat.evaluate`. 10 sabit senaryo kullanıldı.

## Denetim bozuk sayıyı yakalıyor mu?

Doğru metinlerdeki sayıların her basamağı tek tek değiştirildi ve metin yeniden denetlendi.

**150 bozuk metinden 146 tanesi yakalandı (%97).**

Kaçanlar, bozulan sayının rastlantıyla başka bir gerçek veriye eşit olduğu metinlerdir. Örnek:

> Mevduat faizi %44,44 seviyesinden %44,44 seviyesine gelince yıllık net faiz geliri 0,41 milyar TL azalıyor. Gecelik fonlamanın yıllık bileşiği %47,66. Hacim esnekliği bir varsayımdır.

## Modeller

| Model | İlk denemede geçti | Düzeltince geçti | Geçemedi | Yorum başına süre |
|---|---|---|---|---|
| sonnet | 8/10 | 2/10 | 0/10 | 6,8 sn |

10 senaryo küçük bir örnektir; aradaki 1-2 yorumluk fark modelin daha iyi olduğunu kanıtlamaz.

**sonnet için ret sebepleri:**

- modelden geçerli cevap alınamadı (JSONDecodeError)
- modelden geçerli cevap alınamadı (JSONDecodeError)

**sonnet, 3. senaryo:**

> Mevduat faizi %44,04'ten %45,04'e yükselirken yıllık net faiz geliri 0,67 milyar TL azalır, çünkü hacimdeki artışın marjinal maliyeti (%122,03 yıllık bileşik) gecelik fonlamadan (%47,66 yıllık bileşik) pahalıdır. Karar veren, %2,00'lik hacim esnekliğinin bir varsayım olduğuna dikkat etmeli; gerçekleşen hacim artışı farklı olursa sonuç değişir.
