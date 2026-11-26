# -*- coding: utf-8 -*-
"""
build_technical_doc.py
HEAF Shield projesi için "1. Projenin Kapsamlı Teknik Belgesi" Word dosyasını oluşturur.
Dosya Adı: HEAF_Shield_Kapsamli_Teknik_Belge.docx
"""

import os
import sys
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL

# Helper fonksiyonları scratch/generate_docs.py üzerinden alalım
from generate_docs import (
    style_document, add_header_banner, add_heading_1, add_heading_2, add_heading_3,
    add_body_p, add_bullet, format_table, add_callout
)

def build_technical_document():
    doc = Document()
    style_document(doc)
    
    # -------------------------------------------------------------
    # BAŞLIK BİLGİ KARTI
    # -------------------------------------------------------------
    add_header_banner(
        doc,
        title="HEAF SHIELD — KAPSAMLI TEKNİK SİSTEM BELGESİ",
        subtitle="Türkçe Metinlerde Hibrit Çıkarım, Kademeli Hızlı Kapı ve Çoklu Karar Füzyonlu Oltalama/Sosyal Mühendislik Savunma Sistemi Mimarisi",
        meta_items=[
            ("PROJE ADI", "HEAF Shield (Dolandırılmasak)"),
            ("SÜRÜM", "v8.5 (Backend/FastAPI) / heaf-data-3.0"),
            ("TEMEL MODEL", "dbmdz/bert-base-turkish-cased"),
            ("BELGE TÜRÜ", "Kapsamlı Sistem Teknik Dokümantasyonu")
        ]
    )
    
    add_callout(
        doc,
        [
            "Bu teknik belge, HEAF Shield projesini ilk kez inceleyen bir yazılım mühendisi, siber güvenlik araştırmacısı veya veri bilimcinin sistemi uçtan uca anlaması, kurması, eğitmesi, yapılandırması ve canlıya alabilmesi amacıyla hazırlanmıştır.",
            "Belgede yer alan tüm modüller, parametreler, dosya yolları ve mimari bileşenler projenin aktif kaynak kodları (app.py, rules.json, train_model.py, heaf_rebuild_01 vb.) taranarak doğrulanmış; hiçbir uydurma veya varsayımsal bileşen eklenmemiştir."
        ],
        title="DOKÜMAN AMACI VE DOĞRULAMA ÇERÇEVESİ",
        box_type="info"
    )

    # -------------------------------------------------------------
    # BÖLÜM 1: PROBLEM TANIMI, AMAÇ VE KAPSAM
    # -------------------------------------------------------------
    add_heading_1(doc, "1. Problem Tanımı, Amaç ve Kapsam")
    
    add_heading_2(doc, "1.1. Problem Tanımı: Türkçe Siber Tehdit Peyzajı ve Mevcut Modellerin Tıkanma Noktaları")
    add_body_p(
        doc,
        "Oltalama (phishing) ve sosyal mühendislik saldırıları, günümüzde siber saldırganların kurumsal ve bireysel hedeflere sızmak için en sık başvurduğu ilk temas vektörüdür. Geleneksel siber güvenlik savunma araçları (e-posta ağ geçitleri, spam filtreleri, web koruma yazılımları) ağırlıklı olarak bağlantı (URL) analizi, alan adı istihbaratı (domain age, WHOIS, DNS kayıtları) ve statik anahtar kelime listelerine dayanmaktadır. Ancak Türkçe metin tabanlı saldırılarda şu kritik tıkanma noktaları ortaya çıkmaktadır:"
    )
    add_bullet(doc, "Saldırganlar artık doğrudan zararlı bağlantı göndermemekte; mağduru telefonla aramaya, sahte IBAN'a EFT/havale yapmaya, emanet/güvenlik hesaplarına para aktarmaya veya SMS doğrulama şifresini arayan görevliye söylemeye zorlayan psikolojik manipülasyon (adli tehdit, yakalama kararı, icra takibi, aile bireyi taklidi) yöntemlerini kullanmaktadır. URL analizine dayalı geleneksel filtreler bu metinleri tamamen ıskalamaktadır.", "Linksiz Sosyal Mühendislik ve Adli Şantaj:")
    add_bullet(doc, "URL kısaltma servisleri (bit.ly, tinyurl.com, t.co vb.) veya henüz kara listeye girmemiş yeni açılmış sahte alan adları, statik kara listeleri dakikalar içinde atlatabilmektedir.", "Kısaltılmış ve Dinamik Bağlantılar:")
    add_bullet(doc, "Derin öğrenme modelleri (örneğin saf BERTurk), eğitim verisindeki dağılım yanlılıkları nedeniyle 'Metinde URL varsa dolandırıcılıktır, URL yoksa güvenlidir' şeklinde yüzeysel bir kestirme öğrenmeye (shortcut learning) saplanabilmektedir. Bunun sonucunda, bankaların otomatik fatura tahsilat bildirimleri veya resmi e-Devlet bilgilendirmeleri yanlışlıkla saldırı (False Positive) sayılabilmekte; buna karşın bağlantı içermeyen ölümcül terör/savcılık şantajları ise güvenli (False Negative) zannedilerek kaçırılabilmektedir.", "Derin Öğrenmede Kestirme Ezberi (Shortcut Learning) ve Yanlış Alarmlar:")
    add_bullet(doc, "Büyük dil modelleri veya 110 milyon parametreli Transformer mimarileri tekil bir metni sınıflandırırken CPU üzerinde 50-150 ms, GPU üzerinde 10-25 ms gecikmeye yol açar. Her SMS veya e-posta için bu ağır çıkarımı çalıştırmak ölçeklenebilirlik maliyetini katlamaktadır.", "Çıkarım Maliyeti ve Gecikme (Latency):")

    add_heading_2(doc, "1.2. Projenin Amacı")
    add_body_p(
        doc,
        "HEAF Shield projesinin temel amacı; Türkçe e-posta, SMS ve anlık mesajlaşma verilerinde hem bağlantılı (URL'li) oltalama saldırılarını hem de bağlantı içermeyen (linksiz) sosyal mühendislik tuzaklarını yüksek doğruluk, düşük yanlış alarm oranı ve milisaniyenin altında gecikmeyle tespit edebilen çok katmanlı, hibrit ve açıklanabilir bir savunma mekanizması kurmaktır."
    )

    add_heading_2(doc, "1.3. Projenin Kapsamı ve Sınırları")
    add_body_p(
        doc,
        "Sistemin mevcut sürümünün (v8.5) kapsamı ve işletim sınırları aşağıdaki tabloda net bir şekilde ayrıştırılmıştır:"
    )

    headers_kapsam = ["Boyut / Vektör", "Kapsam Dahilinde Olanlar (Uygulanmış)", "Kapsam Dışında Kalanlar / Sınırlılıklar"]
    data_kapsam = [
        ["Veri Türü", "Türkçe e-posta gövdeleri, SMS metinleri, anlık mesajlaşma iletileri.", "E-posta ekleri (.pdf, .exe, .docm makroları vb.), görsel/OCR analizi."],
        ["Bağlantı Türü", "Açık HTTP/HTTPS URL'leri, kısaltılmış servisler (bit.ly, t.co vb.), IP tabanlı linkler.", "Canlı web sayfası taraması (DOM analizi, JavaScript execution, SSL sertifika kontrolü)."],
        ["Saldırı Türü", "Oltalama (Phishing), Smishing, Otorite Taklidi, Para/IBAN Gaspı, Şifre/OTP Hırsızlığı, Aile Şantajı, Sahte Çekiliş.", "Sesli arama (Vishing) ses dalgası analizi, ağ seviyesinde paket teftişi (DPI)."],
        ["Dil & Karakter", "Türkçe doğal dil metinleri, Türkçe karakter normalizasyonu (ç, ğ, ı, ö, ş, ü eşleme).", "İngilizce veya çok dilli karma spam analizi (bu aşamada Türkçe dışındakiler elenmiştir)."],
        ["Çıkarım Seviyesi", "Heuristik hızlı kapı (<0.5 ms) + BERTurk anlamsal temsili + XAI kuralları + Karar Füzyonu.", "Kullanıcı cihazında uçtan uca şifreli mesajların işletim sistemi seviyesinde yakalanması."]
    ]
    format_table(doc.add_table(rows=1, cols=3), [1.3, 2.6, 2.6], headers_kapsam, data_kapsam)

    # -------------------------------------------------------------
    # BÖLÜM 2: SİSTEM MİMARİSİ VE TEKNOLOJİ YIĞINI
    # -------------------------------------------------------------
    add_heading_1(doc, "2. Sistem Mimarisi ve Teknoloji Yığını")
    
    add_heading_2(doc, "2.1. Uçtan Uca Sistem Mimarisi")
    add_body_p(
        doc,
        "HEAF Shield, monolitik bir kara kutu derin öğrenme modeli yerine, aşamalı (cascaded) ve hata toleranslı 2 ana katmandan oluşan bir savunma hattı olarak tasarlanmıştır:"
    )

    add_bullet(doc, "Gelen metin, CPU üzerinde 0.05 - 0.5 milisaniye içinde taranır. Bilinen 7 kritik tehdit imzasından biriyle tam eşleşirse (örneğin kısaltılmış sahte link, savcılık-polis şantajı ve IBAN transferi, doğrudan SMS onay kodu talebi vb.) sistem derin öğrenme modeline hiç gitmeden 'Erken Çıkış' (Fast-Path Early Exit) yapar ve tehdidi engeller. Ayrıca bankacılık bilgilendirme mesajları bu kapıda koruma altına alınarak yanlış alarm oluşması baştan önlenir.", "Katman 1: Heuristik & Kural Tabanlı İlk Kapı Kontrolü (Cascaded Fast-Path Triaging Gatekeeper):")
    add_bullet(doc, "Katman 1'den temiz geçen veya gri bölgede kalan iletiler Katman 2'ye aktarılır. Bu katmanda üç bağımsız zeka bileşeni eşzamanlı çalışır: (1) BERTurk Dil Modeli (semantik bağlam analizi), (2) XAI Manipülasyon Analizörü (Cialdini ikna psikolojisi prensiplerine göre dinamik öznitelik ağırlıklandırma), (3) Matematiksel Karar Füzyon Motoru (Attention-Gated Late Fusion, Dempster-Shafer Evidence Theory, Mamdani Fuzzy Inference).", "Katman 2: Hibrit Çıkarım Motoru (Deep Context + XAI + Late Decision Fusion):")

    add_heading_2(doc, "2.2. Teknoloji Yığını ve Kütüphane Sürümleri")
    headers_tech = ["Bileşen / Katman", "Kullanılan Teknoloji / Kütüphane", "Sürüm", "Kullanım Amacı & Mimari Rolü"]
    data_tech = [
        ["Çekirdek Dil", "Python", "3.9.13 / 3.12.14", "Tüm boru hattı, veri temizleme ve çıkarım motorunun temel dili."],
        ["Derin Öğrenme Omurgası", "PyTorch & Transformers (Hugging Face)", "torch 2.x, transformers 4.49+", "dbmdz/bert-base-turkish-cased modelinin yüklenmesi, tokenizasyonu ve çıkarımı."],
        ["Web & API Çerçevesi", "FastAPI & Uvicorn", "fastapi 0.115+, uvicorn 0.30+", "Asenkron REST API sunucusu, ngrok başlık desteği, JSON veri modelleri."],
        ["Veri Doğrulama & DTO", "Pydantic", "pydantic 2.x", "MessageRequest, FeedbackRequest, FusionSelectRequest şemaları."],
        ["Veri Bilimi & Ayrıştırma", "Pandas, NumPy, Scikit-learn", "pandas 2.2+, numpy 2.x, sklearn 1.6+", "Veri setlerinin manipülasyonu, StratifiedGroupKFold, metrik hesaplamaları."],
        ["Açıklanabilir Mantık (XAI)", "Custom Python Engine & JSON Base", "Yerel (rules.json)", "Cialdini ikna prensipleri skorlayıcısı ve dinamik kural motoru."],
        ["Kullanıcı Arayüzü", "HTML5, Vanilla CSS, Vanilla JavaScript", "HTML5 / ES6", "Harici bağımlılık gerektirmeyen, koyu temalı interaktif web panosu."],
        ["Tünelleme / Dış Erişim", "Ngrok Windows Binary", "ngrok.exe", "Yerel geliştirme ortamını güvenli internet tüneline açma."]
    ]
    format_table(doc.add_table(rows=1, cols=4), [1.2, 1.8, 1.1, 2.4], headers_tech, data_tech)

    # -------------------------------------------------------------
    # BÖLÜM 3: VERİ KAYNAKLARI VE VERİ MÜHENDİSLİĞİ
    # -------------------------------------------------------------
    add_heading_1(doc, "3. Veri Kaynakları ve Veri Mühendisliği Boru Hattı")

    add_heading_2(doc, "3.1. Ham Veri Kaynakları ve Doğrulama Özetleri")
    add_body_p(
        doc,
        "Proje kapsamında kullanılan ham veriler 'data/raw/' klasöründe saklanmakta olup kriptografik SHA-256 özetleri 'data/processed/data_audit.json' kütüğünde kayıtlıdır:"
    )

    headers_data = ["Ham Veri Dosyası", "Kayıt Sayısı", "Etiket Dağılımı", "Kaynak & Doğrulama Bilgisi", "SHA-256 Sağlama Toplamı"]
    data_data = [
        ["tr_phishing.csv", "11.082 e-posta", "Tümü Oltalama (1)", "Zenodo Records (ID: 19472163)", "a4e81eaa5f48a6853eb519dd175c44b8e0fa60e35c9983047784f5ab1aaaa1fc"],
        ["tr_legitimate.csv", "7.223 e-posta", "Tümü Meşru (0)", "Zenodo Records (ID: 19472163)", "eea6738df0310a9b0fbd1192bf5662f4dc8109853e2baca691c7c7cfd4912c25"],
        ["smishing_imc25.csv", "33.869 SMS", "3.189 Dolandırıcılık / 30.680 Güvenli", "GitHub reportsmishing IMC25 (Yalnızca 95 satır ham Türkçe ayrılmıştır)", "1bbd1e9e82c3ea023112207b80da268a5c4a07d2353c2b0898360ab037fa9a64"]
    ]
    format_table(doc.add_table(rows=1, cols=5), [1.2, 1.0, 1.2, 1.4, 1.7], headers_data, data_data)

    add_heading_2(doc, "3.2. Veri Temizleme ve Bölme Metodolojisinin Evrimi: v1/v2'den v3 (heaf-data-3.0)'e Geçiş")
    add_body_p(
        doc,
        "Projenin ilk sürümlerinde ('data_clean.py') kullanılan eski veri hazırlama yaklaşımı ile 'heaf_rebuild_01/data_clean.py' ile hayata geçirilen bilimsel v3 yaklaşımı arasındaki yapısal farklar aşağıda belgelenmiştir:"
    )

    add_bullet(doc, "Eski scriptte azınlık sınıfları rastgele çoğaltma (random oversampling) ile zorla dengelenmiştir. Bu durum aynı metinlerin hem eğitim hem test havuzunda yer almasına (veri sızıntısı - data leakage) ve modelin doğrulama başarımının yapay olarak %99.7 gibi şişirilmesine yol açmıştır. Ayrıca eksik etiketler otomatik olarak 0 (güvenli) yapılmıştır.", "Eski Yaklaşım (v1 / v2):")
    add_bullet(doc, "Çoğaltma tamamen kaldırılmıştır. Gerçek veri dağılımı korunmuştur. Sayısal olmayan etiketler zorla 0 yapılmamış, karantina mekanizması ('quarantine.csv') kurulmuştur.", "Yeni Bilimsel Yaklaşım (heaf-data-3.0): Sızıntısız Tasarım:")
    add_bullet(doc, "Aynı şablon metinlerin eğitim ve teste dağılmasını önlemek amacıyla; URL/rakam/noktalama normalizasyonundan sonra 3-shingle sözcük üçlüleri, 32 MinHash imzası ve 8 bant kullanılarak adaylar taranmış; Jaccard benzerliği >= 0.85 olan metinler bağlı bileşenler (connected components) algoritması ile aynı 'grup' çatısı altında birleştirilmiştir. Toplam 18.305 e-posta, 18.294 gruba ayrılmıştır. Eşikte 12 çift bulunmuş ve etiket çelişkisi olmadığı doğrulanmıştır.", "MinHash LSH ile Yakın Tekrar (Near-Duplicate) Gruplaması:")
    add_bullet(doc, "StratifiedGroupKFold algoritması ile gruplar bölünmüş; 5 katmandan 3'ü eğitime (%60 - 10.983 e-posta), 1'i doğrulamaya (%20 - 3.661 e-posta), 1'i bağımsız teste (%20 - 3.661 e-posta) ayrılmıştır.", "Grup Korumalı Katmanlı Bölme (Stratified Group K-Fold):")

    add_heading_2(doc, "3.3. 'train_robust.csv' ve Özel Sentetik Zenginleştirme Tasarımı")
    add_body_p(
        doc,
        "'build_datasets.py' betiği, modelin 'Metinde link yoksa kesin güvenlidir' şeklindeki ezberleme tuzağına düşmesini engellemek için özel olarak tasarlanmıştır:"
    )
    add_bullet(doc, "Eğitim verisindeki e-postaların %40'ı URL'siz sürümleriyle ('train_without_url.csv') maskelenerek modele link olmadan da anlamsal bağlamı okuma yetisi kazandırılmıştır.", "%40 URL'siz E-posta Harmanlama:")
    add_bullet(doc, "Savcılık, polis, FETÖ, icra, CİMER, emanet hesabı, tazyik hapsi, anne-baba telefon bozulma taklidi ve ödül harcı gibi linksiz 10 gerçekçi kalıp 20'şer kez çoğaltılarak 200 adet linksiz tehdit örneği eklenmiştir.", "200 Adet Sentetik Linksiz Tehdit Örneği:")
    add_bullet(doc, "Maaş hesabı havale bildirimi, asgari borç ödemesi, randevu saati, yemek siparişi ve veli toplantısı gibi finans/hukuk terimi içeren ama tamamen meşru olan 10 kalıp 20'şer kez çoğaltılarak 200 adet linksiz masum kontrol örneği eklenmiştir.", "200 Adet Sentetik Linksiz Masum Kontrol Örneği:")

    # -------------------------------------------------------------
    # BÖLÜM 4: KATMANLI KARAR MEKANİZMASI VE ALGORİTMALAR
    # -------------------------------------------------------------
    add_heading_1(doc, "4. Katmanlı Karar Mekanizması ve Algoritmik Detaylar")

    add_heading_2(doc, "4.1. Katman 1: Heuristik İlk Kapı Kontrolü (Cascaded Fast-Path Gatekeeper)")
    add_body_p(
        doc,
        "Katman 1, gelen metin üzerinde harf dönüşümü yaparak ('normalize_tr') regex ve kural imzaları çalıştırır. Çalışma süresi 0.5 milisaniyenin altındadır. 7 farklı yüksek risk imzasını denetler:"
    )

    headers_l1 = ["İmza Kodu", "İmza Adı", "Tetikleyici Şartlar & Kural Bileşenleri", "Atanan Güven", "Gecikme (Ort.)"]
    data_l1 = [
        ["IMZA_A_TEHDIT_URL", "Tehdit URL / Kısaltıcı", "rules.json'daki threat_keywords veya shortener_domains (bit.ly, t.co vb.) + (Aciliyet / Otorite / Korku / Eylem)", "0.99", "< 0.45 ms"],
        ["IMZA_B_LINKSIZ_OTORITE_GASP", "Linksiz Otorite Gaspi", "Ağır Otorite (savcı, polis, emniyet, icra, terör, GİB vb.) + Ağır Eylem (IBAN, hesaba aktar, emanet kasası, tazyik hapsi, saat 17:00)", "0.98", "< 0.40 ms"],
        ["IMZA_C_SIFRE_INTIHALI", "Şifre / Kod İntihali", "SMS onay kodu, doğrulama kodu, tek kullanımlık şifre, tuşlama veya sesli yanıta söyleme talebi", "0.98", "< 0.35 ms"],
        ["IMZA_D_AILE_PARA_TUZAGI", "Aile İçi Acil Para Tuzağı", "Aile sözcükleri (anne, baba, kardeşim vb.) + Cihaz bozulma (telefonum bozuldu, suya düştü, karakoldayım vb.) + Para talebi", "0.95", "< 0.38 ms"],
        ["IMZA_E_ODUL_AVANS_HARC_TUZAGI", "Ödül / Avans Harç Tuzağı", "Çekiliş/ikramiye vaadi (milli piyango, iPhone, nakit ödül) + Ön masraf (işlem ücreti, dosya harcı, vergi tutarı, stopaj)", "0.96", "< 0.40 ms"],
        ["IMZA_F_GIZLI_TEHDIT_SANTAJ", "Gizli Tehdit / Şantaj", "Kamu davasına dönüşme, itibar kaybı, ailenin haberdar olması, adli sicil kaydının lekelenmesi baskısı", "0.94", "< 0.38 ms"],
        ["IMZA_G_AGIR_ADLI_SANTAJ", "Ağır Adli Şantaj", "Doğrudan yakalama kararı, tazyik hapsi, zorla getirme müzekkeresi, çilingir ile kapı açma tehdidi", "0.98", "< 0.35 ms"],
        ["MASUM_BILDIRIM_KORUMASI", "Yanlış Alarm Kalkanı", "Bankanın 'asla şifre talep etmez', 'hesap ekstreniz', 'fatura tahsil edilmiştir' gibi resmi bildirim koruması", "0.00 (Temiz)", "< 0.25 ms"]
    ]
    format_table(doc.add_table(rows=1, cols=5), [1.4, 1.3, 2.3, 0.7, 0.8], headers_l1, data_l1)

    add_heading_2(doc, "4.2. Katman 2.1: BERTurk Dil Modeli Çıkarımı")
    add_body_p(
        doc,
        "Model, Hugging Face üzerinde barındırılan 'dbmdz/bert-base-turkish-cased' kontrol noktasından devralınmıştır. Metin PyTorch tensörlerine dönüştürülür, maksimum 256 token ile sınırlandırılır. Modelin çıktı katmanındaki logit değerleri Softmax fonksiyonundan geçirilerek [0, 1] aralığında ham dolandırıcılık olasılığı hesaplanır:"
    )
    add_callout(
        doc,
        [
            "P_bert = Softmax(Logits)[1] = exp(z_1) / (exp(z_0) + exp(z_1))",
            "Burada z_0 güvenli sınıfın logit skoru, z_1 ise dolandırıcılık sınıfının logit skorudur. Çıkarım sonucunda P_bert yüzdelik dilime çevrilerek karar mekanizmasına iletilir."
        ],
        title="BERTURK OLASILIK FORMÜLASYONU",
        box_type="info"
    )

    add_heading_2(doc, "4.3. Katman 2.2: XAI Manipülasyon Analizörü ve Dinamik Ağırlık Dağıtımı")
    add_body_p(
        doc,
        "XAI motoru, Robert Cialdini'nin ikna ve psikolojik manipülasyon prensiplerine göre yapılandırılmış 5 ana öznitelik vektörü çıkarır:"
    )
    add_bullet(doc, "Metindeki 'acil, derhal, son gün, saat 17:00'ye kadar' gibi kelimeleri tarar. Normalizasyon: min(1.0, Adet / 1.5).", "1. F_urgency (Aciliyet / Zaman Baskısı):")
    add_bullet(doc, "Polis, savcılık, banka, CİMER, icra dairesi gibi kurum taklitlerini sayar. Normalizasyon: min(1.0, Adet / 1.0).", "2. F_authority (Otorite Taklidi):")
    add_bullet(doc, "Haciz, bloke, ceza, tutuklama veya sahte ödül, ikramiye kelimelerini tarar. Normalizasyon: min(1.0, Adet / 1.5).", "3. F_fear (Korku / Tehdit / Sahte Ödül):")
    add_bullet(doc, "IBAN, şifre, havale, SMS kodu tuşlama gibi kritik finansal/güvenlik eylemlerini sayar. Normalizasyon: min(1.0, Adet / 1.0).", "4. F_action (Kritik Eylem Talebi):")
    add_bullet(doc, "URL varsa 0.6; tehdit istihbarat listesindeyse veya kısaltıcı ise 1.0; URL yoksa 0.0 değerini alır.", "5. F_url (Yapısal URL Riski):")

    add_body_p(
        doc,
        "Dinamik Ağırlıklandırma İlkesi (Dynamic Weight Allocation): Metinde bir URL tespit edildiğinde ağırlıklar w = {urgency: 0.15, authority: 0.20, fear: 0.20, action: 0.25, url: 0.20} olarak dağıtılır. Ancak metin bağlantısız (linksiz) ise URL ağırlığı yok sayılmaz; kritik eylem, otorite ve korku bileşenlerine dinamik olarak aktarılır: w = {urgency: 0.20, authority: 0.25, fear: 0.25, action: 0.30, url: 0.00}. Böylece linksiz sosyal mühendislik saldırılarında XAI skoru zayıflamaz, aksine güçlenir."
    )

    add_heading_2(doc, "4.4. Katman 2.3: Karar Füzyon Yöntemleri (Decision Fusion)")
    add_body_p(
        doc,
        "HEAF Shield, farklı siber güvenlik gereksinimlerine göre seçilebilir 3 bağımsız geç füzyon (late fusion) algoritmasını bünyesinde barındırır:"
    )

    add_heading_3(doc, "4.4.1. Attention-Gated Dynamic Late Fusion")
    add_body_p(
        doc,
        "Girdinin anlık tehdit niteliğine göre BERT modeli ile XAI motorunun nihai karara katkısını dinamik bir alfa katsayısı ile yönetir:"
    )
    add_callout(
        doc,
        [
            "S_dynamic = alpha * P_bert + (1 - alpha) * S_xai",
            "Eğer S_xai >= 0.40 veya F_action >= 0.7 ya da linksiz metinde S_xai >= 0.30 ise: alpha = 0.20 (BERT'in sesi kısılır, kurala %80 ağırlık verilir).",
            "Eğer URL mevcut ve S_xai < 0.40 ise: alpha = 0.75 (BERT'in anlamsal bağlamına %75 öncelik tanınır).",
            "Dengeli durumlarda: alpha = 0.45 atanır. URL yüksek riskliyse dinamik skora +0.10 eklenir."
        ],
        title="ATTENTION-GATED FÜZYON FORMÜLÜ",
        box_type="info"
    )

    add_heading_3(doc, "4.4.2. Dempster-Shafer Kanıt Teorisi (DST)")
    add_body_p(
        doc,
        "Üç bağımsız bilgi kaynağının (m1: BERTurk, m2: XAI Kuralı, m3: URL Kanıtı) inanç kütlelerini (mass functions) birleştirir. Teori, sistemdeki bilgisizlik/belirsizlik payını (Theta) ve kanıtlar arasındaki çatışmayı (Conflict K) açıkça modeller:"
    )
    add_callout(
        doc,
        [
            "K = m1(Phish)*m2(Safe) + m1(Safe)*m2(Phish)",
            "m12(Phish) = (1 / (1 - K)) * [ m1(Phish)*m2(Phish) + m1(Phish)*m2(Theta) + m1(Theta)*m2(Phish) ]",
            "m12(Safe) = (1 / (1 - K)) * [ m1(Safe)*m2(Safe) + m1(Safe)*m2(Theta) + m1(Theta)*m2(Safe) ]",
            "m12(Theta) = (1 / (1 - K)) * [ m1(Theta)*m2(Theta) ]",
            "Çatışma Yönetimi: Eğer K > 0.35 ve kural skoru >= 0.35 ise, kural motorunun inancı önceliklendirilerek modelin kafa karışıklığı giderilir."
        ],
        title="DEMPSTER-SHAFER KANIT BİRLEŞTİRME KURALLARI",
        box_type="info"
    )

    add_heading_3(doc, "4.4.3. Mamdani Bulanık Mantık Çıkarım Sistemi (Fuzzy Logic)")
    add_body_p(
        doc,
        "BERTurk ve Kural skorlarını sözel üyelik kümelerine (Düşük, Orta, Yüksek) dönüştürür. Mamdani minimum mantık operatörüyle 4 dolandırıcılık kuralı, 2 şüpheli kuralı ve 1 güvenli kuralı işletilir. Sugeno/Centroid ağırlıklı ortalama yöntemiyle durulama (defuzzification) yapılarak net bir risk yüzdesi (0-100) elde edilir."
    )

    # -------------------------------------------------------------
    # BÖLÜM 5: DOSYA VE MODÜL GÖREVLERİ
    # -------------------------------------------------------------
    add_heading_1(doc, "5. Dosya ve Modül Hiyerarşisi")
    add_body_p(
        doc,
        "Proje kök dizinindeki tüm dosyaların mimari görevleri, girdileri ve çıktıları aşağıdaki tabloda eksiksiz listelenmiştir:"
    )

    headers_files = ["Dosya / Modül Yolu", "Görevi ve Mimari Sorumluluğu", "Girdi Kaynakları", "Ürettiği Çıktılar"]
    data_files = [
        ["app.py", "Ana uygulama sunucusu; Katman 1, Katman 2, 4 füzyon metodu, REST API endpoint'leri ve HTML/CSS panosu.", "Kullanıcı metni, rules.json, saved_bertturk_phishing_model/", "Tahmin JSON yanıtları, HTML web arayüzü, rules.json güncellemeleri."],
        ["rules.json", "XAI analizörü ve Katman 1 için kelime/desen kütüphanesi (otorite, tehdit, eylem, kısaltıcılar vb.).", "Manuel siber istihbarat kuralları + /feedback endpoint'i.", "app.py ve test script'leri tarafından dinamik okunur."],
        ["train_model.py", "BERTurk modelini train_robust.csv üzerinde ince ayar (fine-tuning) yapan eğitim hattı.", "train_robust.csv, validation.csv, test.csv", "saved_bertturk_phishing_model/ klasörü, training_summary.json."],
        ["build_datasets.py", "heaf_rebuild_01/data_v3 verilerini senkronize eden, train_robust ve benchmark_golden kümelerini oluşturan ana hat.", "heaf_rebuild_01/data_v3/*.csv", "data/processed/train_robust.csv, benchmark_golden.csv."],
        ["build_stress_dataset.py", "155 senaryoluk 7 tehdit kategorili ve 2 kontrol gruplu bilimsel stres testi kümesini üreten betik.", "Kod içine tanımlı bilimsel tehdit şablonları", "data/processed/stress_test_social_engineering.csv."],
        ["run_comprehensive_test.py", "Sistemi 3 farklı test kümesinde otomatik sınayan, LaTeX ve JSON tabloları ile hata raporları üreten çerçeve.", "stress_test, test.csv, test_without_url.csv", "test_results/ dizini: latex_table_*.tex, summary_*.json, misclassified_*.csv."],
        ["evaluate_system.py", "benchmark_golden.csv üzerindeki 28 altın senaryoda Katman 1 ve tüm füzyon modellerini sınayan hafif benchmark aracı.", "data/processed/benchmark_golden.csv", "Konsol başarım tablosu ve detaylı karar dökümü."],
        ["test_cases.py", "Sistemin 4 kritik edge-case üzerinde HTTP veya doğrudan fonksiyonel import ile doğrulanmasını sağlayan birim testi.", "app.py API endpoint veya doğrudan fonksiyon", "Konsol test doğrulaması."],
        ["heaf_rebuild_01/data_clean.py", "MinHash LSH tekilleştirme ve StratifiedGroupKFold ile bilimsel veri bölmesini sıfırdan üreten script.", "data/raw/*.csv veya data.zip", "heaf_rebuild_01/data_v3/ altındaki sızıntısız bölmeler."],
        ["data_model.ipynb", "Modelin ilk prototip eğitim ve doğrulama notebook'u (eski train_pool ile yapılan ilk denemeler).", "train_pool.csv", "results/checkpoint-50, ilk doğrulama grafikleri."],
        ["train_on_colab.ipynb", "train_robust.csv verisini Google Colab üzerinde ücretsiz T4 GPU ile tam ölçekli eğitmek için hazırlanan notebook.", "train_robust.csv, validation.csv, test.csv", "Eğitilmiş model safetensors ağırlıkları."]
    ]
    format_table(doc.add_table(rows=1, cols=4), [1.6, 2.3, 1.3, 1.3], headers_files, data_files)

    # -------------------------------------------------------------
    # BÖLÜM 6: KURULUM VE ÇALIŞTIRMA KILAVUZU
    # -------------------------------------------------------------
    add_heading_1(doc, "6. Kurulum, Yapılandırma ve Çalıştırma Kılavuzu")

    add_heading_2(doc, "6.1. Sistem Gereksinimleri")
    add_bullet(doc, "Python 3.9 veya Python 3.12 (64-bit).", "Python Sürümü:")
    add_bullet(doc, "Minimum 8 GB RAM (Önerilen: 16 GB). Çıkarım için CPU yeterlidir. Yeniden tam ölçekli model eğitimi için CUDA destekli Nvidia GPU (RTX 3060/4060 veya Google Colab T4) önerilir.", "Donanım:")
    add_bullet(doc, "Windows 10/11 x64 veya Ubuntu 22.04 LTS.", "İşletim Sistemi:")

    add_heading_2(doc, "6.2. Kurulum Adımları (PowerShell Örneği)")
    add_callout(
        doc,
        [
            "# 1. Çalışma klasörüne geçiniz",
            "cd c:\\Users\\nihle\\1.yazem\\hack\\dolandırılmasak",
            "",
            "# 2. Sanal ortam oluşturunuz ve etkinleştiriniz",
            "py -3.9 -m venv .venv",
            ".\\.venv\\Scripts\\Activate.ps1",
            "",
            "# 3. Bağımlılıkları yükleyiniz",
            "pip install -r requirements.txt",
            "pip install python-docx scikit-learn",
            "",
            "# 4. Veri kümelerini senkronize ediniz",
            "python build_datasets.py",
            "python build_stress_dataset.py"
        ],
        title="SANAL ORTAM VE BAĞIMLILIK KURULUM KOMUTLARI",
        box_type="info"
    )

    add_heading_2(doc, "6.3. Uygulama ve Web Sunucusunu Başlatma")
    add_callout(
        doc,
        [
            "# FastAPI sunucusunu 8000 portunda başlatınız",
            "uvicorn app:app --host 127.0.0.1 --port 8000 --reload",
            "",
            "# Web tarayıcınızdan arayüze erişiniz:",
            "http://127.0.0.1:8000",
            "",
            "# Dış dünyaya açmak için (İsteğe bağlı Ngrok tüneli):",
            ".\\ngrok.exe http 8000"
        ],
        title="UYGULAMA BAŞLATMA KOMUTLARI",
        box_type="success"
    )

    add_heading_2(doc, "6.4. Kapsamlı Test ve Deneyleri Çalıştırma")
    add_callout(
        doc,
        [
            "# 155 Senaryoluk Sosyal Mühendislik Stres Testi:",
            "python run_comprehensive_test.py --mode stress",
            "",
            "# 3.661 Satırlık Bilimsel Test Kümesi (300 örneklem):",
            "python run_comprehensive_test.py --mode test_set --sample 300",
            "",
            "# Linksiz E-posta Stres Testi (test_without_url.csv):",
            "python run_comprehensive_test.py --mode linkless --sample 300",
            "",
            "# Tüm testleri tek seferde çalıştırma:",
            "python run_comprehensive_test.py --mode all"
        ],
        title="DENEY VE TEST ÇERÇEVESİ KOMUTLARI",
        box_type="info"
    )

    # -------------------------------------------------------------
    # BÖLÜM 7: REST API VE KULLANICI ARAYÜZÜ
    # -------------------------------------------------------------
    add_heading_1(doc, "7. REST API Referansı ve Kullanıcı Arayüzü")

    add_heading_2(doc, "7.1. API Uç Noktaları")
    headers_api = ["Metot", "Endpoint", "İstek Gövdesi (Request Body)", "Açıklama & Dönen Yanıt"]
    data_api = [
        ["POST", "/predict", '{"text": "string"}', "Tekil mesaj analizi. Katman 1'de eşleşirse anında 'DOLANDIRICILIK_HIZLI_KAPI' döner; eşleşmezse Katman 2 hibrit çıkarımı ve aktif füzyon kararını döndürür."],
        ["POST", "/predict/compare", '{"text": "string"}', "Bilimsel kıyaslama endpoint'i. Mesajı hem Katman 1'den geçirir hem de Katman 2'deki 4 füzyon yönteminin (Attention-Gate, DST, Fuzzy, Bayesian) tüm sonuçlarını tek JSON'da döner."],
        ["POST", "/fusion/select", '{"method": "attention_gate"}', "Canlı sistemin varsayılan aktif füzyon yöntemini değiştirir. Seçenekler: attention_gate, dempster_shafer, fuzzy_logic, bayesian."],
        ["POST", "/feedback", '{"text": "...", "predicted_decision": "...", "user_feedback": "Yanlis"}', "Kullanıcı yanlış alarm bildirimi yaparsa, şüpheli kök kelimeleri otomatik ayıklayıp rules.json'a kalıcı olarak ekler."],
        ["GET", "/", "Yok", "Modern, karanlık modlu (dark mode), kart tabanlı interaktif web panosu HTML/JS yanıtı döner."]
    ]
    format_table(doc.add_table(rows=1, cols=4), [0.8, 1.4, 1.8, 2.5], headers_api, data_api)

    add_heading_2(doc, "7.2. Kullanıcı Arayüzü Özellikleri")
    add_body_p(
        doc,
        "FastAPI tarafından sunulan web arayüzü ('/'), modern siber güvenlik operasyon merkezlerinin (SOC) ihtiyaçlarına uygun koyu tema renk paleti (--bg-primary: #0a0e1a, indigo/violet/cyan gradyanlar) ve Google Fonts 'Inter' tipografisiyle inşa edilmiştir. Kullanıcı metni girdiğinde: (1) Katman 1 Erken Çıkış banner'ı, (2) BERTurk skoru, XAI manipülasyon yüzdesi ve nihai füzyon skoru sayaçları, (3) Karar kutusu (renk kodlu), (4) Tetiklenen ikna taktikleri dökümü ve (5) Doğru/Yanlış geri bildirim butonları anlık olarak görüntülenir."
    )

    # -------------------------------------------------------------
    # BÖLÜM 8: BİLİNEN SORUNLAR, SINIRLILIKLAR VE YOL HARİTASI
    # -------------------------------------------------------------
    add_heading_1(doc, "8. Bilinen Sorunlar, Sınırlılıklar ve Gelecek Yol Haritası")

    add_heading_2(doc, "8.1. Bilinen Teknik Sorunlar ve Sınırlılıklar")
    add_callout(
        doc,
        [
            "1. Modelin CPU Hızlı Modda Eğitilmiş Olması: 'saved_bertturk_phishing_model' klasöründeki mevcut kontrol noktası, 'train_model.py --fast' parametresiyle CPU üzerinde 800 örnek ve yalnızca 1 epoch ile eğitilmiştir. Bu durum modelin yüksek duyarlılık (Recall: %88-99) üretmesine karşın düşük özgüllük (Specificity: %10-14) sergilemesine ve yüksek yanlış alarm (FP) vermesine yol açmaktadır. Sistemin yüksek performansı, Katman 1 ve Füzyon katmanlarının BERTurk'ü dizginlemesi sayesinde elde edilmektedir.",
            "2. Ham Veri Setinde Üslup-Sınıf Sızıntısı (Tone Leakage): 'data_audit.json' kütüğünde belgelendiği üzere; ham veri setinde 'Urgent' ve 'Informational' üslupları %100 oltalama etiketine, 'Neutral' ve 'Notification' üslupları ise %100 meşru etiketine aittir. Yalnızca 'Formal' üslubu dengelidir. Model bu üslup kestirmesini ezberleme eğilimindedir.",
            "3. Gerçek Türkçe SMS Verisi Kıtlığı: IMC25 veri setinden yalnızca 95 ham Türkçe SMS ayrılabilmiştir. SMS tabanlı tehditler halen sentetik şablon zenginleştirmesiyle desteklenmektedir."
        ],
        title="DOĞRULANMIŞ TEKNİK SINIRLILIKLAR",
        box_type="warning"
    )

    add_heading_2(doc, "8.2. Planlanan Geliştirmeler ve Yol Haritası")
    headers_roadmap = ["Aşama", "Geliştirme Başlığı", "Hedeflenen Çözüm & Mimari İyileştirme", "Öncelik"]
    data_roadmap = [
        ["Aşama 1", "Tam Ölçekli GPU Eğitimi", "'train_on_colab.ipynb' kullanılarak 11.000+ satırlık 'train_robust.csv' veri kümesi üzerinde 3 epoch boyunca tam ince ayar yapılması ve ağırlıkların güncellenmesi.", "YÜKSEK"],
        ["Aşama 2", "Canlı Tehdit İstihbaratı Entegrasyonu", "Katman 1'e USOM (Ulusal Siber Olaylara Müdahale Merkezi) ve VirusTotal API sorgu önbelleği eklenmesi.", "ORTA"],
        ["Aşama 3", "Gerçek Türkçe SMS Veri Toplama", "Kullanıcı geri bildirimleri ve yasal izinli kaynaklardan 1.000+ gerçek Türkçe dolandırıcılık SMS'i derlenmesi.", "YÜKSEK"],
        ["Aşama 4", "Hafifletilmiş Mobil Model (ONNX / Quantization)", "BERTurk modelinin INT8 quantization ile ONNX formatına çevrilerek mobil cihazlarda doğrudan çalıştırılması.", "DÜŞÜK"]
    ]
    format_table(doc.add_table(rows=1, cols=4), [1.0, 1.8, 2.7, 1.0], headers_roadmap, data_roadmap)

    # Belgeyi Kaydet
    output_filename = "HEAF_Shield_Kapsamli_Teknik_Belge.docx"
    doc.save(output_filename)
    print(f"[BAŞARILI] 1. Belge oluşturuldu: {output_filename}")

if __name__ == "__main__":
    build_technical_document()
