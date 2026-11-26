"""Independent checks on exported files, without loading BERT."""
import json
import sys
from pathlib import Path
import pandas as pd

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "data_v3"
parts = []
for split in ["train", "validation", "test"]:
    df = pd.read_csv(root / f"{split}.csv")
    alt = pd.read_csv(root / f"{split}_without_url.csv")
    assert df.record_id.is_unique
    assert df.text.notna().all() and df.text.str.strip().ne("").all()
    assert set(df.label.unique()) == {0, 1}
    assert df.source_file.isin(["tr_phishing.csv", "tr_legitimate.csv"]).all()
    assert list(df.record_id) == list(alt.record_id)
    assert list(df.label) == list(alt.label)
    assert list(df.group_id) == list(alt.group_id)
    df["split"] = split
    df["alternate_text"] = alt.text
    parts.append(df)
all_rows = pd.concat(parts, ignore_index=True)
assert all_rows.record_id.is_unique
assert all_rows.groupby("group_id").split.nunique().max() == 1
assert all_rows.groupby("text").split.nunique().max() == 1
assert all_rows.groupby("alternate_text").split.nunique().max() == 1
id_to_group = all_rows.set_index("record_id").group_id.to_dict()
pairs = pd.read_csv(root / "near_duplicate_pairs.csv")
assert all(id_to_group[r.left_id] == id_to_group[r.right_id] for r in pairs.itertuples())
review = pd.read_csv(root / "email_train_review_100.csv")
assert set(review.record_id).issubset(set(parts[0].record_id))
sms = root / "sms_tr_review.csv"
if sms.exists():
    assert pd.read_csv(sms).binary_label_reviewed.isna().all()
report = json.loads((root / "data_audit.json").read_text(encoding="utf-8"))
assert len(all_rows) == report["usable_email_records"]
print(f"PASS: {len(all_rows)} records; disjoint groups/texts; matched URL variants; SMS isolated; review sample train-only.")
