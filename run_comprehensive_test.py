"""
run_comprehensive_test.py
HEAF Shield - Çok Katmanlı Otomatik Kapsamlı Test & Güvenilirlik Çerçevesi
==========================================================================
Bu araç:
1. 155 Senaryoluk Sosyal Mühendislik Stres Testi (7 Tehdit Kategorisi + Banka/Günlük Masum Kontroller)
2. 3.661 Satırlık Sızıntısız Test Kümesi (data/processed/test.csv)
3. 3.661 Satırlık URL'siz Tehdit Kümesi (data/processed/test_without_url.csv)
üzerinde tüm sistemi ve füzyon modellerini otomatik olarak test eder.

Çıktılar:
- Genel Başarım Matrisi (Accuracy, Precision, Recall, F1, Specificity, FP, FN)
- Kategori Bazlı Detaylı Başarım Raporu
- Hata Analizi ve Zafiyet Raporu: 'test_results/misclassified_report.csv'
- Makale için Hazır LaTeX Tabloları
- Güvenilirlik & Tutarlılık Metrikleri (DST Çatışması ve Belirsizlik Analizi)
"""

import os
import sys
import time
import json
import argparse
import pandas as pd
import numpy as np

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

from app import predict_compare_all, MessageRequest, check_layer1_fast_path, extract_rule_based_features

RESULTS_DIR = "test_results"
os.makedirs(RESULTS_DIR, exist_ok=True)


def parse_args():
    parser = argparse.ArgumentParser(description="HEAF Shield Otomatik Kapsamlı Test Çerçevesi")
    parser.add_argument("--mode", type=str, default="stress", 
                        choices=["stress", "test_set", "linkless", "all"],
                        help="Test modu: 'stress' (155 sosyal mühendislik senaryosu), 'test_set' (test.csv), 'linkless' (test_without_url.csv), 'all'")
    parser.add_argument("--sample", type=int, default=300, 
                        help="Büyük veri setleri için örneklem boyutu (varsayılan: 300, 0 verilirse tamamı)")
    parser.add_argument("--export_latex", action="store_true", default=True,
                        help="Sonuçları LaTeX formatında dışa aktar")
    return parser.parse_args()


def evaluate_dataframe(df: pd.DataFrame, suite_name: str):
    print("=" * 90)
    print(f"  TEST SÜRECİ BAŞLATILIYOR: {suite_name.upper()}")
    print(f"  Toplam Test Edilecek Örnek: {len(df)} adet")
    pos_count = (df['label'] == 1).sum()
    neg_count = (df['label'] == 0).sum()
    print(f"  * Gerçek Tehdit Sayısı (Label 1) : {pos_count}")
    print(f"  * Gerçek Güvenli Sayısı (Label 0): {neg_count}")
    print("=" * 90)

    methods = ["layer1_gate", "raw_bert", "rule_xai", "attention_gate", "dempster_shafer", "fuzzy_logic"]
    method_names = {
        "layer1_gate": "1. Katman Hızlı Kapı",
        "raw_bert": "2.1 BERTurk Modeli (Tek)",
        "rule_xai": "2.2 XAI Manipülasyon Analizörü",
        "attention_gate": "2.3.1 Attention-Gated Füzyon",
        "dempster_shafer": "2.3.2 Dempster-Shafer (DST)",
        "fuzzy_logic": "2.3.3 Mamdani Bulanık Mantık"
    }

    metrics = {m: {"TP": 0, "FP": 0, "TN": 0, "FN": 0} for m in methods}
    latencies = {m: [] for m in methods}
    l1_early_exits = 0

    category_stats = {}
    misclassified_records = []

    start_total_time = time.time()

    for idx, row in df.iterrows():
        t_id = row.get("id", f"REC_{idx}")
        text = str(row["text"])
        y_true = int(row["label"])
        cat = str(row.get("category", "Genel"))

        if cat not in category_stats:
            category_stats[cat] = {"total": 0, "pos": 0, "neg": 0, "methods": {m: {"correct": 0} for m in methods}}
        category_stats[cat]["total"] += 1
        if y_true == 1: category_stats[cat]["pos"] += 1
        else: category_stats[cat]["neg"] += 1

        # 1. Katman Kontrolü
        t_l1_start = time.perf_counter()
        l1 = check_layer1_fast_path(text)
        t_l1_end = time.perf_counter()
        latencies["layer1_gate"].append((t_l1_end - t_l1_start) * 1000)

        dec_l1 = 1 if l1["is_blocked"] else 0
        if dec_l1 == 1:
            l1_early_exits += 1

        # Katman 2 ve Füzyon Modelleri
        t_l2_start = time.perf_counter()
        res = predict_compare_all(MessageRequest(text=text))
        t_l2_end = time.perf_counter()
        t_l2_ms = (t_l2_end - t_l2_start) * 1000

        p_bert = res["raw_bert_probability"] / 100.0
        rule_score = res["rule_based_score"] / 100.0
        fusions = res["fusion_comparisons"]

        dec_bert = 1 if p_bert >= 0.50 else 0
        dec_rule = 1 if rule_score >= 0.40 else 0
        dec_ag = 1 if fusions["attention_gate"]["decision"] != "GUVENLI" else 0
        dec_ds = 1 if fusions["dempster_shafer"]["decision"] != "GUVENLI" else 0
        dec_fl = 1 if fusions["fuzzy_logic"]["decision"] != "GUVENLI" else 0

        preds = {
            "layer1_gate": dec_l1,
            "raw_bert": dec_bert,
            "rule_xai": dec_rule,
            "attention_gate": dec_ag,
            "dempster_shafer": dec_ds,
            "fuzzy_logic": dec_fl
        }

        # Confusion Matrix Sayacı
        for m in methods:
            p = preds[m]
            if p == 1 and y_true == 1: metrics[m]["TP"] += 1
            elif p == 1 and y_true == 0: metrics[m]["FP"] += 1
            elif p == 0 and y_true == 0: metrics[m]["TN"] += 1
            elif p == 0 and y_true == 1: metrics[m]["FN"] += 1

            if p == y_true:
                category_stats[cat]["methods"][m]["correct"] += 1

        # Hata Analizi Kaydı (Herhangi bir füzyon veya model yanıldıysa)
        is_any_wrong = any(preds[m] != y_true for m in ["attention_gate", "dempster_shafer", "raw_bert"])
        if is_any_wrong:
            misclassified_records.append({
                "test_suite": suite_name,
                "id": t_id,
                "category": cat,
                "text": text,
                "true_label": "TEHDIT" if y_true == 1 else "GUVENLI",
                "l1_blocked": l1["is_blocked"],
                "l1_signature": l1["signature"],
                "bert_prob_%": round(p_bert * 100, 1),
                "xai_score_%": round(rule_score * 100, 1),
                "ag_decision": fusions["attention_gate"]["decision"],
                "ds_decision": fusions["dempster_shafer"]["decision"],
                "ds_uncertainty": fusions["dempster_shafer"].get("uncertainty", 0),
                "ds_conflict": fusions["dempster_shafer"].get("conflict", 0),
                "fl_decision": fusions["fuzzy_logic"]["decision"]
            })

    total_duration = time.time() - start_total_time

    # ==============================================================
    # 1. GENEL BAŞARIM RAPORU
    # ==============================================================
    print("\n" + "=" * 90)
    print(f"  GENEL BAŞARIM VE FÜZYON PERFORMANS TABLOSU ({suite_name})")
    print("=" * 90)
    print(f"Katman 1 Hızlı Kapı Erken Çıkış (Early Exit): {l1_early_exits}/{pos_count} tehdit ({l1_early_exits/max(1,pos_count)*100:.1f}%)")
    print(f"Katman 1 Ortalama Gecikme: {np.mean(latencies['layer1_gate']):.3f} ms")
    print(f"Toplam Test Süresi: {total_duration:.2f} saniye (Örnek Başına: {total_duration/len(df)*1000:.1f} ms)\n")

    summary_rows = []
    print(f"{'Metot / Model':<32} | {'Doğruluk':<8} | {'Hassasiyet':<10} | {'Duyarlılık':<10} | {'F1-Skor':<8} | {'Özgüllük':<8} | {'FP':<4} | {'FN':<4}")
    print("-" * 90)

    for m in methods:
        TP = metrics[m]["TP"]
        FP = metrics[m]["FP"]
        TN = metrics[m]["TN"]
        FN = metrics[m]["FN"]

        acc = (TP + TN) / (TP + FP + TN + FN) if (TP + FP + TN + FN) > 0 else 0
        prec = TP / (TP + FP) if (TP + FP) > 0 else 0
        rec = TP / (TP + FN) if (TP + FN) > 0 else 0
        f1 = 2 * (prec * rec) / (prec + rec) if (prec + rec) > 0 else 0
        spec = TN / (TN + FP) if (TN + FP) > 0 else 0

        summary_rows.append({
            "method_key": m,
            "method_name": method_names[m],
            "accuracy": round(acc * 100, 2),
            "precision": round(prec * 100, 2),
            "recall": round(rec * 100, 2),
            "f1_score": round(f1 * 100, 2),
            "specificity": round(spec * 100, 2),
            "FP": FP,
            "FN": FN
        })

        print(f"{method_names[m]:<32} | %{acc*100:<7.1f} | %{prec*100:<9.1f} | %{rec*100:<9.1f} | %{f1*100:<7.1f} | %{spec*100:<7.1f} | {FP:<4} | {FN:<4}")

    print("=" * 90)
    print("Not: FP = Yanlış Alarm (Masuma Dolandırıcılık Deme) | FN = Kaçan Tehdit (Dolandırıcıyı Güvenli Sayma)")

    # ==============================================================
    # 2. KATEGORİ BAZLI DOĞRULUK TABLOSU
    # ==============================================================
    if len(category_stats) > 1:
        print("\n" + "=" * 90)
        print(f"  KATEGORİ BAZINDA BAŞARIM KIRILIMI ({suite_name})")
        print("=" * 90)
        print(f"{'Kategori':<25} | {'Adet':<5} | {'Tür':<7} | {'K1 Kapı':<8} | {'BERTurk':<8} | {'XAI':<8} | {'Att-Gate':<8} | {'DST':<8} | {'Bulanık':<8}")
        print("-" * 90)
        for cat, cdata in category_stats.items():
            tot = cdata["total"]
            ctype = "TEHDİT" if cdata["pos"] > 0 else "GÜVENLİ"
            k1_acc = cdata["methods"]["layer1_gate"]["correct"] / tot * 100
            bert_acc = cdata["methods"]["raw_bert"]["correct"] / tot * 100
            xai_acc = cdata["methods"]["rule_xai"]["correct"] / tot * 100
            ag_acc = cdata["methods"]["attention_gate"]["correct"] / tot * 100
            dst_acc = cdata["methods"]["dempster_shafer"]["correct"] / tot * 100
            fl_acc = cdata["methods"]["fuzzy_logic"]["correct"] / tot * 100

            print(f"{cat:<25} | {tot:<5} | {ctype:<7} | %{k1_acc:<7.1f} | %{bert_acc:<7.1f} | %{xai_acc:<7.1f} | %{ag_acc:<7.1f} | %{dst_acc:<7.1f} | %{fl_acc:<7.1f}")
        print("=" * 90)

    # ==============================================================
    # 3. HATA ANALİZİ RAPORU (MISCLASSIFIED EXAMPLES)
    # ==============================================================
    if misclassified_records:
        misc_df = pd.DataFrame(misclassified_records)
        out_misc = os.path.join(RESULTS_DIR, f"misclassified_{suite_name}.csv")
        misc_df.to_csv(out_misc, index=False, encoding="utf-8")
        print(f"\n[!] Detaylı Hata Analizi Raporu Kaydedildi: {out_misc}")
        print(f"    İncelenebilecek Hatalı / Çelişkili Örnek Sayısı: {len(misc_df)}")
        print("    Örnek Hatalar:")
        for _, err in misc_df.head(3).iterrows():
            print(f"    • [{err['category']}] ({err['true_label']}): \"{err['text'][:65]}...\" -> BERT: %{err['bert_prob_%']}, XAI: %{err['xai_score_%']}, DST: {err['ds_decision']}")
    else:
        print("\n[OK] Mükemmel Sonuç: Bu test kümesinde hiçbir hata veya yanlış alarm oluşmadı!")

    # ==============================================================
    # 4. MAKALE İÇİN LATEX ÇIKTISI
    # ==============================================================
    latex_table = "\\begin{table*}[t]\n\\centering\n\\caption{HEAF Shield Modelleri ve Karar Füzyon Yöntemleri Başarım Karşılaştırması (" + suite_name + ")}\n\\begin{tabular}{lcccccc}\n\\hline\n"
    latex_table += "\\textbf{Yöntem / Model} & \\textbf{Doğruluk} & \\textbf{Hassasiyet} & \\textbf{Duyarlılık} & \\textbf{F1-Skor} & \\textbf{FP} & \\textbf{FN} \\\\\n\\hline\n"
    for row in summary_rows:
        latex_table += f"{row['method_name']} & {row['accuracy']}\\% & {row['precision']}\\% & {row['recall']}\\% & {row['f1_score']}\\% & {row['FP']} & {row['FN']} \\\\\n"
    latex_table += "\\hline\n\\end{tabular}\n\\end{table*}\n"

    latex_out_path = os.path.join(RESULTS_DIR, f"latex_table_{suite_name}.tex")
    with open(latex_out_path, "w", encoding="utf-8") as f:
        f.write(latex_table)

    json_out_path = os.path.join(RESULTS_DIR, f"summary_{suite_name}.json")
    with open(json_out_path, "w", encoding="utf-8") as f:
        json.dump(summary_rows, f, ensure_ascii=False, indent=4)

    return summary_rows


def main():
    args = parse_args()
    mode = args.mode

    if mode in ["stress", "all"]:
        stress_path = os.path.join("data", "processed", "stress_test_social_engineering.csv")
        if not os.path.exists(stress_path):
            print("[BİLGİ] 'stress_test_social_engineering.csv' oluşturuluyor...")
            os.system(f"{sys.executable} build_stress_dataset.py")
        df_stress = pd.read_csv(stress_path)
        evaluate_dataframe(df_stress, "stress_test_social_engineering")

    if mode in ["test_set", "all"]:
        test_path = os.path.join("data", "processed", "test.csv")
        if os.path.exists(test_path):
            df_test = pd.read_csv(test_path)
            if args.sample > 0 and args.sample < len(df_test):
                df_test = df_test.groupby("label", group_keys=False).apply(
                    lambda x: x.sample(n=min(len(x), args.sample // 2), random_state=42)
                ).reset_index(drop=True)
            evaluate_dataframe(df_test, "scientific_test_set")

    if mode in ["linkless", "all"]:
        linkless_path = os.path.join("data", "processed", "test_without_url.csv")
        if os.path.exists(linkless_path):
            df_linkless = pd.read_csv(linkless_path)
            if args.sample > 0 and args.sample < len(df_linkless):
                df_linkless = df_linkless.groupby("label", group_keys=False).apply(
                    lambda x: x.sample(n=min(len(x), args.sample // 2), random_state=42)
                ).reset_index(drop=True)
            evaluate_dataframe(df_linkless, "linkless_stress_test")


if __name__ == "__main__":
    main()
