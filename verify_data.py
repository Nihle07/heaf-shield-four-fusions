"""
HEAF Shield - Bağımsız Veri Seti Doğrulama ve Sızıntı Kontrolü (verify_data.py)
"""
import json
import sys
from pathlib import Path
import pandas as pd

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

root = Path(__file__).resolve().parent / "data" / "processed"

print("=" * 70)
print("  VERİ SETİ BAĞIMSIZ DOĞRULAMA (VERIFY_DATA)")
print("=" * 70)

# 1. Bölme Bütünlüğü Kontrolleri
parts = []
for split in ["train", "validation", "test"]:
    df = pd.read_csv(root / f"{split}.csv")
    alt = pd.read_csv(root / f"{split}_without_url.csv")
    assert df.record_id.is_unique, f"{split}: record_id tekil değil!"
    assert df.text.notna().all() and df.text.str.strip().ne("").all(), f"{split}: Boş metin var!"
    assert set(df.label.unique()) == {0, 1}, f"{split}: Eksik sınıf!"
    assert df.source_file.isin(["tr_phishing.csv", "tr_legitimate.csv"]).all()
    assert list(df.record_id) == list(alt.record_id), f"{split}: URL'li ve URL'siz ID uyuşmazlığı!"
    assert list(df.label) == list(alt.label), f"{split}: Etiket uyuşmazlığı!"
    assert list(df.group_id) == list(alt.group_id), f"{split}: Grup uyuşmazlığı!"
    df["split"] = split
    df["alternate_text"] = alt.text
    parts.append(df)

all_rows = pd.concat(parts, ignore_index=True)
assert all_rows.record_id.is_unique, "Genel havuzda mükerrer record_id!"
assert all_rows.groupby("group_id").split.nunique().max() == 1, "Grup Sızıntısı (Group Leakage) Tespit Edildi!"
assert all_rows.groupby("text").split.nunique().max() == 1, "Birebir Metin Sızıntısı Tespit Edildi!"
assert all_rows.groupby("alternate_text").split.nunique().max() == 1, "URL'siz Metin Sızıntısı Tespit Edildi!"

# 2. Yakın Tekrar / Şablon Çifti Kontrolü
id_to_group = all_rows.set_index("record_id").group_id.to_dict()
pairs = pd.read_csv(root / "near_duplicate_pairs.csv")
assert all(id_to_group[r.left_id] == id_to_group[r.right_id] for r in pairs.itertuples()), "Yakın tekrar çiftleri farklı gruplara dağılmış!"

# 3. train_robust.csv Kontrolü
robust = pd.read_csv(root / "train_robust.csv")
assert robust.text.notna().all(), "train_robust içinde NaN metin var!"
assert len(robust) >= 10983, "train_robust boyutu beklenenden küçük!"

# 4. benchmark_golden.csv Kontrolü
golden = pd.read_csv(root / "benchmark_golden.csv")
assert set(golden.columns) >= {"id", "text", "label", "category", "has_url"}
assert len(golden) > 20

print(f"✓ Toplam e-posta kaydı: {len(all_rows)}")
print(f"✓ Ayrık gruplar (Zero Group Leakage): {all_rows.group_id.nunique()} grup")
print(f"✓ Yakın tekrar şablon çiftleri: {len(pairs)} çift (tamamı aynı bölmede izole)")
print(f"✓ train_robust.csv: {len(robust)} kayıt hazır")
print(f"✓ benchmark_golden.csv: {len(golden)} zorlu test senaryosu hazır")
print("=" * 70)
print("[BAŞARILI] Tüm veri bütünlüğü testleri hatasız geçti!")
print("=" * 70)
