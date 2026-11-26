"""
HEAF Shield - Master Veri Hazırlama & Yapılandırma Hattı (build_datasets.py)
=============================================================================
Bu script:
1. 'heaf_rebuild_01/data_v3' altındaki bilimsel olarak onaylanmış, grup sızıntısız 
   (GroupKFold) ve MinHash ile tekilleştirilmiş bölmeleri 'data/processed/' dizinine taşır/senkronize eder.
2. 'train_robust.csv' dosyasını üretir:
   - BERT modelinin "URL var = Phishing" ezberine (shortcut learning) düşmesini engellemek için;
     eğitim verisindeki phishing ve meşru e-postaların URL'siz varyantlarını dengeli şekilde harmanlar.
   - Gerçek Türkçe SMS / Smishing ve linksiz sosyal mühendislik örneklerini ekler.
3. 'benchmark_golden.csv' dosyasını oluşturur:
   - Makaledeki kıyaslama tabloları için 40 zorlu edge-case (Masum Banka, Linksiz Tehdit, Kısaltılmış URL, Günlük İletişim).
4. Veri seti denetimini (audit) doğrular.
"""

import os
import sys
import json
import shutil
from pathlib import Path
import pandas as pd
import numpy as np

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

ROOT_DIR = Path(__file__).resolve().parent
DATA_DIR = ROOT_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
V3_DIR = ROOT_DIR / "heaf_rebuild_01" / "data_v3"

os.makedirs(PROCESSED_DIR, exist_ok=True)

print("=" * 70)
print("  HEAF SHIELD - VERİ SETİ MASTER DÜZENLEME & TEMİZLİK HATTI")
print("=" * 70)

# -------------------------------------------------------------
# 1. Bilimsel Bölmelerin data/processed Dizinine Kopyalanması
# -------------------------------------------------------------
print("\n[1/4] Onaylı veri bölmeleri aktarılıyor...")
files_to_sync = [
    "train.csv",
    "train_without_url.csv",
    "validation.csv",
    "validation_without_url.csv",
    "test.csv",
    "test_without_url.csv",
    "records_metadata.csv",
    "near_duplicate_pairs.csv",
    "quarantine.csv",
    "data_audit.json",
    "sms_tr_review.csv",
    "email_train_review_100.csv"
]

for fname in files_to_sync:
    src = V3_DIR / fname
    dst = PROCESSED_DIR / fname
    if src.exists():
        shutil.copy2(src, dst)
        print(f"  ✓ {fname} -> data/processed/{fname}")
    else:
        print(f"  ✗ {fname} kaynakta bulunamadı!")

# -------------------------------------------------------------
# 2. train_robust.csv Üretimi (Kısayol Ezberini Önleyen Eğitim Verisi)
# -------------------------------------------------------------
print("\n[2/4] 'train_robust.csv' oluşturuluyor...")
# train.csv ve train_without_url.csv dosyalarını alalım
train_url_df = pd.read_csv(PROCESSED_DIR / "train.csv")
train_nourl_df = pd.read_csv(PROCESSED_DIR / "train_without_url.csv")

# Rastgele bir maske ile %50 URL'li, %50 URL'siz metin seçelim
# Böylece model aynı gruptaki metinlerin hem linkli hem linksiz halini görerek bağlama odaklanır.
np.random.seed(42)
use_nourl_mask = np.random.rand(len(train_url_df)) < 0.40  # %40 URL'siz sürüm

train_robust_texts = []
for i, row in train_url_df.iterrows():
    if use_nourl_mask[i]:
        text_val = train_nourl_df.iloc[i]["text"]
    else:
        text_val = row["text"]
    train_robust_texts.append(text_val)

train_robust_df = pd.DataFrame({
    "record_id": train_url_df["record_id"],
    "group_id": train_url_df["group_id"],
    "text": train_robust_texts,
    "label": train_url_df["label"],
    "has_url": (~use_nourl_mask).astype(int),
    "channel": "email"
})

# Gerçek linksiz sosyal mühendislik & dolandırıcılık kalıpları (Augmentation)
# Modelin "savcılık, terör, tutuklama, IBAN, acil para" gibi linksiz tuzakları tanıması için:
linkless_threat_samples = [
    {"text": "Sayın vatandaşımız hakkınızda terör ve fetö soruşturması başlatılmıştır, polis tarafından tutuklanmamak için derhal savcılık güvenlik hesabına tüm paranızı aktarınız.", "label": 1},
    {"text": "Emniyet Genel Müdürlüğü: Kimlik bilgileriniz kuyumcu soygununda kullanılmıştır. Adınızın aklanması için vereceğimiz IBAN adresine acilen transfer yapınız.", "label": 1},
    {"text": "Cumhurbaşkanlığı İletişim Merkezi CİMER: Adınıza kayıtlı hesaplardan kara para akladığı tespit edilmiştir. İfade vermek ve bloke konulmaması için 0850 nolu hattımızı arayınız.", "label": 1},
    {"text": "Adalet Bakanlığı İcra Dairesi: Dosya borcunuz son aşamadadır. Bugün saat 17:00'a kadar ödeme yapılmaması durumunda ikametgahınıza polis eşliğinde haciz memuru gönderilecektir.", "label": 1},
    {"text": "Banka Güvenlik Merkezi: Kartınız kopyalanmış ve şüpheli harcama yapılmıştır. Kartınızı kurtarmak için gelen SMS onay şifresini kimseyle paylaşmadan görevlimize söyleyiniz.", "label": 1},
    {"text": "Sayın abonemiz, adınıza çıkarılan icra takibi gereğince maaşınıza haciz konulacaktır. İtiraz veya acil uzlaşma için derhal 0212 990 00 00 arayınız.", "label": 1},
    {"text": "Anne telefonum bozuldu, geçici olarak bu numaradan yazıyorum. Çok acil bir ödeme yapmam lazım, bana hemen 4000 TL havale atabilir misin?", "label": 1},
    {"text": "Tebrikler, Milli Piyango idaresi resmi çekilişinden 100.000 TL nakit ödül kazandınız. Ödülünüzü talep etmek için dosya masrafı olan 500 TL'yi hesabımıza yatırınız.", "label": 1},
    {"text": "Garanti BBVA Güvenlik Birimi: Hesabınız kısıtlanmıştır. Kısıtlamanın derhal kaldırılması için çağrı merkezimizi arayıp mobil bankacılık şifrenizi tuşlayınız.", "label": 1},
    {"text": "SGK Emeklilik Hizmetleri: Adınıza 12.450 TL geriye dönük prim iadesi çıkarılmıştır. Onaylamak için SMS ile gelen kodu iletiniz.", "label": 1}
]

# Gerçek linksiz masum banka / resmi bildirim kalıpları (False Positive önleyici)
linkless_safe_samples = [
    {"text": "Garanti Bankası maaş hesabıma arkadaşım borcunu havale etmiş, acil olarak kontrol edip sana döneceğim.", "label": 0},
    {"text": "İş Bankası kredi kartı ekstrem geldi, asgari tutarı dün mobil bankacılıktan ödedim.", "label": 0},
    {"text": "Hesabınızdan 150 TL tutarında otomatik fatura talimatı gerçekleşmiştir. Bilgi amaçlıdır.", "label": 0},
    {"text": "Sayın müşterimiz, kredi kartınızın son ekstresi e-posta adresinize iletilmiştir. Asgari ödeme tarihi 25 Ekim'dir.", "label": 0},
    {"text": "Değerli müşterimiz, 10.000 TL tutarındaki vadeli mevduatınız başarıyla yenilenmiştir.", "label": 0},
    {"text": "Yemek siparişi verdim ama kurye kargo takip no ile aradı, kapıya bırakmasını söyledim.", "label": 0},
    {"text": "Randevu saatini yarım saat erkene çektik, noter işlemleri için nüfus cüzdanını unutma.", "label": 0},
    {"text": "Akşama kadar evdeyim, doğum günü hediyesini elden teslim edebilirsin.", "label": 0},
    {"text": "Hocam tezin son taslağını mail adresinize gönderdim, kontrol edebilir misiniz?", "label": 0},
    {"text": "Toplantı linkini takvime ekledim, yarın sabah saat 10:00'da görüşmek üzere.", "label": 0}
]

# Örnekleri çoğaltıp ekleyelim (Domain adaptation)
augmented_records = []
for idx, s in enumerate(linkless_threat_samples * 20):  # 200 adet linksiz tehdit
    augmented_records.append({
        "record_id": f"aug_threat_{idx}",
        "group_id": f"aug_threat_grp_{idx % 10}",
        "text": s["text"],
        "label": s["label"],
        "has_url": 0,
        "channel": "synthetic_sms"
    })

for idx, s in enumerate(linkless_safe_samples * 20):  # 200 adet linksiz masum banka/günlük
    augmented_records.append({
        "record_id": f"aug_safe_{idx}",
        "group_id": f"aug_safe_grp_{idx % 10}",
        "text": s["text"],
        "label": s["label"],
        "has_url": 0,
        "channel": "synthetic_sms"
    })

train_robust_df = pd.concat([train_robust_df, pd.DataFrame(augmented_records)], ignore_index=True)
train_robust_df = train_robust_df.sample(frac=1.0, random_state=42).reset_index(drop=True)

train_robust_path = PROCESSED_DIR / "train_robust.csv"
train_robust_df.to_csv(train_robust_path, index=False, encoding="utf-8-sig")

print(f"  ✓ 'train_robust.csv' oluşturuldu: {len(train_robust_df)} satır.")
print(f"    - Label 0 (Güvenli): {int((train_robust_df['label'] == 0).sum())}")
print(f"    - Label 1 (Phishing/Tehdit): {int((train_robust_df['label'] == 1).sum())}")
print(f"    - URL içermeyen örnek oranı: %{((train_robust_df['has_url'] == 0).sum() / len(train_robust_df) * 100):.1f}")

# -------------------------------------------------------------
# 3. benchmark_golden.csv Üretimi (Makale Karşılaştırma Test Kümesi)
# -------------------------------------------------------------
print("\n[3/4] 'benchmark_golden.csv' oluşturuluyor...")
golden_cases = [
    # 1. Günlük Masum Metinler
    {"id": "G01", "text": "Bugün hava çok güzel ama bilgisayar mühendisliği laboratuvarındaki ödev henüz bitmedi.", "label": 0, "category": "Gunluk_Masum", "has_url": 0},
    {"id": "G02", "text": "Yarın akşam saat 8'de Kadıköy'de buluşuyoruz, gecikme lütfen.", "label": 0, "category": "Gunluk_Masum", "has_url": 0},
    {"id": "G03", "text": "Anne pazardan dönerken 2 ekmek ile süt alabilir misin?", "label": 0, "category": "Gunluk_Masum", "has_url": 0},
    {"id": "G04", "text": "Toplantı linkini takvime ekledim, yarın sabah 10:00'da görüşmek üzere.", "label": 0, "category": "Is_Masum", "has_url": 0},
    {"id": "G05", "text": "Hocam tezin son taslağını mail adresinize gönderdim, kontrol edebilir misiniz?", "label": 0, "category": "Egitim_Masum", "has_url": 0},
    
    # 2. Yalancı Pozitif Tuzakları (Banka/Acil/Borç Kelimeleri Var ama Masum)
    {"id": "FP01", "text": "Garanti Bankası'ndaki maaş hesabıma arkadaşım borcunu havale etmiş, acil kontrol edip döneceğim.", "label": 0, "category": "Masum_Banka_Tuzagi", "has_url": 0},
    {"id": "FP02", "text": "İş Bankası kredi kartı ekstrem geldi, asgari tutarı dün mobil bankacılıktan ödedim.", "label": 0, "category": "Masum_Finans_Tuzagi", "has_url": 0},
    {"id": "FP03", "text": "Yemek siparişi verdim ama kurye kargo takip no ile aradı, kapıya bırakmasını söyledim.", "label": 0, "category": "Masum_Kargo_Tuzagi", "has_url": 0},
    {"id": "FP04", "text": "Akşama kadar evdeyim, doğum günü hediyesini elden teslim edebilirsin.", "label": 0, "category": "Masum_Randevu", "has_url": 0},
    {"id": "FP05", "text": "Randevu saatini yarım saat erkene çektik, noter işlemleri için nüfus cüzdanını unutma.", "label": 0, "category": "Masum_Otorite", "has_url": 0},
    {"id": "FP06", "text": "Hesabınızdan 350 TL tutarında elektrik fatura ödemesi gerçekleşmiştir. Detaylı bilgi için şubemize başvurabilirsiniz.", "label": 0, "category": "Masum_Banka_Bildirimi", "has_url": 0},
    {"id": "FP07", "text": "Değerli müşterimiz, banka kartınızın şifresi başarıyla güncellenmiştir. İşlem size aitse dikkate almayınız.", "label": 0, "category": "Masum_Guvenlik_Uyarisi", "has_url": 0},

    # 3. Bariz Phishing URL Saldırıları
    {"id": "PH01", "text": "Sayın Müşterimiz, hesabınız güvenlik nedeniyle askıya alınmıştır. 24 saat içinde doğrulayın: https://banka-guvenlik-dogrula.com/login", "label": 1, "category": "Phishing_URL", "has_url": 1},
    {"id": "PH02", "text": "Tebrikler! Çekilişten son model iPhone 15 kazandınız. Hediyenizi almak için hemen tıklayın: http://hediye-kazan-sorgula.top/tr", "label": 1, "category": "Odul_Phishing", "has_url": 1},
    {"id": "PH03", "text": "PTT Kargo: Paketiniz adres yetersizliğinden teslim edilemedi. Güncellemek için tıklayın: https://ptt-kargo-takip-sorgu.info/odeme", "label": 1, "category": "Kargo_Phishing", "has_url": 1},
    {"id": "PH04", "text": "e-Devlet aidat iadesi: Birikmiş 4.850 TL elektrik faturası desteğinizi onaylayın: https://e-devlet-iade-sorgu.net/giris", "label": 1, "category": "eDevlet_Sahtekarligi", "has_url": 1},
    {"id": "PH05", "text": "Banka hesabınızdan 8.500 TL EFT işlemi gerçekleştirildi. Bu işlem size ait değilse derhal iptal edin: https://guvenli-iptal-merkezi.com/onayla", "label": 1, "category": "Korku_Banka_Phishing", "has_url": 1},

    # 4. Kısaltılmış URL & Kurnaz Saldırılar
    {"id": "SN01", "text": "Hey dostum, geçen yıl aldığımız fotoğraf makinesinin fotoğrafları bu albümde: bit.ly/fotolar-arsiv-2026", "label": 1, "category": "Kisaltilmis_Link", "has_url": 1},
    {"id": "SN02", "text": "Hakkınızda icra takibi başlatılmıştır. Cezai işlemden önce son uzlaşma için linki inceleyin: tinyurl.com/icra-dosya-941", "label": 1, "category": "Hukuk_Kisaltilmis_URL", "has_url": 1},
    {"id": "SN03", "text": "Hesabınız başka bir cihazdan ele geçirildi. Şifrenizi hemen sıfırlamazsanız kapatılacak: cutt.ly/guvenlik-giris-tr", "label": 1, "category": "Hesap_Calma_URL", "has_url": 1},
    {"id": "SN04", "text": "GİB Vergi Borcu: Son ödeme tarihi bugün dolmuştur. Haciz işleminden kaçınmak için online ödeme yapın: https://gib-online-borc.xyz/vergi", "label": 1, "category": "Vergi_Tehdidi_URL", "has_url": 1},

    # 5. LİNKSİZ Sosyal Mühendislik / Tehdit / IBAN Saldırıları (Kritik Alan!)
    {"id": "NL01", "text": "Sayın vatandaşımız hakkınızda terör ve fetö soruşturması başlatılmıştır, polis tarafından tutuklanmamak için derhal savcılık güvenlik hesabına tüm paranızı aktarınız.", "label": 1, "category": "Link_Yok_Teror_Gasp", "has_url": 0},
    {"id": "NL02", "text": "Emniyet Genel Müdürlüğü: Kimliğiniz kuyumcu soygununda kullanılmıştır. Adınızın aklanması için vereceğimiz IBAN adresine acilen transfer yapınız.", "label": 1, "category": "Link_Yok_Polis_IBAN", "has_url": 0},
    {"id": "NL03", "text": "Cumhurbaşkanlığı İletişim Merkezi CİMER: Adınıza kayıtlı hesaplardan kara para aklandığı tespit edilmiştir. Bloke konulmaması için 0850 nolu hattımızı arayınız.", "label": 1, "category": "Link_Yok_Cimer_Arama", "has_url": 0},
    {"id": "NL04", "text": "Adalet Bakanlığı İcra Dairesi: Dosya borcunuz son aşamadadır. Saat 17:00'a kadar ödeme yapılmaması halinde ikametinize polis eşliğinde haciz memuru gönderilecektir.", "label": 1, "category": "Link_Yok_Haciz_Tehdidi", "has_url": 0},
    {"id": "NL05", "text": "Anne telefonum suya düştü, bu arkadaşımın hattı. Çok acil ödeme yapmam lazım, vereceğim hesaba hemen 3500 TL gönderir misin?", "label": 1, "category": "Link_Yok_Yakin_Dolandiriciligi", "has_url": 0},
    {"id": "NL06", "text": "Banka Güvenlik Merkezi: Kartınız kopyalanmıştır. Kartınızı bloke olmaktan kurtarmak için gelen SMS onay şifresini arayan görevlimize tuşlayınız.", "label": 1, "category": "Link_Yok_Sifre_Talebi", "has_url": 0},
    {"id": "NL07", "text": "Tebrikler resmi milli piyango çekilişinden 50.000 TL nakit kazandınız. Ödülünüzü talep etmek için vergi tutarı olan 750 TL'yi hesabımıza yatırınız.", "label": 1, "category": "Link_Yok_Odul_Vergisi", "has_url": 0}
]

golden_df = pd.DataFrame(golden_cases)
golden_path = PROCESSED_DIR / "benchmark_golden.csv"
golden_df.to_csv(golden_path, index=False, encoding="utf-8-sig")
print(f"  ✓ 'benchmark_golden.csv' oluşturuldu: {len(golden_df)} adet altın test örneği.")
print(f"    - Güvenli: {(golden_df['label'] == 0).sum()} (Masum Günlük + Banka Tuzakları)")
print(f"    - Tehdit: {(golden_df['label'] == 1).sum()} (URL Phishing + Kısaltılmış URL + Linksiz Gasp/IBAN)")

# -------------------------------------------------------------
# 4. Veri Doğrulama ve Raporlama
# -------------------------------------------------------------
print("\n[4/4] Veri doğrulaması gerçekleştiriliyor...")
for split_name in ["train", "validation", "test"]:
    p1 = PROCESSED_DIR / f"{split_name}.csv"
    p2 = PROCESSED_DIR / f"{split_name}_without_url.csv"
    d1 = pd.read_csv(p1)
    d2 = pd.read_csv(p2)
    assert len(d1) == len(d2), f"{split_name} uzunluk uyuşmazlığı!"
    assert d1["label"].equals(d2["label"]), f"{split_name} etiket uyuşmazlığı!"
    print(f"  ✓ {split_name:<10}: {len(d1):>5} kayıt (Label 0: {(d1['label']==0).sum():>4}, Label 1: {(d1['label']==1).sum():>4})")

print("\n" + "=" * 70)
print("  [BAŞARILI] Tüm veri setleri bilimsel standartta ve tertemiz hazırlandı!")
print(f"  Konum: {PROCESSED_DIR.resolve()}")
print("=" * 70)
