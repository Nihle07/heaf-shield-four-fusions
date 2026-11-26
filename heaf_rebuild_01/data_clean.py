"""Data-only rebuild. Never reads/writes the old train_pool or model.
python data_clean.py --archive ../data.zip --output data_v3
or: python data_clean.py --raw-dir ../data/raw --output data_v3
"""
import argparse
import hashlib
import html
import itertools
import json
import platform
import re
import unicodedata
import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.model_selection import StratifiedGroupKFold

VERSION = "heaf-data-3.0"
URL = re.compile(r"https?://[^\s<>\[\]()]+|www\.[^\s<>\[\]()]+", re.I)


def clean(value):
    if pd.isna(value):
        return ""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", html.unescape(str(value)))).strip()


def canonical(value):
    # Grouping only: never replace classifier input by this fingerprint.
    s = URL.sub(" URL ", clean(value)).replace("İ", "i").replace("I", "ı").lower()
    s = re.sub(r"\d+", " NUMBER ", s)
    return re.sub(r"[^\w]+", " ", s).strip()


def sha(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


class Groups:
    def __init__(self, n):
        self.parents = list(range(n))

    def find(self, n):
        while self.parents[n] != n:
            self.parents[n] = self.parents[self.parents[n]]
            n = self.parents[n]
        return n

    def join(self, a, b):
        self.parents[self.find(b)] = self.find(a)


def group_records(df, threshold):
    groups = Groups(len(df))
    seen = {}
    for i, row in df.iterrows():
        for col in ["text", "text_without_url"]:
            key = canonical(row[col])
            if key in seen:
                groups.join(seen[key], i)
            else:
                seen[key] = i
    # Approximate candidate search; exact Jaccard verification on token 3-shingles.
    # 32 signatures / 8 bands x 4 rows. This is not exhaustive semantic dedup.
    rng = np.random.default_rng(42)
    a = rng.integers(1, 2**32, size=32, dtype=np.uint64) | np.uint64(1)
    b = rng.integers(0, 2**32, size=32, dtype=np.uint64)
    shingles, buckets = [], defaultdict(list)
    for i, text in enumerate(df.text_without_url):
        tokens = canonical(text).split()
        s = {" ".join(tokens[j:j+3]) for j in range(max(0, len(tokens)-2))}
        shingles.append(s)
        if len(s) < 8:
            continue
        h = np.array([int.from_bytes(hashlib.blake2b(x.encode(), digest_size=8).digest(), "little") for x in sorted(s)], dtype=np.uint64)
        # Overflow implements deterministic modular arithmetic.
        with np.errstate(over="ignore"):
            sig = ((h[:, None] * a + b) & np.uint64(0xffffffff)).min(axis=0)
        for band in range(8):
            buckets[(band, tuple(int(v) for v in sig[band*4:band*4+4]))].append(i)
    pairs = set()
    for values in buckets.values():
        for x, y in itertools.combinations(values, 2):
            pairs.add((x, y))
            if len(pairs) > 2000000:
                raise RuntimeError("Too many near-duplicate candidates. Review templates before splitting.")
    matched = []
    for x, y in sorted(pairs):
        sx, sy = shingles[x], shingles[y]
        if min(len(sx), len(sy)) / max(len(sx), len(sy)) < threshold:
            continue
        similarity = len(sx & sy) / len(sx | sy)
        if similarity >= threshold:
            groups.join(x, y)
            matched.append({"left_id": df.iloc[x].record_id, "right_id": df.iloc[y].record_id,
                            "jaccard": similarity, "label_disagreement": bool(df.iloc[x].label != df.iloc[y].label)})
    roots = [groups.find(i) for i in range(len(df))]
    names = {}
    for i, root in enumerate(roots):
        names[root] = min(names.get(root, df.iloc[i].record_id), df.iloc[i].record_id)
    return [names[root] for root in roots], matched, len(pairs)


def prepare(raw_dir, archive, output, threshold=0.85):
    out = Path(output).resolve()
    if out.exists() and any(out.iterdir()):
        raise FileExistsError(f"Output is not empty: {out}. Use a NEW output directory.")
    out.mkdir(parents=True, exist_ok=True)
    hashes = {}
    def read(name, required=True):
        if archive:
            with zipfile.ZipFile(archive) as z:
                path = "data/raw/" + name
                if path not in z.namelist():
                    if required:
                        raise FileNotFoundError(path)
                    return None
                content = z.read(path)
        else:
            path = Path(raw_dir) / name
            if not path.exists() and not required:
                return None
            content = path.read_bytes()
        import io
        hashes[name] = hashlib.sha256(content).hexdigest()
        # Fail on malformed rows; never silently skip them.
        return pd.read_csv(io.BytesIO(content), encoding="utf-8")
    records = []
    for name, label in [("tr_phishing.csv", 1), ("tr_legitimate.csv", 0)]:
        source = read(name)
        if not {"email_with_url", "email_without_url"}.issubset(source.columns):
            raise ValueError(f"Required text columns missing in {name}")
        for idx, row in source.iterrows():
            record = row.to_dict()
            record.update(record_id=sha(f"{name}:{idx}")[:20], source_file=name,
                          source_row=int(idx), label=label, language="tr", channel="email",
                          text=clean(row.email_with_url), text_without_url=clean(row.email_without_url))
            records.append(record)
    df = pd.DataFrame(records)
    input_n = len(df)
    quarantine = []
    def reject(mask, reason):
        nonlocal df
        part = df.loc[mask].copy()
        part["reason"] = reason
        quarantine.append(part)
        df = df.loc[~mask].copy()
    reject(df.text.eq("") | df.text_without_url.eq(""), "empty_variant")
    # Keep all conflicting exact texts out of supervised training.
    conflict = pd.Series(False, index=df.index)
    for col in ["text", "text_without_url"]:
        counts = df.groupby(col).label.nunique()
        conflict |= df[col].isin(counts[counts > 1].index)
    reject(conflict, "conflicting_exact_labels")
    reject(df.duplicated(["text", "text_without_url", "label"]), "duplicate_pair")
    df = df.reset_index(drop=True)
    print(f"Checking templates and near-duplicate candidates: {len(df)} records", flush=True)
    df["group_id"], near, candidate_n = group_records(df, threshold)
    splitter = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
    df["split"] = ""
    for fold, (_, idx) in enumerate(splitter.split(df, df.label, df.group_id)):
        df.loc[idx, "split"] = "test" if fold == 0 else "validation" if fold == 1 else "train"
    if df.groupby("group_id").split.nunique().max() != 1:
        raise AssertionError("Group leakage")
    for col in ["text", "text_without_url"]:
        if df.groupby(col).split.nunique().max() != 1:
            raise AssertionError("Exact-text leakage")
    for s in ["train", "validation", "test"]:
        part = df[df.split.eq(s)]
        if set(part.label.unique()) != {0, 1}:
            raise AssertionError("A split is missing a class")
        cols = ["record_id", "group_id", "source_file", "source_row", "language", "channel", "text", "label"]
        part[cols].to_csv(out / f"{s}.csv", index=False, encoding="utf-8-sig")
        view = part[cols].copy()
        view["text"] = part.text_without_url
        view.to_csv(out / f"{s}_without_url.csv", index=False, encoding="utf-8-sig")
    df.drop(columns=["email_with_url", "email_without_url"]).to_csv(out / "records_metadata.csv", index=False, encoding="utf-8-sig")
    pd.concat(quarantine, ignore_index=True).to_csv(out / "quarantine.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(near, columns=["left_id", "right_id", "jaccard", "label_disagreement"]).to_csv(out / "near_duplicate_pairs.csv", index=False)
    sms = read("smishing_imc25.csv", required=False)
    sms_n = 0
    if sms is not None:
        if not {"text", "language", "scam_type", "lure_principles"}.issubset(sms.columns):
            raise ValueError("SMS source schema changed")
        tr = sms[sms.language.eq("Turkish")].copy()
        tr["source_row"] = tr.index
        sms_n = len(tr)
        tr["binary_label_reviewed"] = pd.NA
        tr["review_note"] = ""
        tr.to_csv(out / "sms_tr_review.csv", index=False, encoding="utf-8-sig")
    # A deterministic, stratified development review sample; never sampled from test.
    sample = df[df.split.eq("train")].groupby("label", group_keys=False).sample(n=50, random_state=42).copy()
    sample["reviewed_label"] = pd.NA
    sample["review_note"] = ""
    sample.to_csv(out / "email_train_review_100.csv", index=False, encoding="utf-8-sig")
    summary = {"version": VERSION, "seed": 42, "source_sha256": hashes,
               "input_email_records": input_n, "usable_email_records": len(df),
               "quarantine_records": sum(len(x) for x in quarantine),
               "groups": int(df.group_id.nunique()), "largest_group": int(df.groupby("group_id").size().max()),
               "near_duplicate_threshold": threshold, "near_duplicate_candidates": candidate_n,
               "near_duplicate_pairs": len(near),
               "cross_label_near_pairs": sum(int(x['label_disagreement']) for x in near),
               "sms_review_rows": sms_n, "oversampling": False,
               "splits": {s: {"records": len(p), "labels": p.label.value_counts().to_dict()} for s, p in df.groupby("split")},
               "tone_by_label": pd.crosstab(df.tone, df.label).to_dict(orient="index") if "tone" in df else {},
               "checks": {"group_overlap": 0, "exact_text_overlap": 0, "sms_in_training": 0},
               "versions": {"python": platform.python_version(), "pandas": pd.__version__, "numpy": np.__version__, "scikit-learn": sklearn.__version__},
               "limitations": ["Source email labels preserved, not manually verified.", "Approximate lexical near-duplicate search; not exhaustive semantic deduplication.", "Internal single-source email split, not evidence of real SMS performance.", "Review label quality and lexical shortcuts before expensive model training."]}
    (out / "data_audit.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--archive", type=Path)
    inputs.add_argument("--raw-dir", type=Path)
    parser.add_argument("--output", type=Path, default=Path("data_v3"))
    parser.add_argument("--near-threshold", type=float, default=0.85)
    args = parser.parse_args()
    if not 0 < args.near_threshold <= 1:
        parser.error("near-threshold must be in (0,1]")
    prepare(args.raw_dir, args.archive, args.output, args.near_threshold)
