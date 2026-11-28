import json

with open(r'c:\Users\nihle\1.yazem\hack\dolandırılmasak\scratch\fusion4_metrics.json', encoding='utf-8') as f:
    data = json.load(f)

methods = ['attention_gate','dempster_shafer','fuzzy_logic','bayesian']
labels  = {
    'attention_gate':  'Attention-Gate',
    'dempster_shafer': 'Dempster-Shafer',
    'fuzzy_logic':     'Fuzzy Logic',
    'bayesian':        'Bayesian',
}

ds_names = ['Stres Testi', 'Bilimsel Test', 'Linkless Test']

print(f"{'Yontem':<20} | {'ST-Acc':>7} | {'ST-F1':>7} | {'BT-Acc':>7} | {'BT-F1':>7} | {'LT-Acc':>7} | {'LT-F1':>7} | {'ORT-F1':>8}")
print('-'*95)
summary = {}
for m in methods:
    vals = [ds['results'][m] for ds in data]
    accs = [v['accuracy']*100 for v in vals]
    f1s  = [v['f1']*100 for v in vals]
    avg_f1 = sum(f1s)/3
    avg_acc = sum(accs)/3
    summary[m] = {'avg_f1': avg_f1, 'avg_acc': avg_acc, 'f1s': f1s, 'accs': accs}
    print(f"{labels[m]:<20} | {accs[0]:>6.1f}% | {f1s[0]:>6.1f}% | {accs[1]:>6.1f}% | {f1s[1]:>6.1f}% | {accs[2]:>6.1f}% | {f1s[2]:>6.1f}% | {avg_f1:>7.1f}%")

print()
best_f1  = max(methods, key=lambda m: summary[m]['avg_f1'])
best_acc = max(methods, key=lambda m: summary[m]['avg_acc'])
print(f"=> En iyi ORT F1  : {labels[best_f1]}  ({summary[best_f1]['avg_f1']:.1f}%)")
print(f"=> En iyi ORT Acc : {labels[best_acc]} ({summary[best_acc]['avg_acc']:.1f}%)")

print()
print("=== DETAYLI METRIKLER ===")
for i, ds in enumerate(data):
    print(f"\n[{ds['name']}]  total={ds['total']}  pos={ds['pos']}  neg={ds['neg']}")
    for m in methods:
        r = ds['results'][m]
        print(f"  {labels[m]:<20}: Acc=%{r['accuracy']*100:.1f}  Prec=%{r['precision']*100:.1f}  Rec=%{r['recall']*100:.1f}  F1=%{r['f1']*100:.1f}  Spec=%{r['specificity']*100:.1f}  FPR=%{r['fpr']*100:.1f}  TP={r['TP']} FP={r['FP']} TN={r['TN']} FN={r['FN']}")
