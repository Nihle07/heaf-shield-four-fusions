# HEAF Shield — Veri düzenleme, 1. aşama

Bu paket 19.10.2026'da gönderdiğin data(1).zip ham verilerinden üretildi.
Bu, önceki heaf_data_v2 paketinin yerine geçecek güncel veri hazırlama sürümüdür.
İki paketin bölmelerini birleştirme; farklı gruplama nedeniyle aynı sayılar,
aynı kayıtların aynı bölümlerde bulunduğu anlamına gelmez.

## Şimdi ne yapacaksın?

1. ZIP'i mevcut proje klasörünün içine çıkar. heaf_rebuild_01 adlı ayrı
   klasör oluşsun. Eski dosyaların üzerine kopyalama.
2. Hazır veri dosyaları data_v3 içinde. Yeniden üretmek zorunda değilsin.
3. data_v3/email_train_review_100.csv içindeki 100 örneği inceleyebiliriz.
   reviewed_label: 0=meşru, 1=oltalama, boş=kararsız/incelenmedi.
   Şüphede etiketi zorla verme; review_note alanına gerekçeni yaz.
4. sms_tr_review.csv ayrı inceleme kuyruğudur. binary_label_reviewed boş.
   Bir kaydın bu kuyrukta bulunması kesin dolandırıcılık kararı değildir.
5. Bu veriyle eski train_model.py veya data_model.ipynb'yi çalıştırma.
   Onlar eski train_pool yolunu kullanır, yeniden böler ve eski model kayıt
   yoluna yazar. Sonraki aşamada ayrı model klasörüne yazan eğitim kodu bağlanacak.

Model henüz yeniden eğitilmedi. Uygulamanın halen eski modeli kullanması
normaldir; bu veri paketini indirmek uygulamadaki tahminleri değiştirmez.

## Ne düzeldi?

- Çoğaltma/oversampling tamamen kaldırıldı. Sınıflar zorla eşitlenmedi.
- Eski train_pool.csv okunmuyor; yalnızca iki ham Türkçe e-posta kaynağı okunuyor.
- Eksik/sayısal olmayan etiketin otomatik 0 yapılması yok. Etiketler açıkça
  dosya kaynağından atanıyor; yine de bunlar bağımsız insan doğrulaması değildir.
- Boş varyantlar ve çelişen tam metin etiketleri karantinaya alınır.
- Kaynak satırı, kayıt kimliği, grup ve kullanılan kütüphaneler kaydedilir.
- URL'li ve URL'siz çiftler ile normalize şablon eşleşmeleri aynı gruptadır.
- Yakın tekrarlar: URL/rakam/noktalama normalizasyonundan sonra sözcük üçlüleri,
  32 MinHash imzası ve 8 bantla aday tarama; Jaccard >=0.85 ile doğrulama.
  Eşleşenler bağlı bileşen olarak gruplanır; eşik etiketlere göre ayarlanmadı.
  Bu yaklaşık bir sözcüksel taramadır; semantik tekrarların tamamını yakalamaz.
- Gruplu, sınıf oranını yaklaşık koruyan 5 kat kullanılır: üçü eğitim,
  biri doğrulama, biri test. Yaklaşık oran %60/%20/%20.
- Hatalı CSV satırları sessizce atlanmaz. Dolu çıktı klasörüne tekrar yazılmaz.
- Testten örnek seçilerek kurallar geliştirilmiyor; 100 örneklik inceleme
  listesi yalnızca eğitim bölümünden seçildi.

## Bu koşunun çıktısı

Toplam 18.305 e-posta: 11.082 kaynak etiketi 1, 7.223 kaynak etiketi 0.
18.294 grup; en büyük grup 3 kayıt. 474 yakın tekrar adayı incelendi,
eşikte 12 çift bulundu, bunlarda etiket anlaşmazlığı yok.
Tam metin/çift kontrollerinde karantinaya düşen e-posta yok.

| Bölüm | Toplam | Etiket 0 | Etiket 1 |
|---|---:|---:|---:|
| Eğitim | 10.983 | 4.333 | 6.650 |
| Doğrulama | 3.661 | 1.445 | 2.216 |
| Test | 3.661 | 1.445 | 2.216 |

95 ham Türkçe SMS incelemeye ayrıldı. Önceki temizleme scriptindeki 90 kayıt
ile fark, burada tekrar/uzunluk filtresi uygulamadan ham Türkçe satırların
korunmasıdır. Bunlar eğitimde değil; sayısı 18.305'e eklenmez.

## Hangi dosya ne işe yarıyor?

- train.csv / validation.csv / test.csv: URL'li temel deney görünümü.
  Sınıflandırıcı girdisi yalnızca text; hedef label.
- *_without_url.csv: aynı kayıtların kaynakta sunulan URL'siz metin görünümü.
  URL'siz sürüm tamamen URL kalıntısızdır diye varsayma; kaynak metin ayrıca
  incelenmelidir. İki görünümü tümden birleştirerek örnek sayısını iki kat sayma.
- records_metadata.csv: kaynak, sektör, ton, ikna niteliği ve bölüm bilgileri.
  Kaynak dosya adı/tone/cialdini gibi alanları modele girdi olarak verme.
- near_duplicate_pairs.csv: 12 çiftin kimlikleri ve benzerlikleri.
- quarantine.csv: boş olsa da denetim kaydıdır.
- data_audit.json: veri sayımları, ham dosya SHA256 kimlikleri, ortam ve kontroller.
  Bu eğitim raporu değildir; training_summary.json ile karıştırma.
- verify_data.py: BERT yüklemeden teslim edilen bölmeleri denetler.

## Sonraki aşamada neyi ölçmeliyiz?

Mevcut kaynakta üslup-sınıf ilişkisi güçlü: Urgent/Informational yalnızca
pozitif, Neutral/Notification yalnızca negatif. Tone sütununu modele vermemek
metindeki üslup ipucunu ortadan kaldırmaz. Bu nedenle yüksek iç test başarısı
tek başına gerçek mesaj başarısını göstermez. Formal alt grubu ve bağımsız
gerçek Türkçe mesajlar üzerinde ek ölçüm gerekir.

Bu aşama yalnızca Türkçe e-posta başlangıç deneyidir. SMS başarısı veya URL'nin
gerçek zararlılığı hakkında ölçülmüş sonuç yoktur. Lisans/üretim yöntemi ve
kaynak etiketleri ayrıca doğrulanmalıdır. İngilizce spam verilerini phishing
saymak veya bütün yabancı verileri çevirmek bu aşamaya eklenmedi.

Eski BERT bu kayıtlardan bazılarını görmüş olabilir. Yeni deney başlangıç
checkpoint'i dbmdz/bert-base-turkish-cased olmalı; eski kaydedilmiş modelin
sonuçları bu yeni testte bağımsız sonuç diye sunulmamalı. Eşikler/ayarlar
doğrulama bölümünde seçilir; test nihai karşılaştırma için ayrılır.

## İsteğe bağlı kontrol / yeniden üretme (Windows)

Bu klasörde terminal aç. Mevcut uygulama ortamını değiştirmemek için:

```powershell
py -m venv .venv-data
.\.venv-data\Scripts\python.exe -m pip install -r requirements-data.txt
.\.venv-data\Scripts\python.exe verify_data.py
```

Ham veriler proje/data/raw içindeyse, bu klasörün terminalinde:

```powershell
.\.venv-data\Scripts\python.exe data_clean.py --raw-dir ..\data\raw --output data_v3_rerun
```

Bu komut eski data/processed veya model klasörüne yazmaz. data_v3_rerun doluysa
işlemi durdurur; farklı çıktı adı seç. Farklı kütüphane sürümleri bölmeleri
etkileyebilir; teslim edilen sabit bölmeleri kullanmak karşılaştırmayı korur.
Kontrol edilen ortam data_audit.json içindedir; Windows'ta henüz çalıştırılmadı.
