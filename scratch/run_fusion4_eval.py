"""
HEAF Shield - 4 Füzyon Yöntemi Metrik Hesaplayıcı
Attention-Gate, Dempster-Shafer, Fuzzy Logic, Bayesian
Çıktı: belgeler/HEAF_Shield_Fuzyon_Metrikleri.docx
"""
import os, sys, json, time
sys.path.insert(0, r"c:\Users\nihle\1.yazem\hack\dolandırılmasak")
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

import pandas as pd
import numpy as np
from docx import Document
from docx.shared import Pt, RGBColor, Cm, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

# ---- App'i import et ----
from app import predict_compare_all, MessageRequest, check_layer1_fast_path

FUSION_METHODS = ["attention_gate", "dempster_shafer", "fuzzy_logic", "bayesian"]
FUSION_LABELS = {
    "attention_gate":  "Attention-Gate (Dinamik)",
    "dempster_shafer": "Dempster-Shafer (DST)",
    "fuzzy_logic":     "Fuzzy Logic (Bulanık)",
    "bayesian":        "Bayesian Füzyon",
}

DATASETS = [
    {
        "name": "Sosyal Mühendislik Stres Testi",
        "path": r"c:\Users\nihle\1.yazem\hack\dolandırılmasak\data\processed\stress_test_social_engineering.csv",
        "sample": 0,
    },
    {
        "name": "Bilimsel Test Kümesi",
        "path": r"c:\Users\nihle\1.yazem\hack\dolandırılmasak\data\processed\test.csv",
        "sample": 300,
    },
    {
        "name": "URL'siz (Linksiz) Stres Testi",
        "path": r"c:\Users\nihle\1.yazem\hack\dolandırılmasak\data\processed\test_without_url.csv",
        "sample": 300,
    },
]

def compute_metrics(TP, FP, TN, FN):
    total = TP + FP + TN + FN
    accuracy   = (TP + TN) / total if total > 0 else 0
    precision  = TP / (TP + FP)   if (TP + FP) > 0 else 0
    recall     = TP / (TP + FN)   if (TP + FN) > 0 else 0
    f1         = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0
    specificity= TN / (TN + FP)   if (TN + FP) > 0 else 0
    fpr        = FP / (FP + TN)   if (FP + TN) > 0 else 0
    pr_auc     = precision * recall  # tek eşik yaklaşımı
    return dict(accuracy=accuracy, precision=precision, recall=recall,
                f1=f1, specificity=specificity, fpr=fpr, pr_auc=pr_auc)

def evaluate_dataset(df):
    counters = {m: {"TP":0,"FP":0,"TN":0,"FN":0} for m in FUSION_METHODS}
    pos = int((df['label']==1).sum())
    neg = int((df['label']==0).sum())

    for _, row in df.iterrows():
        text   = str(row["text"])
        y_true = int(row["label"])
        res    = predict_compare_all(MessageRequest(text=text))
        fusions = res["fusion_comparisons"]

        decisions = {
            "attention_gate":  0 if fusions["attention_gate"]["decision"]  == "GUVENLI" else 1,
            "dempster_shafer": 0 if fusions["dempster_shafer"]["decision"] == "GUVENLI" else 1,
            "fuzzy_logic":     0 if fusions["fuzzy_logic"]["decision"]     == "GUVENLI" else 1,
            "bayesian":        0 if fusions["bayesian"]["decision"]        == "GUVENLI" else 1,
        }

        for m, pred in decisions.items():
            if   pred==1 and y_true==1: counters[m]["TP"] += 1
            elif pred==1 and y_true==0: counters[m]["FP"] += 1
            elif pred==0 and y_true==0: counters[m]["TN"] += 1
            elif pred==0 and y_true==1: counters[m]["FN"] += 1

    results = {}
    for m in FUSION_METHODS:
        c = counters[m]
        metrics = compute_metrics(c["TP"], c["FP"], c["TN"], c["FN"])
        results[m] = {**c, **metrics}
    return results, pos, neg

# ---- Tüm veri setlerini değerlendir ----
all_results = []
for ds in DATASETS:
    print(f"\n>>> {ds['name']} değerlendiriliyor...")
    df = pd.read_csv(ds["path"])
    if ds["sample"] > 0 and ds["sample"] < len(df):
        df = df.groupby("label", group_keys=False).apply(
            lambda x: x.sample(n=min(len(x), ds["sample"]//2), random_state=42)
        ).reset_index(drop=True)
    t0 = time.time()
    results, pos, neg = evaluate_dataset(df)
    elapsed = time.time() - t0
    print(f"    Tamamlandı: {len(df)} örnek, {elapsed:.1f}s")
    all_results.append({"name": ds["name"], "total": len(df),
                        "pos": pos, "neg": neg, "results": results})

# ---- JSON olarak kaydet ----
json_path = r"c:\Users\nihle\1.yazem\hack\dolandırılmasak\scratch\fusion4_metrics.json"
with open(json_path, "w", encoding="utf-8") as f:
    json.dump(all_results, f, ensure_ascii=False, indent=2)
print(f"\nJSON kaydedildi: {json_path}")
print("TAMAMLANDI")
