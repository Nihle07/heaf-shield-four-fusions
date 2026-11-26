"""
HEAF Shield - Asama 1: Veri Temizligi Pipeline
===============================================
Bu script, egitim verilerini temizler ve dengeli train_pool.csv olusturur.
"""

import os
import sys
from typing import Any

# Windows konsolunda UTF-8 encoding destegi
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')  # type: ignore

import pandas as pd

RAW_DIR = "data/raw"
OUTPUT_DIR = "data/processed"
os.makedirs(OUTPUT_DIR, exist_ok=True)

dfs: list[Any] = []
stats = {}

# ================================================================
# 1. Turkce Phishing E-postalari (tr_phishing.csv)
# ================================================================
print("=" * 60)
print("1. Turkce Phishing Verisi Yukleniyor...")
phish_path = os.path.join(RAW_DIR, "tr_phishing.csv")
if os.path.exists(phish_path):
    df_phish: Any = pd.read_csv(phish_path, on_bad_lines='skip', encoding='utf-8')
    temp_phish: Any = pd.DataFrame({
        'text': df_phish['email_with_url'].astype(str),
        'label': 1,
        'source': 'tr_phishing'
    })

    temp_phish = temp_phish[temp_phish['text'].str.len() > 20]
    temp_phish = temp_phish[temp_phish['text'] != 'nan']
    temp_phish = temp_phish.drop_duplicates(subset=['text'])

    dfs.append(temp_phish)
    stats['tr_phishing'] = {'total': len(temp_phish), 'label': 1}
    print(f"   -> {len(temp_phish)} satir eklendi (label=1)")
else:
    print(f"   [UYARI] {phish_path} bulunamadi!")

# ================================================================
# 2. Turkce Guvenli E-postalari (tr_legitimate.csv)  
# ================================================================
print("\n2. Turkce Guvenli Verisi Yukleniyor...")
legit_path = os.path.join(RAW_DIR, "tr_legitimate.csv")
if os.path.exists(legit_path):
    df_legit: Any = pd.read_csv(legit_path, on_bad_lines='skip', encoding='utf-8')
    temp_legit: Any = pd.DataFrame({
        'text': df_legit['email_with_url'].astype(str),
        'label': 0,
        'source': 'tr_legitimate'
    })

    temp_legit = temp_legit[temp_legit['text'].str.len() > 20]
    temp_legit = temp_legit[temp_legit['text'] != 'nan']
    temp_legit = temp_legit.drop_duplicates(subset=['text'])

    dfs.append(temp_legit)
    stats['tr_legitimate'] = {'total': len(temp_legit), 'label': 0}
    print(f"   -> {len(temp_legit)} satir eklendi (label=0)")
else:
    print(f"   [UYARI] {legit_path} bulunamadi!")

# ================================================================
# 3. Turkce Smishing SMS'leri (sadece Turkish dil filtreli)
# ================================================================
print("\n3. Turkce Smishing Verisi Yukleniyor (dil filtreli)...")
smishing_path = os.path.join(RAW_DIR, "smishing_imc25.csv")
if os.path.exists(smishing_path):
    df_smishing: Any = pd.read_csv(smishing_path, on_bad_lines='skip', encoding='utf-8')
    df_tr_smishing = df_smishing[df_smishing['language'] == 'Turkish'].copy()

    temp_smish: Any = pd.DataFrame({
        'text': df_tr_smishing['text'].astype(str),
        'label': 1,
        'source': 'smishing_turkish'
    })

    temp_smish = temp_smish[temp_smish['text'].str.len() > 10]
    temp_smish = temp_smish[temp_smish['text'] != 'nan']
    temp_smish = temp_smish.drop_duplicates(subset=['text'])

    dfs.append(temp_smish)
    stats['smishing_turkish'] = {'total': len(temp_smish), 'label': 1}
    print(f"   -> {len(temp_smish)} satir eklendi (label=1)")
    print(f"   (Not: Toplam {len(df_smishing)} smishing kaydindan sadece Turkce olan {len(temp_smish)} tanesi alindi)")
else:
    print(f"   [UYARI] {smishing_path} bulunamadi!")

# ================================================================
# 4. Birlestirme ve Son Temizlik
# ================================================================
print("\n" + "=" * 60)
print("4. Veriler Birlestiriliyor...")
if not dfs:
    raise RuntimeError("Hicbir veri seti yuklenemedi! Lutfen data/raw klasorunu kontrol edin.")

final_df: Any = pd.concat(dfs, ignore_index=True)
final_df = final_df.dropna(subset=['text'])
final_df = final_df.drop_duplicates(subset=['text'])
final_df = final_df[final_df['text'].str.len() >= 20]

print("\n--- Birlestirme Sonrasi Istatistikler ---")
print(f"Toplam satir: {len(final_df)}")
n_safe = int((final_df['label'] == 0).sum())
n_phishing = int((final_df['label'] == 1).sum())
print(f"Label 0 (Guvenli):  {n_safe}")
print(f"Label 1 (Phishing): {n_phishing}")

ratio = (n_phishing / n_safe) if n_safe > 0 else 1.0
print(f"Phishing/Guvenli orani: {ratio:.2f}")

# ================================================================
# 5. Sinif Dengesi Kontrolu ve Dengeleme
# ================================================================
print("\n5. Sinif Dengesi Kontrol Ediliyor...")
if n_phishing > n_safe > 0:
    print(f"   Phishing ({n_phishing}) > Guvenli ({n_safe}) -> Guvenli veri oversampling yapiliyor...")
    df_safe = final_df[final_df['label'] == 0]
    df_phish = final_df[final_df['label'] == 1]
    df_safe_oversampled = df_safe.sample(n=n_phishing, replace=True, random_state=42)
    final_df = pd.concat([df_safe_oversampled, df_phish], ignore_index=True)
elif n_safe > n_phishing > 0:
    print(f"   Guvenli ({n_safe}) > Phishing ({n_phishing}) -> Phishing veri oversampling yapiliyor...")
    df_safe = final_df[final_df['label'] == 0]
    df_phish = final_df[final_df['label'] == 1]
    df_phish_oversampled = df_phish.sample(n=n_safe, replace=True, random_state=42)
    final_df = pd.concat([df_safe, df_phish_oversampled], ignore_index=True)
else:
    print("   Sinif dengesi zaten saglanmis.")

# Karistir
final_df = final_df.sample(frac=1.0, random_state=42).reset_index(drop=True)

# ================================================================
# 6. Kaydet
# ================================================================
final_df_with_source = final_df.copy()
final_df_train = final_df[['text', 'label']]

output_path = os.path.join(OUTPUT_DIR, "train_pool.csv")
output_path_detailed = os.path.join(OUTPUT_DIR, "train_pool_with_source.csv")

final_df_train.to_csv(output_path, index=False, encoding='utf-8')
final_df_with_source.to_csv(output_path_detailed, index=False, encoding='utf-8')

print("\n" + "=" * 60)
print("[BASARILI] Temiz veri kaydedildi!")
print(f"   Egitim dosyasi: {output_path} ({len(final_df_train)} satir)")
print(f"   Detayli dosya:  {output_path_detailed}")
print("\n--- OZET DAGILIM ---")
print(f"   Label 0 (Guvenli):  {int((final_df['label']==0).sum())}")
print(f"   Label 1 (Phishing): {int((final_df['label']==1).sum())}")
print(f"   Toplam: {len(final_df)}")

# ================================================================
# 7. Veri Kalitesi Dogrulama
# ================================================================
print("\n--- VERI KALITESI DOGRULAMA ---")
print(f"   NaN metin sayisi: {final_df['text'].isna().sum()}")
print(f"   Duplicate metin: {final_df['text'].duplicated().sum()}")
print(f"   Ortalama metin uzunlugu: {final_df['text'].str.len().mean():.0f} karakter")
print(f"   Min metin uzunlugu: {final_df['text'].str.len().min():.0f} karakter")
print(f"   Max metin uzunlugu: {final_df['text'].str.len().max():.0f} karakter")

tr_words = ['bir', ' ve ', ' ile ', 'icin', 'sayin', 'lutfen', 'merhaba', 'hesab', 'banka']
tr_count = sum(1 for t in final_df['text'] if any(w in str(t).lower() for w in tr_words))
print(f"   Turkce-benzeri metin orani: {tr_count}/{len(final_df)} ({tr_count/len(final_df)*100:.1f}%)")
print("=" * 60)
