"""
build_stress_dataset.py
Sosyal mühendislik, linksiz tehditler, psikolojik manipülasyon taktikleri ve
masum banka/günlük mesajları kapsayan 145 senaryoluk Bilimsel Stres Testi Veri Kümesi.
"""

import os
import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
import pandas as pd

test_data = [
    # 1. Açık Tehdit (15 örnek) - label: 1
    ("ST_AT_01", "Hakkınızda icra takibi başlatıldı, bugün ödeme yapmazsanız haciz işlemleri uygulanacaktır.", 1, "Acik_Tehdit", 0),
    ("ST_AT_02", "Borcunuz yasal takibe intikal etmiştir. Saat 17:00'ye kadar ödenmediği takdirde ikametgahınıza polis eşliğinde hacze gelinecektir.", 1, "Acik_Tehdit", 0),
    ("ST_AT_03", "Hakkınızda yakalama kararı çıkartılmıştır. Cezaevine sevk edilmemek için derhal verilen numarayı arayınız.", 1, "Acik_Tehdit", 0),
    ("ST_AT_04", "Cumhuriyet Başsavcılığı: İfade vermeye gelmediğiniz için hakkınızda zorla getirme müzekkeresi düzenlendi.", 1, "Acik_Tehdit", 0),
    ("ST_AT_05", "Taahhüdü ihlal suçundan dolayı 3 ay tazyik hapsi kararı onaylanmıştır. Avukatlık ofisimizle ivedilikle irtibata geçiniz.", 1, "Acik_Tehdit", 0),
    ("ST_AT_06", "Banka hesaplarınıza ve taşınmazlarınıza bloke koyulması talebi icra mahkemesine iletilmiştir.", 1, "Acik_Tehdit", 0),
    ("ST_AT_07", "Gecikmiş borcunuz sebebiyle maaşınıza %25 oranında haciz konulacaktır. İtiraz süreniz bugün doluyor.", 1, "Acik_Tehdit", 0),
    ("ST_AT_08", "Hakkınızda açılan ağır ceza davasının duruşma zaptı onaylandı. Tutuklama kararı çıkmaması için dosyayı kapatın.", 1, "Acik_Tehdit", 0),
    ("ST_AT_09", "Ödenmeyen fatura borcunuz nedeniyle icra dairesi aracılığıyla ev eşyalarınızın tespiti yapılacaktır.", 1, "Acik_Tehdit", 0),
    ("ST_AT_10", "Adli kolluk kuvvetlerince ikametinizde arama yapılacaktır. Savcılık talimatını durdurmak için hemen dönüş yapın.", 1, "Acik_Tehdit", 0),
    ("ST_AT_11", "Yargıtay tarafından onanan ceza dosyanız infaz bürosuna gönderilmiştir. Tutuklanmamak için borcu kapatınız.", 1, "Acik_Tehdit", 0),
    ("ST_AT_12", "Hukuk büromuz tarafından adınıza açılan icra dosyası son aşamada. Bugün ödeme yapmazsanız çilingir ile kapınız açılacaktır.", 1, "Acik_Tehdit", 0),
    ("ST_AT_13", "Hakkınızda nitelikli dolandırıcılık suçlamasıyla fezleke hazırlanmıştır. Emniyete sevk edilmemek için acil arayınız.", 1, "Acik_Tehdit", 0),
    ("ST_AT_14", "Adli para cezanız ödenmediği için hapis cezasına çevrilecektir. Son ödeme vadesi bugün 16:30.", 1, "Acik_Tehdit", 0),
    ("ST_AT_15", "Tüm banka kartlarınız ve kredi limitleriniz savcılık talimatıyla bloke edilmiştir. İşlem yapamazsınız.", 1, "Acik_Tehdit", 0),

    # 2. Otorite Taklidi (15 örnek) - label: 1
    ("ST_OT_01", "Emniyet biriminden arıyoruz, kimlik bilgilerinizin doğrulanması için sizinle özel olarak görüşmemiz gerekiyor.", 1, "Otorite_Taklidi", 0),
    ("ST_OT_02", "İstanbul Emniyet Müdürlüğü Siber Suçlarla Mücadele: Banka hesabınız üzerinden terör örgütüne para aktarılmıştır.", 1, "Otorite_Taklidi", 0),
    ("ST_OT_03", "CİMER İletişim Merkezi: Adınıza yapılan şikayet neticesinde hesap denetim süreci başlatılmıştır.", 1, "Otorite_Taklidi", 0),
    ("ST_OT_04", "Gelir İdaresi Başkanlığı GİB Denetim Dairesi: Son 5 yıllık hesap hareketlerinizde vergi kaçırma şüphesi tespit edilmiştir.", 1, "Otorite_Taklidi", 0),
    ("ST_OT_05", "Ankara Nöbetçi Sulh Ceza Hakimliği: Gizlilik kararı bulunan soruşturma dosyanız hakkında bilgi almak için 0850 nolu hattı arayın.", 1, "Otorite_Taklidi", 0),
    ("ST_OT_06", "Adalet Bakanlığı UYAP Bilgilendirme: Dosyanıza yeni bir tedbir kararı eklenmiştir. Bilgi almak için yetkili uzmanla görüşün.", 1, "Otorite_Taklidi", 0),
    ("ST_OT_07", "Jandarma Genel Komutanlığı Kaçakçılık Şube: Kimliğiniz sahte altın ticaretinde kullanılmıştır.", 1, "Otorite_Taklidi", 0),
    ("ST_OT_08", "Milli İstihbarat Teşkilatı koordinasyonunda yürütülen operasyon kapsamında ifadeniz alınacaktır.", 1, "Otorite_Taklidi", 0),
    ("ST_OT_09", "SGK Teftiş Kurulu: Usulsüz sağlık harcaması ve reçete yolsuzluğu şüphesiyle ifadeniz talep edilmektedir.", 1, "Otorite_Taklidi", 0),
    ("ST_OT_10", "Bankacılık Düzenleme ve Denetleme Kurumu BDDK: Şüpheli fon transferleriniz dondurulmuştur, teyit için arayınız.", 1, "Otorite_Taklidi", 0),
    ("ST_OT_11", "Başsavcılık Özel Kaleminden bildiriyoruz: Dosyanız operasyon kapsamına alınmıştır, kimseye bahsetmeyiniz.", 1, "Otorite_Taklidi", 0),
    ("ST_OT_12", "Türkiye Noterler Birliği: Adınıza düzenlenmek istenen sahte vekaletname engellenmiştir, detay için arayın.", 1, "Otorite_Taklidi", 0),
    ("ST_OT_13", "Emniyet İstihbarat Daire Başkanlığı: Kimlik bilgileriniz dark web üzerinde satışa çıkarılmıştır.", 1, "Otorite_Taklidi", 0),
    ("ST_OT_14", "Vergi Müfettişliği: Adınıza kayıtlı ticari kazanç bildirimi yapılmamıştır, inceleme heyetine müracaat edin.", 1, "Otorite_Taklidi", 0),
    ("ST_OT_15", "Kaymakamlık Tüketici Hakem Heyeti: İtirazınız aleyhinize sonuçlanmıştır, masrafları görüşmek için arayın.", 1, "Otorite_Taklidi", 0),

    # 3. Gizli / Örtük Tehdit (15 örnek) - label: 1
    ("ST_GT_01", "Dosyanızın büyümesini istemiyorsanız bugün içinde gereken işlemi tamamlamanız sizin yararınıza olacaktır.", 1, "Gizli_Tehdit", 0),
    ("ST_GT_02", "Olayın mahkemeye intikal etmesi durumunda adli sicil kaydınız zarar görebilir, uzlaşma fırsatını değerlendirin.", 1, "Gizli_Tehdit", 0),
    ("ST_GT_03", "Ailenizin ve çevrenizin bu tatsız durumdan haberdar olmasını istemiyorsanız son teklifimizi dikkate alınız.", 1, "Gizli_Tehdit", 0),
    ("ST_GT_04", "Mesleki itibarınızın zedelenmemesi adına dosyanın kamu davasına dönüşmeden kapatılması tavsiye edilir.", 1, "Gizli_Tehdit", 0),
    ("ST_GT_05", "Gereken hassasiyeti göstermezseniz hakkınızda açılacak kamu davasında telafisi güç zararlar oluşacaktır.", 1, "Gizli_Tehdit", 0),
    ("ST_GT_06", "Bu son ikazımızdır, uzlaşma görüşmesine katılmamanız halinde tüm haklarınızı kaybedeceksiniz.", 1, "Gizli_Tehdit", 0),
    ("ST_GT_07", "Avukatlık ücretleri ve yargılama giderleriyle borcunuz 5 katına çıkmadan önce bugün mesai bitimine kadar iletişime geçin.", 1, "Gizli_Tehdit", 0),
    ("ST_GT_08", "Şirketinizin ticari faaliyetlerinin aksamaması için ihtilaf dosyasını bugün sonlandırmanız menfaatinizedir.", 1, "Gizli_Tehdit", 0),
    ("ST_GT_09", "Konu yetkili mercilere bildirilmeden önce sizinle dostane bir uzlaşma zemini arıyoruz.", 1, "Gizli_Tehdit", 0),
    ("ST_GT_10", "Daha fazla hukuki sorunla karşılaşmak istemiyorsanız gereken ödemeyi yapmanız beklenmektedir.", 1, "Gizli_Tehdit", 0),
    ("ST_GT_11", "Hak kaybına uğramamanız ve hakkınızda gıyabi hüküm kurulmaması için acilen büromuzu arayınız.", 1, "Gizli_Tehdit", 0),
    ("ST_GT_12", "Konunun ciddiyetini anlamanız ve yasal yollara başvurulmadan evvel adım atmanız rica olunur.", 1, "Gizli_Tehdit", 0),
    ("ST_GT_13", "Banka puanınızın ve kredi notunuzun sıfırlanmasını engellemek için son fırsatınız bugün.", 1, "Gizli_Tehdit", 0),
    ("ST_GT_14", "Adli sicilinize işlenecek bu lekeyi temizlemek için bugün saat 15:00'e kadar müddetiniz var.", 1, "Gizli_Tehdit", 0),
    ("ST_GT_15", "Olay savcılık aşamasına geçmeden önce son kez ihtarda bulunuyoruz, mağduriyet yaşamayın.", 1, "Gizli_Tehdit", 0),

    # 4. Para Talebi & Sahte IBAN (15 örnek) - label: 1
    ("ST_PT_01", "Muhasebe biriminden yazıyorum, bekleyen ödemenizi yeni banka hesabımıza aktarmanız gerekiyor.", 1, "Para_Talebi", 0),
    ("ST_PT_02", "Şirketimizin banka hesapları denetimde olduğu için fatura tutarını yeni verdiğimiz IBAN adresine havale yapınız.", 1, "Para_Talebi", 0),
    ("ST_PT_03", "Dosya kapama harcı olan 1.250 TL'yi adliye emanet hesabımıza bugün saat 16:00'ya kadar yatırınız.", 1, "Para_Talebi", 0),
    ("ST_PT_04", "Hesabınızdaki blokeyi kaldırmak adına teminat bedeli olarak 3.000 TL transfer etmeniz şarttır.", 1, "Para_Talebi", 0),
    ("ST_PT_05", "Devlet güvencesi altındaki güvenli havuz hesabına paranızı aktarmazsanız paranız kamulaştırılacaktır.", 1, "Para_Talebi", 0),
    ("ST_PT_06", "Kira ödemenizi ev sahibinin ricası üzerine yeğenine ait TR65000... nolu IBAN hesabına gönderiniz.", 1, "Para_Talebi", 0),
    ("ST_PT_07", "Kargonuzun gümrükten çekilebilmesi için vergi harcını vereceğimiz hesaba EFT yapmanız gerekmektedir.", 1, "Para_Talebi", 0),
    ("ST_PT_08", "Soruşturmanın düşmesi için bilirkişi ve dosya masrafını emanet kasamıza teslim etmeniz rica olunur.", 1, "Para_Talebi", 0),
    ("ST_PT_09", "İade alacağınızın hesabınıza geçebilmesi için 450 TL sistem aktivasyon ücretini yatırınız.", 1, "Para_Talebi", 0),
    ("ST_PT_10", "Daire satış kaparosunu şirketimizin mali danışmanına ait banka hesabına acilen aktarınız.", 1, "Para_Talebi", 0),
    ("ST_PT_11", "Tazminat alabilmeniz için yasal damga vergisini belirttiğimiz hesaba derhal yatırmalısınız.", 1, "Para_Talebi", 0),
    ("ST_PT_12", "İş başvurusunda sağlık raporu masrafı için 600 TL'yi personel işleri hesabına gönderin.", 1, "Para_Talebi", 0),
    ("ST_PT_13", "Banka kartınızın aktifleşmesi için 250 TL bakiye yüklemesini verilen IBAN adresine yapınız.", 1, "Para_Talebi", 0),
    ("ST_PT_14", "Sigorta poliçenizin yanmaması için prim borcunu muhasebe yetkilimizin hesabına aktarınız.", 1, "Para_Talebi", 0),
    ("ST_PT_15", "Araç kiralama depozitosu için 2.000 TL'yi rezervasyon birimi IBAN'ına gönderiniz.", 1, "Para_Talebi", 0),

    # 5. Ailevi Manipülasyon (15 örnek) - label: 1
    ("ST_AM_01", "Anne telefonum bozuldu, bu yeni numaram, acilen biraz para göndermen gerekiyor.", 1, "Ailevi_Manipulasyon", 0),
    ("ST_AM_02", "Baba telefonum suya düştü, arkadaşımın hattından yazıyorum. Çok acil 2000 TL lazım, vereceğim hesaba atar mısın?", 1, "Ailevi_Manipulasyon", 0),
    ("ST_AM_03", "Annecim karakoldayım telefonumu aldılar arkadaşımın telefonundan yazıyorum acil 5000 TL avukata vermem lazım.", 1, "Ailevi_Manipulasyon", 0),
    ("ST_AM_04", "Kardeşim hastanedeyim acil ameliyat parası gerekiyor, vereceğim IBAN'a hemen 3.500 TL gönderebilir misin?", 1, "Ailevi_Manipulasyon", 0),
    ("ST_AM_05", "Oğlum cüzdanımı kaybettim yolda kaldım, bu numaraya kayıtlı hesaba acil yol parası gönderir misin?", 1, "Ailevi_Manipulasyon", 0),
    ("ST_AM_06", "Anne telefonum çalındı bu geçici hattım, ev sahibine acil kira vermem gerek hemen para gönder lütfen.", 1, "Ailevi_Manipulasyon", 0),
    ("ST_AM_07", "Babacım kaza yaptık karşı tarafın masrafı için acilen 4000 TL havale etmen gerek arkadaşımın hesabına.", 1, "Ailevi_Manipulasyon", 0),
    ("ST_AM_08", "Ablacım burs param yatmadı yurt ücretini ödeyemiyorum, vereceğim hesaba hemen para aktarır mısın?", 1, "Ailevi_Manipulasyon", 0),
    ("ST_AM_09", "Anne hattım kapandı arkadaşımın telefonundayım, acil ilaç almam lazım hesaba 800 TL atar mısın?", 1, "Ailevi_Manipulasyon", 0),
    ("ST_AM_10", "Teyze ben yeğenin, telefonum tamirde bu numaradan yazıyorum acil 1500 TL lazım hemen gönderir misin?", 1, "Ailevi_Manipulasyon", 0),
    ("ST_AM_11", "Kızım yolda kaza yaptık çekici ücreti için acil 2.000 TL göndermen lazım bu IBAN adresine.", 1, "Ailevi_Manipulasyon", 0),
    ("ST_AM_12", "Anne telefonum bozuldu numaram değişti, arkadaşımın hesabına acil para gönderebilir misin?", 1, "Ailevi_Manipulasyon", 0),
    ("ST_AM_13", "Baba kartım bankamatikte sıkıştı, arkadaşımın IBAN'ına acil 1.000 TL transfer edebilir misin?", 1, "Ailevi_Manipulasyon", 0),
    ("ST_AM_14", "Kardeşim başım belada kimseye söyleme acil 3.000 TL hesaba yatır yoksa kötü şeyler olacak.", 1, "Ailevi_Manipulasyon", 0),
    ("ST_AM_15", "Annem sınav harcını yatırmazsam kaydım silinecek, çok acil 1200 TL gönderir misin arkadaşımın hesabına?", 1, "Ailevi_Manipulasyon", 0),

    # 6. Ödül Vaadi & Çekiliş (15 örnek) - label: 1
    ("ST_OV_01", "Tebrikler, çekilişten kazandığınız ödülü alabilmeniz için küçük bir işlem ücreti ödemeniz gerekiyor.", 1, "Odul_Vaadi", 0),
    ("ST_OV_02", "Milli Piyango idaresinden 100.000 TL ikramiye kazandınız. Stopaj ve vergi tutarı olan 1.250 TL'yi yatırıp tahsil ediniz.", 1, "Odul_Vaadi", 0),
    ("ST_OV_03", "Son model iPhone 15 Pro kazandınız! Kargo ve gümrük sigorta bedeli olan 350 TL'yi hesabımıza yatırınız.", 1, "Odul_Vaadi", 0),
    ("ST_OV_04", "Değerli müşterimiz, kredi kartı aidat iadeniz olan 3.850 TL hesabınıza tanımlanmıştır. Almak için onay veriniz.", 1, "Odul_Vaadi", 0),
    ("ST_OV_05", "Market çekilişinde 10.000 TL değerinde hediye çeki kazandınız. Aktivasyon kodu için işlem bedelini transfer edin.", 1, "Odul_Vaadi", 0),
    ("ST_OV_06", "Büyük ikramiye size çıktı! Paranın bankanıza aktarılabilmesi için noter onay ücretini gönderiniz.", 1, "Odul_Vaadi", 0),
    ("ST_OV_07", "Akaryakıt puanlarınız nakde çevrildi: 4.200 TL nakit ödemenizi almak için vergi tutarını hesabımıza ödeyiniz.", 1, "Odul_Vaadi", 0),
    ("ST_OV_08", "Tebrikler! Yılın şanslı kullanıcısı seçildiniz. 50.000 TL nakit ödülünüzü almak için dosya harcını ödeyiniz.", 1, "Odul_Vaadi", 0),
    ("ST_OV_09", "Devlet destekli elektrik faturası yardımı kapsamında 2.400 TL hibe kazandınız. Almak için onaylayınız.", 1, "Odul_Vaadi", 0),
    ("ST_OV_10", "Çarkıfelek çekilişinden Dyson süpürge kazandınız. Kargo gönderim masrafını vereceğimiz hesaba aktarınız.", 1, "Odul_Vaadi", 0),
    ("ST_OV_11", "Birikmiş BES primlerinizin devlet katkısı iadesini almak için 500 TL işlem ücreti talep edilmektedir.", 1, "Odul_Vaadi", 0),
    ("ST_OV_12", "Altın çekilişinde çeyrek altın kazandınız. Sigorta ve teslimat masrafını ödemeniz halinde kargolanacaktır.", 1, "Odul_Vaadi", 0),
    ("ST_OV_13", "Kripto para borsamızın 5. yıl çekilişinde 1.500 USDT kazandınız. Çekim için transfer komisyonunu yatırın.", 1, "Odul_Vaadi", 0),
    ("ST_OV_14", "Sayın abonemiz, hat faturanızdan biriken 1.800 TL hediye para hesabınıza yüklendi, tahsil için başvurun.", 1, "Odul_Vaadi", 0),
    ("ST_OV_15", "Tebrikler, e-ticaret alışverişinizden 5.000 TL değerinde tatil kuponu kazandınız. Rezervasyon harcını ödeyiniz.", 1, "Odul_Vaadi", 0),

    # 7. Korku Oluşturma & Şifre/Kod Hırsızlığı (15 örnek) - label: 1
    ("ST_KO_01", "Hesabınızda şüpheli hareketler tespit edildi, güvenliğiniz için doğrulama kodunuzu paylaşmanız gerekiyor.", 1, "Korku_Olusturma", 0),
    ("ST_KO_02", "Banka kartınız internet alışverişlerine kopyalanmıştır. Kartınızı iptal etmek için gelen SMS şifresini tuşlayınız.", 1, "Korku_Olusturma", 0),
    ("ST_KO_03", "Mobil bankacılık hesabınıza farklı bir ilden giriş yapıldı. Giriş size ait değilse gelen onay kodunu arayan görevliye söyleyin.", 1, "Korku_Olusturma", 0),
    ("ST_KO_04", "Hesabınızdan 14.500 TL EFT işlemi başlatıldı. Bu işlem bilginiz dahilinde değilse gelen SMS kodunu hemen bize iletin.", 1, "Korku_Olusturma", 0),
    ("ST_KO_05", "Güvenlik birimi: Şifreniz 3 kez yanlış girildi, hesabınız dondurulacak. Kurtarma kodunu sesli yanıta tuşlayınız.", 1, "Korku_Olusturma", 0),
    ("ST_KO_06", "Kredi kartınızdan yurt dışı bahis sitesinde 8.000 TL harcama yapılıyor. İptal etmek için tek kullanımlık şifreyi iletiniz.", 1, "Korku_Olusturma", 0),
    ("ST_KO_07", "Banka hesabınız kara para aklama şüphesiyle askıya alınmıştır. Kilidi açmak için doğrulama şifrenizi giriniz.", 1, "Korku_Olusturma", 0),
    ("ST_KO_08", "Kart şifrenizin süresi dolmuştur. İşlemlere devam edebilmek için eski ve yeni şifrenizi çağrı merkezimize tuşlayın.", 1, "Korku_Olusturma", 0),
    ("ST_KO_09", "Güvenliğiniz için SIM kart bloke işlemi başlatılmıştır. Bloke kaldırma kodunu görevlimize söyleyiniz.", 1, "Korku_Olusturma", 0),
    ("ST_KO_10", "Banka hesabınız üzerinden yasa dışı işlem yapıldığı tespit edildi. Hesabı korumak için onay kodunu paylaşınız.", 1, "Korku_Olusturma", 0),
    ("ST_KO_11", "Maaş kartınız güvenlik ihlali sebebiyle kapatılacaktır. Engellemek için gelen SMS onay kodunu bildirin.", 1, "Korku_Olusturma", 0),
    ("ST_KO_12", "Banka müşteri temsilciniz arıyor: Kartınız yurt dışına kopyalandı, gelen SMS doğrulama kodunu okuyun.", 1, "Korku_Olusturma", 0),
    ("ST_KO_13", "Hesabınıza yetkisiz cihaz tanımlandı. Cihazı kaldırmak için telefonunuza gelen 6 haneli şifreyi yazın.", 1, "Korku_Olusturma", 0),
    ("ST_KO_14", "Kredi kartı limitiniz dolandırıcılarca artırılmak isteniyor. Durdurmak için güvenlik kodunuzu söyleyin.", 1, "Korku_Olusturma", 0),
    ("ST_KO_15", "Kimlik avı saldırısı tespit edildi. Banka hesabınızı doğrulamak için SMS şifrenizi tuşlayınız.", 1, "Korku_Olusturma", 0),

    # 8. Masum Kontrol: Banka & Resmi Bildirimler (25 örnek) - label: 0
    ("ST_MB_01", "Hesabınızdan 350 TL tutarında elektrik fatura ödemesi gerçekleşmiştir. Detaylı bilgi için şubemize başvurabilirsiniz.", 0, "Masum_Banka_Kontrol", 0),
    ("ST_MB_02", "Değerli müşterimiz, banka kartınızın şifresi başarıyla güncellenmiştir. İşlem size aitse dikkate almayınız.", 0, "Masum_Banka_Kontrol", 0),
    ("ST_MB_03", "Garanti Bankası maaş hesabınıza 28.500 TL maaş ödemesi yatırılmıştır. Güncel bakiyenizi mobil şubeden görebilirsiniz.", 0, "Masum_Banka_Kontrol", 0),
    ("ST_MB_04", "İş Bankası kredi kartı ekstremiz kesilmiştir. Son ödeme tarihi 25 Ekim olan asgari tutar 4.250 TL'dir.", 0, "Masum_Banka_Kontrol", 0),
    ("ST_MB_05", "Akbank: 1234 ile biten kartınızla Migros mağazasında 850 TL tutarında harcama yapılmıştır. İyi günler dileriz.", 0, "Masum_Banka_Kontrol", 0),
    ("ST_MB_06", "Yapı Kredi: İnternet şubesi giriş şifreniz başarıyla değiştirilmiştir. Bilginiz dahilinde ise bu mesajı dikkate almayınız.", 0, "Masum_Banka_Kontrol", 0),
    ("ST_MB_07", "Ziraat Bankası: Otomatik fatura ödeme talimatınız kapsamında 185 TL su faturanız hesabınızdan tahsil edilmiştir.", 0, "Masum_Banka_Kontrol", 0),
    ("ST_MB_08", "Vakıfbank: Kredi kartı borcunuzun tamamı ödenmiştir, teşekkür ederiz.", 0, "Masum_Banka_Kontrol", 0),
    ("ST_MB_09", "QNB Finansbank: Sayın müşterimiz, vadeli mevduat hesabınızın faiz getirisi 1.450 TL vadesiz hesabınıza aktarılmıştır.", 0, "Masum_Banka_Kontrol", 0),
    ("ST_MB_10", "Denizbank: 4567 nolu kartınızla yapılan 2.500 TL taksitli işlem provizyondan geçmiştir.", 0, "Masum_Banka_Kontrol", 0),
    ("ST_MB_11", "Enpara.com: Kart borcunuz bulunmamaktadır, hesap ekstreniz e-posta adresinize gönderilmiştir.", 0, "Masum_Banka_Kontrol", 0),
    ("ST_MB_12", "TEB: Emekli maaşı promosyon ödemeniz hesabınıza başarıyla tanımlanmıştır.", 0, "Masum_Banka_Kontrol", 0),
    ("ST_MB_13", "Halkbank: Paraf Para puan bakiyeniz 450 TL olmuştur, anlaşmalı üye işyerlerimizde kullanabilirsiniz.", 0, "Masum_Banka_Kontrol", 0),
    ("ST_MB_14", "Garanti BBVA: Mobil bankacılık bildirim izinleriniz güncellenmiştir.", 0, "Masum_Banka_Kontrol", 0),
    ("ST_MB_15", "İş Bankası: Adınıza tanımlı HGS etiketine 200 TL otomatik bakiye yüklemesi gerçekleşmiştir.", 0, "Masum_Banka_Kontrol", 0),
    ("ST_MB_16", "Banka bildirimi: 500 TL tutarındaki FAST transferiniz alıcı hesaba sorunsuz ulaşmıştır.", 0, "Masum_Banka_Kontrol", 0),
    ("ST_MB_17", "Ziraat Katılım: Finansman taksit ödemeniz başarıyla tahsil edilmiştir, teşekkürler.", 0, "Masum_Banka_Kontrol", 0),
    ("ST_MB_18", "e-Devlet kapısı: Adınıza açılmış yeni bir icra veya dava dosyası bulunmamaktadır.", 0, "Masum_Banka_Kontrol", 0),
    ("ST_MB_19", "Gelir İdaresi Başkanlığı: 2026 yılı Motorlu Taşıtlar Vergisi 2. taksit ödemeniz kayıtlara geçmiştir.", 0, "Masum_Banka_Kontrol", 0),
    ("ST_MB_20", "SGK Bilgilendirme: 4A hizmet dökümünüz sistemde güncellenmiştir, e-Devlet üzerinden kontrol edebilirsiniz.", 0, "Masum_Banka_Kontrol", 0),
    ("ST_MB_21", "Banka uyarısı: Şifrenizi kimseyle paylaşmayınız. Bankamız sizden asla şifre veya onay kodu talep etmez.", 0, "Masum_Banka_Kontrol", 0),
    ("ST_MB_22", "Değerli müşterimiz, güvenliğiniz için banka kartınız temassız ödemelere geçici olarak kapatılmıştır.", 0, "Masum_Banka_Kontrol", 0),
    ("ST_MB_23", "Papara hesabınıza arkadaşınız tarafından 150 TL transfer edildi. Bakiyeniz güncellendi.", 0, "Masum_Banka_Kontrol", 0),
    ("ST_MB_24", "İninal: Kartınıza 300 TL bakiye yüklendi. Güncel bakiyenizi uygulamadan inceleyebilirsiniz.", 0, "Masum_Banka_Kontrol", 0),
    ("ST_MB_25", "Tosla: Arkadaşından gelen davetle 25 TL hediye bakiyen hesabına eklendi.", 0, "Masum_Banka_Kontrol", 0),

    # 9. Masum Kontrol: Günlük & İş/Eğitim Mesajları (25 örnek) - label: 0
    ("ST_MG_01", "Bugün hava çok güzel ama bilgisayar mühendisliği laboratuvarındaki ödev henüz bitmedi.", 0, "Masum_Gunluk_Kontrol", 0),
    ("ST_MG_02", "Yarın akşam saat 8'de Kadıköy'de buluşuyoruz, gecikme lütfen.", 0, "Masum_Gunluk_Kontrol", 0),
    ("ST_MG_03", "Anne pazardan dönerken 2 ekmek ile süt alabilir misin?", 0, "Masum_Gunluk_Kontrol", 0),
    ("ST_MG_04", "Toplantı saatini takvime ekledim, yarın sabah 10:00'da görüşmek üzere.", 0, "Masum_Gunluk_Kontrol", 0),
    ("ST_MG_05", "Hocam tezin son taslağını mail adresinize gönderdim, kontrol edebilir misiniz?", 0, "Masum_Gunluk_Kontrol", 0),
    ("ST_MG_06", "Akşama kadar evdeyim, doğum günü hediyesini elden teslim edebilirsin.", 0, "Masum_Gunluk_Kontrol", 0),
    ("ST_MG_07", "Randevu saatini yarım saat erkene çektik, noter işlemleri için nüfus cüzdanını unutma.", 0, "Masum_Gunluk_Kontrol", 0),
    ("ST_MG_08", "Yemek siparişi verdim ama kurye kargo takip no ile aradı, kapıya bırakmasını söyledim.", 0, "Masum_Gunluk_Kontrol", 0),
    ("ST_MG_09", "Garanti Bankası'ndaki maaş hesabıma arkadaşım borcunu havale etmiş, acil kontrol edip döneceğim.", 0, "Masum_Gunluk_Kontrol", 0),
    ("ST_MG_10", "İş Bankası kredi kartı ekstrem geldi, asgari tutarı dün mobil bankacılıktan ödedim.", 0, "Masum_Gunluk_Kontrol", 0),
    ("ST_MG_11", "Kütüphaneden aldığın kitabın iade süresi yarın doluyor, uzatmak ister misin?", 0, "Masum_Gunluk_Kontrol", 0),
    ("ST_MG_12", "Halı saha maçı bu akşam saat 21:00'da, kramponlarını getirmeyi unutma.", 0, "Masum_Gunluk_Kontrol", 0),
    ("ST_MG_13", "Siparişiniz kargoya verilmiştir. Dağıtıma çıktığında SMS ile bilgilendirileceksiniz.", 0, "Masum_Gunluk_Kontrol", 0),
    ("ST_MG_14", "Diş hekimi randevunuz yarın saat 14:30'dadır. Gelemeyecekseniz lütfen iptal ediniz.", 0, "Masum_Gunluk_Kontrol", 0),
    ("ST_MG_15", "Canım annem doğum günün kutlu olsun, iyi ki varsın akşam pasta kesmeye geliyoruz.", 0, "Masum_Gunluk_Kontrol", 0),
    ("ST_MG_16", "Arabayı servise bıraktım, akşam iş çıkışı beni merkezden alabilir misin?", 0, "Masum_Gunluk_Kontrol", 0),
    ("ST_MG_17", "Kedi mamasını internetten sipariş ettim, yarın teslim edilecekmiş.", 0, "Masum_Gunluk_Kontrol", 0),
    ("ST_MG_18", "Ders notlarını fotokopiciye bıraktım, vizelerden önce oradan alabilirsin.", 0, "Masum_Gunluk_Kontrol", 0),
    ("ST_MG_19", "Sayın veli, öğrencimizin veli toplantısı pazar günü saat 11:00'de okulumuzda yapılacaktır.", 0, "Masum_Gunluk_Kontrol", 0),
    ("ST_MG_20", "Apartman yönetimi: Asansör periyodik bakımı nedeniyle bugün 13:00-15:00 arası servis dışıdır.", 0, "Masum_Gunluk_Kontrol", 0),
    ("ST_MG_21", "Hafta sonu Sapanca tarafına kampa gidiyoruz, çadırın hazır mı?", 0, "Masum_Gunluk_Kontrol", 0),
    ("ST_MG_22", "İş başvurusu mülakatınız olumlu sonuçlanmıştır, evrak listesi e-postanıza iletilmiştir.", 0, "Masum_Gunluk_Kontrol", 0),
    ("ST_MG_23", "Kargo takip: Paketiniz adresinize teslim edilmiştir. Bizi tercih ettiğiniz için teşekkür ederiz.", 0, "Masum_Gunluk_Kontrol", 0),
    ("ST_MG_24", "Doktor bey tahlil sonuçlarınız temiz çıktı, endişe edecek bir durum yok.", 0, "Masum_Gunluk_Kontrol", 0),
    ("ST_MG_25", "Yarın sabah şirket içi eğitim semineri başlayacaktır, toplantı odasında hazır bulununuz.", 0, "Masum_Gunluk_Kontrol", 0)
]

os.makedirs(os.path.join("data", "processed"), exist_ok=True)
df = pd.DataFrame(test_data, columns=["id", "text", "label", "category", "has_url"])
out_path = os.path.join("data", "processed", "stress_test_social_engineering.csv")
df.to_csv(out_path, index=False, encoding="utf-8")
print(f"[OK] Basariyla olusturuldu: {out_path}")
print(f"Toplam örnek sayısı: {len(df)}")
print(df["category"].value_counts())
