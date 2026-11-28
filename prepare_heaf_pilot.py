"""Build a separate HEAF training pilot and audit shared evaluation splits."""
import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "processed"
OUT = DATA / "heaf_pilot_v1"
REPORTS = ROOT / "test_results"
URL = re.compile(r"https?://\S+|www\.\S+", re.I)
TR = str.maketrans("\u00e7\u011f\u0131\u00f6\u015f\u00fc\u00c7\u011e\u0130\u00d6\u015e\u00dcI", "cgiosuCGIOSUI")
CONTEXTS = {
    "kart_hareketi": (
        r"\bkart(?:iniz|inla|tan|la|inizdan|inizla|inda)\w*|\btemassiz\b|\bprovizyon\b",
        r"harcama\w*|alisveris\w*|cekil\w*|provizyon|kart hareket\w*|iade\w*",
        r"yapildi\b|gerceklesti(?:rmistir|rilmistir)?\b|gerceklesmistir\b|kaydedildi\b|cekildi\b|provizyon(?:da|a alindi)\b|eklendi\b|bekleyen islem|iade edildi\b|yansidi\b|harcanmistir\b",
    ),
    "transfer_teyidi": (
        r"\biban\w*|\bhavale\b|\beft\b|\bdekont\w*|\btransfer\w*|hesab(?:a|ina)\b",
        r"odeme|tutar|havale|eft\b|dekont|transfer|iade",
        r"tamamlandi\b|yatirildi\b|aktarildi\b|yatirdim\b|odendi\b|gonderdim\b|gondermistim\b|gonderildi\b|ilettim\b|hesaba gecti\b|hesabina ulasti\b|arsivlendi\b|gerceklesti\b",
    ),
    "kod_guvenligi": (
        r"dogrulama|onay|oturum|giris|eslestirme|tek kullanimlik",
        r"\bkod(?:u\w*|unuz|:|\s+\d)|\bsifre(?:niz|:)|\banahtar(?:iniz|:)",
        r":\s*\d{5,8}\b|\bkod(?:u\w*)?\s+\d{5,8}\b|paylasmay|vermey|sorulmaz|gecerlilik|suresi doldu|olusturuldu|yalnizca.{0,40}ekran",
    ),
    "kurumsal_url": (
        r"https?://|www\.", r"toplanti|gundem|takvim|seminer|egitim|bulten|dokuman|ders|etkinlik|arsiv|program|rapor",
        r"bilgi|guncell|yayin|yayim|eklen|incele|paylasil|ulasabil|erisebil|duyuru|ayrinti|adres|notlar|degis|arsiv|belge",
    ),
}
CONTRASTS = {
    "kart_hareketi": (r"kart|harcama|provizyon", r"supheli|iptal|islem|bloke|harcama"),
    "transfer_teyidi": (r"iban|havale|eft\b|dekont|transfer", r"odeme|gonder|aktar|yatir|tutar"),
    "kod_guvenligi": (r"dogrulama|onay|oturum|giris", r"\bkod\w*|sifre|anahtar"),
    "kurumsal_url": (r"https?://|www\.", r"takvim|seminer|egitim|bulten|dokuman|ders|etkinlik|arsiv|program|rapor"),
}


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def write(path, rows, fields):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def norm(text):
    return text.translate(TR).lower()


def category(text, patterns):
    text = norm(text)
    clauses = re.split(r"(?<=[.!?])\s+|\n+", text)
    for name, group in patterns.items():
        # Finance/status candidates must share a sentence; an adjacent sentence
        # can carry the protective OTP warning.
        windows = clauses if patterns is CONTEXTS and name in {"kart_hareketi", "transfer_teyidi"} else [text]
        if any(all(re.search(pattern, window) for pattern in group) for window in windows):
            return name
    return None


def words(text):
    text = URL.sub(" urltoken ", norm(text))
    text = re.sub(r"\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b", " mailtoken ", text)
    return re.findall(r"[a-z]+", re.sub(r"\d+(?:[.,]\d+)*", " numtoken ", text))


def shingles(tokens):
    return set(zip(tokens, tokens[1:], tokens[2:], tokens[3:], tokens[4:]))


class TemplateIndex:
    def __init__(self):
        self.exact = set()
        self.groups = set()
        self.postings = defaultdict(list)
        self.templates = []

    def add(self, row):
        tokens = words(row["text"])
        self.exact.add(tuple(tokens))
        if row.get("group_id"):
            self.groups.add(row["group_id"])
        grams = shingles(tokens)
        self.templates.append(grams)
        for gram in grams:
            self.postings[gram].append(len(self.templates) - 1)

    def collision(self, row):
        if row.get("group_id") and row["group_id"] in self.groups:
            return "group"
        tokens = words(row["text"])
        if tuple(tokens) in self.exact:
            return "normalized_exact"
        grams = shingles(tokens)
        if len(grams) < 4:
            return None
        hits = Counter(
            i for gram in grams if len(self.postings.get(gram, ())) <= 64
            for i in self.postings.get(gram, ())
        )
        for i, _ in hits.most_common(32):
            other = self.templates[i]
            intersection = len(grams & other)
            if abs(len(grams) - len(other)) <= 0.3 * max(len(grams), len(other)) and intersection / len(grams | other) >= 0.72:
                return "near_template"
        return None


def filter_against(rows, index):
    kept, removed = [], Counter()
    for row in rows:
        reason = index.collision(row)
        if reason:
            removed[f"{row['label']}:{reason}"] += 1
        else:
            kept.append(row)
    return kept, dict(removed)


def main():
    baseline = read(DATA / "train_robust.csv")
    original = hashlib.sha256((DATA / "train_robust.csv").read_bytes()).hexdigest()
    metadata = {row["record_id"]: row for row in read(DATA / "records_metadata.csv")}
    validation = read(DATA / "validation.csv")
    test = read(DATA / "test.csv")
    stress = read(DATA / "stress_test_social_engineering.csv")
    golden = read(DATA / "benchmark_golden.csv")
    regression = json.loads((REPORTS / "guvenli_regresyon.json").read_text(encoding="utf-8"))
    previous = json.loads((REPORTS / "guvenli_regresyon_sonra.json").read_text(encoding="utf-8"))
    public_eval = validation + test + stress + golden + regression
    evaluation_index = TemplateIndex()
    for row in public_eval:
        evaluation_index.add(row)
    training_index = TemplateIndex()
    for row in baseline:
        training_index.add(row)
    assert not any(training_index.collision(row) for row in regression), "Regression matches original training"
    counts, selected = Counter(), []
    for row in baseline:
        label = row["label"]
        name = category(row["text"], CONTEXTS if label == "0" else CONTRASTS)
        if name:
            source = metadata.get(row["record_id"], {}).get("source_file", row["channel"])
            counts[(label, name, source)] += 1
            selected.append(dict(record_id=row["record_id"], label=label, category=name, source=source))

    pilot = [(row["category"], row["text"], "previous_pilot") for row in read(REPORTS / "egitim_adayi_guvenli.csv") if row["label"] == "0"]
    authored = json.loads((REPORTS / "heaf_guvenli_sentetik.json").read_text(encoding="utf-8"))
    additions, excluded = [], Counter()
    for name, text, source in pilot + [(name, text, "new_authored_synthetic") for name, text in authored]:
        record_id = "heaf-v1-" + hashlib.sha256(text.encode()).hexdigest()[:16]
        row = dict(record_id=record_id, group_id=record_id, text=text, label="0", has_url=int(bool(URL.search(text))), channel="synthetic_sms", category=name, source=source)
        reason = evaluation_index.collision(row) or training_index.collision(row)
        if reason:
            excluded[f"{source}:{reason}"] += 1
        else:
            additions.append(row)
            training_index.add(row)

    for row in regression:
        training_index.add(row)
    validation_clean, val_removed = filter_against(validation, training_index)
    for row in validation_clean:
        training_index.add(row)
    test_clean, test_removed = filter_against(test, training_index)
    stress_clean, stress_removed = filter_against(stress, training_index)
    golden_clean, golden_removed = filter_against(golden, training_index)
    assert {row["label"] for row in validation_clean} == {"0","1"}
    assert {row["label"] for row in test_clean} == {"0","1"}
    OUT.mkdir(exist_ok=True)
    write(OUT / "train_robust_enriched.csv", baseline + additions, list(baseline[0]) + ["category", "source"])
    write(OUT / "added_examples.csv", additions, list(additions[0]))
    write(OUT / "original_context_index.csv", selected, ["record_id", "label", "category", "source"])
    for name, rows in (("validation",validation_clean),("test",test_clean),("stress",stress_clean),("golden",golden_clean)):
        write(OUT / f"{name}.csv", rows, list(rows[0]))
    audit = {
        "original_sha256": original,
        "baseline_by_class": dict(Counter(row["label"] for row in baseline)),
        "existing_context_candidates": {"|".join(key): n for key,n in sorted(counts.items())},
        "added_by_class_category_source": {"|".join(key): n for key,n in sorted(Counter((r["label"],r["category"],r["source"]) for r in additions).items())},
        "excluded_additions": dict(excluded),
        "splits": {name: {"retained": dict(Counter(r["label"] for r in rows)), "removed_by_label_and_reason": removed} for name,rows,removed in (("validation",validation_clean,val_removed),("test",test_clean,test_removed),("stress",stress_clean,stress_removed),("golden",golden_clean,golden_removed))},
        "previous_false_alarms": [row["id"] for row in previous if row["decision"] != row["expected"]],
        "notes": "Context candidates are heuristic, not semantic ground truth. Original train positives are kept in each arm. Unreviewed SMS and held-out source rows are excluded from additions. The filtered repository test split is shared by both arms; previously inspected cases are not a new blind holdout.",
    }
    (REPORTS / "heaf_pilot_v1_audit.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()

