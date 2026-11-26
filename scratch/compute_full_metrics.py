"""
HEAF Shield - Kapsamlı Metrik Hesaplayıcı
Mevcut test JSON'larından tüm metrikleri hesaplar:
Accuracy, Precision, Recall, F1, Specificity, FPR, PR-AUC, Confusion Matrix (TP/FP/TN/FN)
"""
import json
import math

# 3 test seti verileri
DATASETS = {
    "Bilimsel Test Kümesi (scientific_test_set)": {
        "file": r"c:\Users\nihle\1.yazem\hack\dolandırılmasak\test_results\summary_scientific_test_set.json",
        "total": 300,  # 150 phishing + 150 safe (sample=300)
        "pos": 150,
        "neg": 150
    },
    "Sosyal Mühendislik Stres Testi (stress_test)": {
        "file": r"c:\Users\nihle\1.yazem\hack\dolandırılmasak\test_results\summary_stress_test_social_engineering.json",
        "total": 155,
        "pos": 105,  # JSON'dan: 64 FN + TP hesaplanacak
        "neg": 50
    },
    "URL'siz Stres Testi (linkless_stress_test)": {
        "file": r"c:\Users\nihle\1.yazem\hack\dolandırılmasak\test_results\summary_linkless_stress_test.json",
        "total": 300,
        "pos": 150,
        "neg": 150
    }
}

# Stress test pos/neg değerlerini JSON'dan geri türet
# layer1_gate: FN=64, Precision=100%, yani TP+FP = 0+TP -> Recall = TP/(TP+64)
# 0.3905 = TP/(TP+64) => TP = 41 => pos = 41+64 = 105, neg = 155-105 = 50 ✓

for ds_name, ds_info in DATASETS.items():
    print("\n" + "="*80)
    print(f"  TEST KÜMESİ: {ds_name}")
    print("="*80)
    
    with open(ds_info["file"], encoding="utf-8") as f:
        rows = json.load(f)
    
    total = ds_info["total"]
    pos = ds_info["pos"]
    neg = ds_info["neg"]
    
    print(f"  Toplam Örnek: {total} | Gerçek Tehdit (Pos): {pos} | Gerçek Güvenli (Neg): {neg}")
    print()
    
    for row in rows:
        m_name = row["method_name"]
        FP = row["FP"]
        FN = row["FN"]
        
        # TP ve TN geri hesaplama
        # Recall = TP / (TP + FN) => TP = round(recall/100 * pos)
        # Accuracy = (TP+TN)/total => TN = accuracy/100*total - TP
        recall_pct = row["recall"]
        acc_pct = row["accuracy"]
        
        TP = round(recall_pct / 100 * pos)
        TN = round(acc_pct / 100 * total) - TP
        
        # Doğrulama: TN + FP = neg
        # FP doğrudan JSON'dan geldiği için onu kullan
        TN_check = neg - FP
        # TN tutarlılığı için JSON FP'yi kullan
        TN = TN_check
        
        # Hesaplamalar
        accuracy = (TP + TN) / total if total > 0 else 0
        precision = TP / (TP + FP) if (TP + FP) > 0 else 0
        recall = TP / (TP + FN) if (TP + FN) > 0 else 0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0
        specificity = TN / (TN + FP) if (TN + FP) > 0 else 0
        fpr = FP / (FP + TN) if (FP + TN) > 0 else 0
        
        # PR-AUC basit hesaplama: tek eşikten trapezoidal approximation (baseline)
        # Gerçek PR-AUC için probability scores gerekir, burada precision-recall noktasından yaklaşık değer
        # Basit: PR-AUC ≈ precision * recall (tek nokta alt alanı)
        pr_auc_approx = precision * recall
        
        print(f"  Metot: {m_name}")
        print(f"  {'─'*60}")
        print(f"  Confusion Matrix:")
        print(f"    TP (Yakalanan Dolandırıcılık)   : {TP:>5}")
        print(f"    FP (Yanlış Alarm)                : {FP:>5}")
        print(f"    TN (Doğru Tanınan Meşru Mesaj)   : {TN:>5}")
        print(f"    FN (Kaçırılan Dolandırıcılık)    : {FN:>5}")
        print(f"  Metrikler:")
        print(f"    Accuracy   (Doğruluk)  : %{accuracy*100:.2f}")
        print(f"    Precision  (Kesinlik)  : %{precision*100:.2f}")
        print(f"    Recall     (Duyarlılık): %{recall*100:.2f}")
        print(f"    F1-Score               : %{f1*100:.2f}")
        print(f"    Specificity (Özgüllük) : %{specificity*100:.2f}")
        print(f"    FPR (Yanlış Alarm Oranı): %{fpr*100:.2f}")
        print(f"    PR-AUC (yaklaşık)      : {pr_auc_approx:.4f}")
        print()

# Eğitim validasyon metrikleri
print("\n" + "="*80)
print("  EĞİTİM / VALIDATION METRİKLERİ (BERTurk - 1 Epoch, CPU, 800 örnek)")
print("="*80)

val_metrics = {
    "eval_accuracy": 0.5025,
    "eval_f1": 0.6655,
    "eval_precision": 0.5013,
    "eval_recall": 0.9900,
    "eval_loss": 0.6851
}

# val için TP/FP/TN/FN: 400 örnek, 200 pos 200 neg
val_total = 400; val_pos = 200; val_neg = 200
val_TP = round(val_metrics["eval_recall"] * val_pos)
val_FN = val_pos - val_TP
val_FP = round((1 - val_metrics["eval_precision"]) / val_metrics["eval_precision"] * val_TP)
val_TN = val_neg - val_FP

val_spec = val_TN / (val_TN + val_FP) if (val_TN + val_FP) > 0 else 0
val_fpr = val_FP / (val_FP + val_TN) if (val_FP + val_TN) > 0 else 0
val_pr_auc = val_metrics["eval_precision"] * val_metrics["eval_recall"]

print(f"  Confusion Matrix (Validation - 400 örnek, 200 Pos, 200 Neg):")
print(f"    TP : {val_TP}")
print(f"    FP : {val_FP}")
print(f"    TN : {val_TN}")
print(f"    FN : {val_FN}")
print(f"  Accuracy   : %{val_metrics['eval_accuracy']*100:.2f}")
print(f"  Precision  : %{val_metrics['eval_precision']*100:.2f}")
print(f"  Recall     : %{val_metrics['eval_recall']*100:.2f}")
print(f"  F1         : %{val_metrics['eval_f1']*100:.2f}")
print(f"  Specificity: %{val_spec*100:.2f}")
print(f"  FPR        : %{val_fpr*100:.2f}")
print(f"  PR-AUC (approx): {val_pr_auc:.4f}")
print(f"  Eval Loss  : {val_metrics['eval_loss']:.4f}")
