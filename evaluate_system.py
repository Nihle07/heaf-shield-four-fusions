"""
HEAF Shield - Otomatik Sistem Değerlendirme & Füzyon Benchmark Aracı (evaluate_system.py)
========================================================================================
Bu script:
- Katman 1 (Heuristik İlk Kapı)
- Katman 2.1 (BERTurk Modeli)
- Katman 2.2 (XAI Manipülasyon Analizörü)
- Katman 2.3 (3 Bilimsel Füzyon Yöntemi: Attention-Gate, Dempster-Shafer, Fuzzy Logic)
metriklerini 'benchmark_golden.csv' üzerindeki 28 zorlu senaryo ile test eder.
"""

import sys
import os
import json
import time
import pandas as pd

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

from app import predict_compare_all, MessageRequest, check_layer1_fast_path

BENCHMARK_FILE = os.path.join("data", "processed", "benchmark_golden.csv")

def evaluate():
    print("=" * 95)
    print("  HEAF SHIELD - 2 KATMANLI HİBRİT SİSTEM VE 3 FÜZYON YÖNTEMİ BENCHMARK'I")
    print("=" * 95)
    
    if os.path.exists(BENCHMARK_FILE):
        df_bench = pd.read_csv(BENCHMARK_FILE)
        test_suite = []
        for _, row in df_bench.iterrows():
            test_suite.append({
                "id": row["id"],
                "text": row["text"],
                "label": int(row["label"]),
                "type": row["category"]
            })
    else:
        print("[HATA] Benchmark dosyası bulunamadı!")
        return

    n_total = len(test_suite)
    n_safe = sum(1 for x in test_suite if x['label'] == 0)
    n_phish = sum(1 for x in test_suite if x['label'] == 1)
    
    print(f"Toplam Test Örneği Sayısı : {n_total}")
    print(f"  * Gerçek Güvenli (Label 0): {n_safe}")
    print(f"  * Gerçek Tehdit  (Label 1): {n_phish}")
    print("-" * 95)

    start_time = time.time()

    methods = ["layer1_gate", "raw_bert", "rule_xai", "attention_gate", "dempster_shafer", "fuzzy_logic"]
    metrics = {m: {"TP": 0, "FP": 0, "TN": 0, "FN": 0} for m in methods}
    l1_early_exits = 0
    l1_latencies = []

    detailed_rows = []

    for item in test_suite:
        t_id = item["id"]
        text = item["text"]
        y_true = item["label"]
        cat = item["type"]

        # 1. Katman Kontrolü
        l1 = check_layer1_fast_path(text)
        l1_latencies.append(l1["latency_ms"])
        dec_l1 = 1 if l1["is_blocked"] else 0
        if dec_l1 == 1:
            l1_early_exits += 1

        # Katman 2 ve Tüm Füzyon Karşılaştırması
        res = predict_compare_all(MessageRequest(text=text))
        p_bert = res["raw_bert_probability"] / 100.0
        rule_score = res["rule_based_score"] / 100.0
        fusions = res["fusion_comparisons"]

        dec_bert = 1 if p_bert >= 0.50 else 0
        dec_rule = 1 if rule_score >= 0.40 else 0
        dec_ag = 1 if fusions["attention_gate"]["decision"] != "GUVENLI" else 0
        dec_ds = 1 if fusions["dempster_shafer"]["decision"] != "GUVENLI" else 0
        dec_fl = 1 if fusions["fuzzy_logic"]["decision"] != "GUVENLI" else 0

        # Sayaç güncelleme fonksiyonu
        def update_counts(key, pred):
            if pred == 1 and y_true == 1: metrics[key]["TP"] += 1
            elif pred == 1 and y_true == 0: metrics[key]["FP"] += 1
            elif pred == 0 and y_true == 0: metrics[key]["TN"] += 1
            elif pred == 0 and y_true == 1: metrics[key]["FN"] += 1

        update_counts("layer1_gate", dec_l1)
        update_counts("raw_bert", dec_bert)
        update_counts("rule_xai", dec_rule)
        update_counts("attention_gate", dec_ag)
        update_counts("dempster_shafer", dec_ds)
        update_counts("fuzzy_logic", dec_fl)

        detailed_rows.append({
            "id": t_id,
            "type": cat,
            "true": "GÜVENLİ" if y_true == 0 else "TEHDİT",
            "l1": "ENGEL" if dec_l1 else "GEÇİŞ",
            "bert": f"%{p_bert*100:.1f}",
            "xai": f"%{rule_score*100:.1f}",
            "ag": fusions["attention_gate"]["decision"][:12],
            "ds": fusions["dempster_shafer"]["decision"][:12],
            "fl": fusions["fuzzy_logic"]["decision"][:12]
        })

    elapsed = time.time() - start_time

    # Detaylı Test Tablosu
    print(f"\n{'ID':<5} | {'Kategori':<25} | {'Gerçek':<7} | {'K1 Kapı':<7} | {'BERT':<6} | {'XAI':<6} | {'AttentionGate':<13} | {'DempsterShafer':<14} | {'FuzzyLogic':<13}")
    print("-" * 115)
    for r in detailed_rows:
        print(f"{r['id']:<5} | {r['type']:<25} | {r['true']:<7} | {r['l1']:<7} | {r['bert']:<6} | {r['xai']:<6} | {r['ag']:<13} | {r['ds']:<14} | {r['fl']:<13}")

    # Özet Karşılaştırma Tablosu
    print("\n" + "=" * 95)
    print("  GENEL MODEL & FÜZYON PERFORMANS TABLOSU (BENCHMARK RAPORU)")
    print("=" * 95)
    print(f"Katman 1 Hızlı Kapı Ort. Gecikme: {sum(l1_latencies)/len(l1_latencies):.3f} ms | Erken Çıkış (Early Exit): {l1_early_exits}/{n_phish} tehdit")
    print(f"Toplam Test Süresi: {elapsed:.2f} saniye\n")
    print(f"{'Metot / Model':<30} | {'Doğruluk':<9} | {'Hassasiyet':<10} | {'Duyarlılık':<10} | {'F1-Skor':<8} | {'FP (Hata)':<9} | {'FN (Kaçan)':<10}")
    print("-" * 95)

    method_labels = {
        "layer1_gate": "1. Katman Hızlı Kapı",
        "raw_bert": "2.1 BERTurk Modeli (Tek)",
        "rule_xai": "2.2 XAI Manipülasyon Analizörü",
        "attention_gate": "2.3.1 Attention-Gated Fusion",
        "dempster_shafer": "2.3.2 Dempster-Shafer (DST)",
        "fuzzy_logic": "2.3.3 Fuzzy Logic (Bulanık)"
    }

    for m in methods:
        TP = metrics[m]["TP"]
        FP = metrics[m]["FP"]
        TN = metrics[m]["TN"]
        FN = metrics[m]["FN"]

        acc = (TP + TN) / n_total if n_total > 0 else 0
        prec = TP / (TP + FP) if (TP + FP) > 0 else 0
        rec = TP / (TP + FN) if (TP + FN) > 0 else 0
        f1 = 2 * (prec * rec) / (prec + rec) if (prec + rec) > 0 else 0

        lbl = method_labels[m]
        print(f"{lbl:<30} | %{acc*100:<7.1f} | %{prec*100:<8.1f} | %{rec*100:<8.1f} | %{f1*100:<6.1f} | {FP:<9} | {FN:<10}")

    print("=" * 95)
    print("Not: FP = Yanlış Pozitif (Masuma Tehdit Deme) | FN = Yanlış Negatif (Tehdidi Güvenli Sayma)")
    print("=" * 95)

if __name__ == "__main__":
    evaluate()
