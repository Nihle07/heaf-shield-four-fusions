"""Measure the running app and the matching local code revision.

Usage: python regression_predict.py <once|sonra> <local-base-url>
"""

import csv
import json
from pathlib import Path
from urllib.request import Request, urlopen
import sys

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / 'test_results'
PROCESSED = ROOT / 'data' / 'processed'
DATASETS = ('benchmark_golden.csv', 'stress_test_social_engineering.csv', 'test.csv', 'test_without_url.csv')

def record(case, result):
    gate = result['layer1_gatekeeper']
    fusion = result['fusion_result']
    return {
        'id': case['id'], 'expected': case['expected'], 'decision': result['decision'],
        'blocked': gate['is_blocked'], 'signature': gate['signature'], 'reason': gate['reason'],
        'bert': result['raw_bert_probability'], 'rules': result['rule_based_score'],
        'fuzzy': fusion['fusion_score'] if fusion else None,
        'urls': result['detected_urls'], 'tactics': result['tactics'],
    }

def predict_http(base, case):
    body = json.dumps({'text': case['text']}).encode()
    request = Request(f'{base}/predict', body, {'Content-Type': 'application/json'})
    with urlopen(request, timeout=60) as response:
        return record(case, json.load(response))

def main(stage, base):
    cases = json.loads((OUTPUT / 'guvenli_regresyon.json').read_text(encoding='utf-8'))
    regression = [predict_http(base, case) for case in cases]
    path = OUTPUT / f'guvenli_regresyon_{stage}.json'
    path.write_text(json.dumps(regression, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print([(row['id'], row['decision'], row['signature'], row['bert'], row['rules'], row['fuzzy']) for row in regression], flush=True)

    import torch
    import app
    torch.set_num_threads(4)
    cache = {}
    reports = {}
    for dataset in DATASETS:
        with (PROCESSED / dataset).open(encoding='utf-8-sig', newline='') as source:
            cases = [row['text'] for row in csv.DictReader(source) if row['label'] == '1']
        # Reuse probabilities across overlapping datasets and both runs.
        gates = [app.check_layer1_fast_path(text)['is_blocked'] for text in cases]
        missing = list(dict.fromkeys(text for text, blocked in zip(cases, gates) if not blocked and text not in cache))
        for i in range(0, len(missing), 24):
            batch = missing[i:i + 24]
            inputs = app.tokenizer(batch, return_tensors='pt', truncation=True, padding=True, max_length=256).to(app.device)
            with torch.inference_mode():
                scores = app.model(**inputs).logits.softmax(dim=1)[:, app.PHISHING_LABEL_INDEX].tolist()
            cache.update(zip(batch, scores))
        counts = {}
        for text, blocked in zip(cases, gates):
            if blocked:
                decision = 'DOLANDIRICILIK_HIZLI_KAPI'
            else:
                score, _, _, features = app.extract_rule_based_features(text)
                decision = app.fusion_fuzzy_logic(cache[text], score, features)['decision']
            counts[decision] = counts.get(decision, 0) + 1
        reports[dataset] = {'total': len(cases), 'decisions': counts}
        print(dataset, reports[dataset], flush=True)
        (OUTPUT / f'etiketli_dolandiricilik_{stage}.json').write_text(json.dumps(reports, indent=2) + '\n', encoding='utf-8')

if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] not in {"once", "sonra"}:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])

