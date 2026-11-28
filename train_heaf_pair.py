"""Paired BERTurk training and fixed-rule HEAF evaluation."""
import argparse
import gc
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import confusion_matrix, precision_recall_curve
from transformers import (
    BertForSequenceClassification, BertTokenizerFast, Trainer, TrainingArguments, set_seed,
)

SEED = 42
TRAIN_LENGTH = 128
INFERENCE_LENGTH = 256
MODEL_NAME = "dbmdz/bert-base-turkish-cased"


class Dataset(torch.utils.data.Dataset):
    def __init__(self, rows, tokenizer):
        self.inputs = tokenizer(rows.text.tolist(), padding="max_length", truncation=True, max_length=TRAIN_LENGTH, return_tensors="pt")
        self.labels = torch.tensor(rows.label.tolist(), dtype=torch.long)

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, i):
        return dict({key: value[i] for key, value in self.inputs.items()}, labels=self.labels[i])


class WeightedTrainer(Trainer):
    def __init__(self, weights, **kwargs):
        self.weights = weights
        super().__init__(**kwargs)

    def compute_loss(self, model, inputs, return_outputs=False, num_items_in_batch=None):
        inputs = dict(inputs)
        labels = inputs.pop("labels")
        outputs = model(**inputs)
        loss = torch.nn.functional.cross_entropy(outputs.logits.float(), labels, weight=self.weights.to(labels.device))
        return (loss, outputs) if return_outputs else loss


def training_metrics(result):
    labels = result.label_ids
    tn, fp, fn, tp = confusion_matrix(labels, result.predictions.argmax(axis=1), labels=[0, 1]).ravel()
    return {"f1": 2 * tp / max(2 * tp + fp + fn, 1)}


def pick_threshold(labels, scores):
    precision, recall, thresholds = precision_recall_curve(labels, scores)
    f1 = 2 * precision[:-1] * recall[:-1] / np.maximum(precision[:-1] + recall[:-1], 1e-15)
    return float(thresholds[np.flatnonzero(f1 == f1.max())[-1]])


def predict(model, tokenizer, texts, batch_size=24):
    model.eval()
    scores = []
    with torch.inference_mode():
        for start in range(0, len(texts), batch_size):
            batch = tokenizer(texts[start:start + batch_size], return_tensors="pt", padding=True,
                              truncation=True, max_length=INFERENCE_LENGTH).to(model.device)
            scores.extend(model(**batch).logits.float().softmax(1)[:, 1].cpu().tolist())
    return np.array(scores)


def metrics(labels, decisions):
    table = [
        [sum(y == actual and d == pred for y, d in zip(labels, decisions)) for pred in ("safe", "suspicious", "fraud")]
        for actual in (0, 1)
    ]
    safe, fraud = table
    rate = lambda n, total: n / total if total else None
    return {
        "actual_rows": ["safe", "fraud"],
        "prediction_columns": ["safe", "suspicious", "fraud"],
        "matrix": table,
        "binary_matrix_suspicious_is_not_fraud": [[safe[0] + safe[1], safe[2]], [fraud[0] + fraud[1], fraud[2]]],
        "safe_to_fraud_rate": rate(safe[2], sum(safe)),
        "safe_to_suspicious_rate": rate(safe[1], sum(safe)),
        "fraud_recall": rate(fraud[2], sum(fraud)),
        "fraud_recall_including_suspicious": rate(fraud[1] + fraud[2], sum(fraud)),
    }


def app_decision(rules, text, score):
    gate = rules.check_layer1_fast_path(text)
    if gate["is_blocked"]:
        return gate["decision"], gate["signature"], None
    rule_score, _, _, features = rules.extract_rule_based_features(text)
    fused = rules.fusion_fuzzy_logic(score, rule_score, features)
    return fused["decision"], gate["signature"], fused["fusion_score"]


def decision_bucket(decision):
    if decision.startswith("DOLANDIRICILIK"):
        return "fraud"
    if decision == "GUVENLI":
        return "safe"
    return "suspicious"


def evaluate(rules, model, tokenizer, rows, threshold):
    texts = rows.text.tolist()
    labels = rows.label.tolist()
    scores = predict(model, tokenizer, texts)
    bert = np.where(scores >= threshold, "fraud", "safe").tolist()
    fused = [app_decision(rules, text, p) for text, p in zip(texts, scores)]
    decisions = [decision_bucket(result[0]) for result in fused]
    details = [
        {"id": rid, "label": label, "bert_score_isolated": float(p), "bert_decision": b,
         "app_decision": f[0], "fast_gate": f[1], "fuzzy_score": f[2]}
        for rid, label, p, b, f in zip(rows.example_id, labels, scores, bert, fused)
    ]
    return {
        "bert": metrics(labels, bert),
        "bert_fixed_0_5": metrics(labels, np.where(scores >= 0.5, "fraud", "safe").tolist()),
        "whole_app": metrics(labels, decisions),
    }, details


def read_csv(path):
    frame = pd.read_csv(path, keep_default_na=False)
    frame["label"] = frame.label.astype(int)
    assert set(frame.label) == {0, 1}, path
    source_ids = frame["record_id"] if "record_id" in frame else frame["id"] if "id" in frame else frame.index
    frame["example_id"] = list(map(str, source_ids))
    return frame


def smoke_subset(frame):
    return frame.groupby("label", group_keys=False).head(8).reset_index(drop=True)


def run(args):
    if not args.smoke and not torch.cuda.is_available():
        raise RuntimeError("Select a GPU runtime in Colab.")
    if args.smoke:
        torch.set_num_threads(2)
    # Reuse exactly the deployed rules and fusion without loading its checkpoint.
    os.environ["HEAF_EVALUATION_RULES_ONLY"] = "1"
    try:
        import app as rules
    finally:
        del os.environ["HEAF_EVALUATION_RULES_ONLY"]

    pilot = args.data / "heaf_pilot_v1"
    baseline = read_csv(args.data / "train_robust.csv")
    enhanced = read_csv(pilot / "train_robust_enriched.csv")
    validation = read_csv(pilot / "validation.csv")
    evaluation_sets = {name: read_csv(pilot / f"{name}.csv") for name in ("test", "stress", "golden")}
    regression = pd.read_json(args.regression)
    regression["label"] = 0
    regression["example_id"] = regression.id
    evaluation_sets["regression"] = regression
    if args.smoke:
        baseline, validation = map(smoke_subset, (baseline, validation))
        enhanced = pd.concat([smoke_subset(enhanced), enhanced.tail(2)], ignore_index=True)
        evaluation_sets = {name: smoke_subset(frame) for name, frame in evaluation_sets.items()}

    args.output.mkdir(parents=True, exist_ok=False)
    if Path(args.base_model).is_dir():
        checkpoint = args.base_model
    else:
        from huggingface_hub import snapshot_download
        checkpoint = snapshot_download(
            args.base_model,
            allow_patterns=["config.json", "vocab.txt", "tokenizer*.json",
                            "special_tokens_map.json", "*.safetensors", "pytorch_model.bin"],
        )
    tokenizer = BertTokenizerFast.from_pretrained(checkpoint)
    val_dataset = Dataset(validation, tokenizer)
    class_counts = baseline.label.value_counts().reindex([0, 1])
    weights = torch.tensor((len(baseline) / (2 * class_counts)).tolist(), dtype=torch.float32)
    summary = {
        "seed": SEED, "initial_checkpoint": checkpoint, "smoke": args.smoke,
        "threshold_selection": "Max phishing F1 on shared validation only; ties choose higher threshold",
        "application_thresholds": "Unchanged production Fuzzy Logic and fast gate",
        "train_max_length": TRAIN_LENGTH, "inference_max_length": INFERENCE_LENGTH,
        "shared_loss_weights": weights.tolist(), "arms": {},
    }
    for name, frame in (("original", baseline), ("enriched", enhanced)):
        set_seed(SEED)
        arm = args.output / name
        model = BertForSequenceClassification.from_pretrained(
            checkpoint, num_labels=2, id2label={0: "SAFE", 1: "PHISHING"},
            label2id={"SAFE": 0, "PHISHING": 1},
        )
        train_args = TrainingArguments(
            output_dir=str(arm / "checkpoints"), num_train_epochs=5, max_steps=1 if args.smoke else -1,
            per_device_train_batch_size=32, per_device_eval_batch_size=64, warmup_ratio=0.1,
            weight_decay=0.01, learning_rate=2e-5, logging_steps=50, eval_strategy="epoch",
            save_strategy="epoch", load_best_model_at_end=True, metric_for_best_model="f1",
            greater_is_better=True, save_total_limit=2, fp16=not args.smoke, report_to="none",
            seed=SEED, data_seed=SEED,
        )
        trainer = WeightedTrainer(weights=weights, model=model, args=train_args,
                                  train_dataset=Dataset(frame, tokenizer), eval_dataset=val_dataset,
                                  compute_metrics=training_metrics)
        trainer.train()
        trainer.save_model(arm / "model")
        tokenizer.save_pretrained(arm / "model")
        trained = trainer.model
        scores = predict(trained, tokenizer, validation.text.tolist())
        threshold = pick_threshold(validation.label.to_numpy(), scores)
        reports = {"training_rows": len(frame), "validation_threshold": threshold, "sets": {}}
        for set_name, examples in evaluation_sets.items():
            report, details = evaluate(rules, trained, tokenizer, examples, threshold)
            reports["sets"][set_name] = report
            (arm / f"{set_name}_predictions.json").write_text(json.dumps(details, indent=2), encoding="utf-8")
        summary["arms"][name] = reports
        (args.output / "comparison.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        del trainer, model, trained
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=Path("data/processed"))
    parser.add_argument("--regression", type=Path, default=Path("test_results/guvenli_regresyon.json"))
    parser.add_argument("--output", type=Path, default=Path("results/heaf_pilot_v1"))
    parser.add_argument("--base-model", default=MODEL_NAME)
    parser.add_argument("--smoke", action="store_true")
    run(parser.parse_args())

