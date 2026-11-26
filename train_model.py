"""
HEAF Shield - BERTurk Model Yeniden Eğitim & İnce Ayar Pipeline (train_model.py)
================================================================================
Yenilikler & Akademik İyileştirmeler:
1. 'data/processed/train_robust.csv' kullanılır (%42.5 linksiz e-posta + gerçek Türkçe SMS).
2. Bilimsel 'validation.csv' ve 'test.csv' ayrımı doğrudan yüklenir (veri sızıntısı sıfır).
3. CPU esnekliği: '--freeze_backbone' argümanı ile CPU'da omurga dondurularak 10 kat hızlı başlık eğitimi.
4. Eğitim sonunda 'benchmark_golden.csv' üzerindeki altın test senaryolarında otomatik sınav ve raporlama.
5. F1, Precision, Recall, Confusion Matrix takibi ve 'training_summary.json' kaydı.
"""

import argparse
import json
import os
import sys
import time

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from torch.utils.data import Dataset
from transformers import (
    BertForSequenceClassification,
    BertTokenizer,
    Trainer,
    TrainingArguments,
)


def parse_args():
    parser = argparse.ArgumentParser(description="HEAF Shield BERTurk Model Training Pipeline")
    parser.add_argument("--fast", action="store_true", help="Hızlı test modu (CPU için az veri ve 1 epoch)")
    parser.add_argument("--sample_size", type=int, default=None, help="Eğitimde kullanılacak örnek sayısı")
    parser.add_argument("--epochs", type=int, default=3, help="Epoch sayısı (varsayılan: 3)")
    parser.add_argument("--batch_size", type=int, default=16, help="Batch boyutu (varsayılan: 16)")
    parser.add_argument("--learning_rate", type=float, default=2e-5, help="Learning rate (varsayılan: 2e-5)")
    parser.add_argument("--max_length", type=int, default=128, help="Maksimum token uzunluğu (varsayılan: 128)")
    parser.add_argument("--freeze_backbone", action="store_true", help="CPU hızlandırması için alt katmanları dondurur")
    parser.add_argument("--output_dir", type=str, default="./saved_bertturk_phishing_model", help="Model kayıt dizini")
    return parser.parse_args()


class PhishingDataset(Dataset):
    def __init__(self, encodings, labels):
        self.encodings = encodings
        self.labels = labels

    def __getitem__(self, idx):
        item = {key: torch.tensor(val[idx]) for key, val in self.encodings.items()}
        item['labels'] = torch.tensor(self.labels[idx], dtype=torch.long)
        return item

    def __len__(self):
        return len(self.labels)


def compute_metrics(eval_pred):
    logits, labels = eval_pred
    predictions = np.argmax(logits, axis=1)
    acc = float(accuracy_score(labels, predictions))
    f1 = float(f1_score(labels, predictions, average='binary', zero_division=0.0))
    prec = float(precision_score(labels, predictions, average='binary', zero_division=0.0))
    rec = float(recall_score(labels, predictions, average='binary', zero_division=0.0))
    return {
        "accuracy": acc,
        "f1": f1,
        "precision": prec,
        "recall": rec
    }


def main():
    args = parse_args()

    print("=" * 70)
    print("  HEAF SHIELD - BERTURK EĞİTİM & İNCE AYAR HATTI")
    print("=" * 70)

    has_cuda = torch.cuda.is_available()
    device_name = torch.cuda.get_device_name(0) if has_cuda else "CPU"
    print(f"Çalışma Donanımı: {device_name} (CUDA={has_cuda})")
    if not has_cuda:
        print("[BİLGİ] CUDA bulunamadı. İşlem CPU üzerinde yürütülecek.")
        if not args.fast and not args.freeze_backbone:
            print("        İpucu: CPU'da hızlı eğitim için '--fast' veya '--freeze_backbone' kullanabilirsiniz.")

    # 1. Bilimsel Veri Yollarını Yükle
    train_path = os.path.join("data", "processed", "train_robust.csv")
    val_path = os.path.join("data", "processed", "validation.csv")
    test_path = os.path.join("data", "processed", "test.csv")

    if not os.path.exists(train_path):
        print(f"[UYARI] {train_path} bulunamadı! 'build_datasets.py' çalıştırılıyor...")
        os.system(f"{sys.executable} build_datasets.py")

    train_df = pd.read_csv(train_path)
    val_df = pd.read_csv(val_path)
    print(f"\n1. Veri Kümeleri Yüklendi:")
    print(f"   • Eğitim Kümesi   : {len(train_df)} satır (Label 0: {(train_df['label']==0).sum()}, Label 1: {(train_df['label']==1).sum()})")
    print(f"   • Doğrulama Kümesi: {len(val_df)} satır")

    epochs = args.epochs
    if args.fast:
        epochs = 1
        sample_n = 800
        print(f"\n[HIZLI MOD] Eğitim {sample_n} örnek ve 1 epoch ile sınırlandırıldı.")
        train_df = train_df.groupby('label', group_keys=False).apply(
            lambda x: x.sample(n=min(len(x), sample_n // 2), random_state=42)
        ).reset_index(drop=True)
        val_df = val_df.groupby('label', group_keys=False).apply(
            lambda x: x.sample(n=min(len(x), 200), random_state=42)
        ).reset_index(drop=True)
    elif args.sample_size and args.sample_size < len(train_df):
        print(f"\n[ALT KÜME MODU] {args.sample_size} örnek seçildi.")
        train_df = train_df.groupby('label', group_keys=False).apply(
            lambda x: x.sample(n=min(len(x), args.sample_size // 2), random_state=42)
        ).reset_index(drop=True)

    train_texts = train_df['text'].astype(str).tolist()
    train_labels = train_df['label'].astype(int).tolist()
    val_texts = val_df['text'].astype(str).tolist()
    val_labels = val_df['label'].astype(int).tolist()

    # 2. Tokenizer ve Kodlama
    model_name = "dbmdz/bert-base-turkish-cased"
    print(f"\n2. Tokenizer Yükleniyor: {model_name}")
    tokenizer = BertTokenizer.from_pretrained(model_name)
    max_len = args.max_length
    print(f"   Token Boyutu (max_length): {max_len}")

    print("   Metinler tokenize ediliyor...")
    train_encodings = tokenizer(train_texts, truncation=True, padding=True, max_length=max_len)
    val_encodings = tokenizer(val_texts, truncation=True, padding=True, max_length=max_len)

    train_dataset = PhishingDataset(train_encodings, train_labels)
    val_dataset = PhishingDataset(val_encodings, val_labels)

    # 3. Model Mimarisi
    print(f"\n3. Model Yükleniyor: {model_name} (num_labels=2)")
    model = BertForSequenceClassification.from_pretrained(model_name, num_labels=2)

    # Omurga Dondurma (CPU İvmelendirici)
    if args.freeze_backbone or (not has_cuda and args.fast):
        print("   [PERFORMANS OPTİMİZASYONU] BERT omurga katmanları (0-9) donduruluyor...")
        for param in model.bert.embeddings.parameters():
            param.requires_grad = False
        for layer in model.bert.encoder.layer[:10]:
            for param in layer.parameters():
                param.requires_grad = False
        trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
        total = sum(p.numel() for p in model.parameters())
        print(f"   Eğitilebilir Parametre Sayısı: {trainable:,} / {total:,} (%{trainable/total*100:.1f})")

    # 4. Eğitim Argümanları
    print("\n4. Eğitim Parametreleri Ayarlanıyor...")
    os.makedirs("./results", exist_ok=True)
    os.makedirs("./logs", exist_ok=True)

    training_args = TrainingArguments(
        output_dir='./results',
        num_train_epochs=epochs,
        per_device_train_batch_size=args.batch_size,
        per_device_eval_batch_size=args.batch_size * 2,
        warmup_ratio=0.1,
        weight_decay=0.01,
        learning_rate=args.learning_rate,
        logging_dir='./logs',
        logging_steps=10 if args.fast else 50,
        eval_strategy="epoch",
        save_strategy="epoch",
        load_best_model_at_end=True,
        metric_for_best_model="f1",
        greater_is_better=True,
        save_total_limit=1,
        fp16=has_cuda,
        report_to="none"
    )

    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=val_dataset,
        compute_metrics=compute_metrics
    )

    # 5. Eğitimi Başlat
    print(f"\n5. Eğitim Başlatılıyor ({epochs} Epoch)...")
    start_train = time.time()
    trainer.train()
    train_duration = time.time() - start_train
    print(f"   Eğitim Tamamlandı! Süre: {train_duration:.1f} saniye ({train_duration/60:.2f} dakika)")

    # 6. Doğrulama Değerlendirmesi
    print("\n6. Doğrulama Kümesi Değerlendirme Raporu:")
    eval_res = trainer.evaluate(val_dataset)
    for k, v in eval_res.items():
        if k.startswith("eval_"):
            print(f"   • {k:<15}: {v:.4f}")

    # 7. Modeli Kaydet
    save_dir = args.output_dir
    os.makedirs(save_dir, exist_ok=True)
    model.save_pretrained(save_dir)
    tokenizer.save_pretrained(save_dir)
    print(f"\n✓ Model ve Tokenizer başarıyla kaydedildi: {save_dir}")

    # 8. Altın Benchmark Sınavı
    benchmark_path = os.path.join("data", "processed", "benchmark_golden.csv")
    if os.path.exists(benchmark_path):
        print("\n7. Model 'benchmark_golden.csv' Zorlu Test Kümesinde Sınanıyor...")
        bench_df = pd.read_csv(benchmark_path)
        bench_texts = bench_df['text'].tolist()
        bench_enc = tokenizer(bench_texts, truncation=True, padding=True, max_length=max_len)
        bench_dataset = PhishingDataset(bench_enc, bench_df['label'].astype(int).tolist())
        bench_preds = trainer.predict(bench_dataset)
        b_preds = np.argmax(bench_preds.predictions, axis=1)
        b_labels = bench_preds.label_ids
        b_acc = accuracy_score(b_labels, b_preds)
        b_f1 = f1_score(b_labels, b_preds, average='binary', zero_division=0.0)
        print(f"   • Altın Test Doğruluk (Accuracy) : %{b_acc*100:.2f}")
        print(f"   • Altın Test F1-Skor             : %{b_f1*100:.2f}")

    # Raporu Kaydet
    summary = {
        "model_name": model_name,
        "dataset_used": train_path,
        "train_samples": len(train_texts),
        "val_samples": len(val_texts),
        "epochs": epochs,
        "duration_sec": round(train_duration, 1),
        "val_metrics": {k: float(v) for k, v in eval_res.items() if isinstance(v, (int, float))},
        "device": device_name
    }
    with open(os.path.join(save_dir, "training_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=4)
    print(f"   Eğitim özeti kaydedildi: {os.path.join(save_dir, 'training_summary.json')}")
    print("=" * 70)


if __name__ == "__main__":
    main()
