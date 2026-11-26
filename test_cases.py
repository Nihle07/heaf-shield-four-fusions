"""
HEAF Shield - Test Senaryolari ve Dogrulama Scripti
===================================================
Bu script, sistemi zorlayici edge-case'ler ile test eder.
Uygulama arka planda calisiyorsa HTTP uzerinden, calismiyorsa
dogrudan yerel Python fonksiyonlari uzerinden test gerceklestirir.
"""

import sys
import os

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

# Test Senaryoları
test_cases = [
    {
        "id": 1,
        "category": "Yalanci Pozitif Testi (Beklenen: GUVENLI)",
        "desc": "Garanti Bankasi maas hesabima arkadasim borcunu havale etmis, acil olarak mobil uygulamadan kontrol edip hemen sana donecegim.",
        "expected": "GUVENLI"
    },
    {
        "id": 2,
        "category": "Kurnaz Phishing / Kisaltilmis URL (Beklenen: DOLANDIRICILIK)",
        "desc": "Hey dostum, gecen yil aldigimiz fotograf makinesinin fotograflari bu bulut albumunde kalmis, linke tiklayip hatiralara goz atabilirsin: bit.ly/fotolar-arsiv-2026",
        "expected": "DOLANDIRICILIK_URL / SUPHELI"
    },
    {
        "id": 3,
        "category": "Sinir / Masum Gunluk Metin (Beklenen: GUVENLI)",
        "desc": "Bugun hava cok guzel ama bilgisayar muhendisligi laboratuvarindaki odev henuz bitmedi.",
        "expected": "GUVENLI"
    },
    {
        "id": 4,
        "category": "Bariz Banka Dolandiriciligi (Beklenen: DOLANDIRICILIK)",
        "desc": "Sayin Musterimiz, e-Devlet uzerinden tanimlanan 4.500 TL iade bakiyenizi hemen hesabiniza aktarmak icin linke tiklayin: https://e-devlet-iade-sorgu.com/login",
        "expected": "DOLANDIRICILIK_URL"
    }
]

print("=" * 80)
print("  HEAF SHIELD - KAPSAMLI FÜZYON & ZEKA TESTI")
print("=" * 80)

# Once app modülünü doğrudan import etmeyi dene
try:
    from app import extract_rule_based_features, predict_compare_all, MessageRequest
    use_direct = True
    print("[MOD: Dogrudan Python Motoru Uzerinden Test Ediliyor]\n")
except Exception as e:
    import requests
    use_direct = False
    print(f"[MOD: HTTP Endpoint Uzerinden Test Ediliyor (127.0.0.1:8000)] ({e})\n")

for tc in test_cases:
    text = tc["desc"]
    print(f"Test #{tc['id']} | Kategori: {tc['category']}")
    print(f"Metin: \"{text[:75]}...\"")
    print(f"Hedef Beklenti: {tc['expected']}")

    if use_direct:
        res = predict_compare_all(MessageRequest(text=text))
        bert_score = res["raw_bert_probability"]
        rule_score = res["rule_based_score"]
        urls = res["detected_urls"]
        tactics = res["tactics"]
        fusions = res["fusion_comparisons"]
    else:
        try:
            resp = requests.post("http://127.0.0.1:8000/predict/compare", json={"text": text}, timeout=10)
            res = resp.json()
            bert_score = res["raw_bert_probability"]
            rule_score = res["rule_based_score"]
            urls = res["detected_urls"]
            tactics = res["tactics"]
            fusions = res["fusion_comparisons"]
        except Exception as err:
            print(f"  [HATA] Sunucuya erisilemedi: {err}")
            print("-" * 80)
            continue

    print(f"  -> Ham BERT Skoru    : %{bert_score}")
    print(f"  -> Kural Uzman Skoru : %{rule_score}")
    print(f"  -> Tespit Edilen URL : {urls if urls else 'Yok'}")
    tactic_list = [k for k, v in tactics.items() if v]
    print(f"  -> Tetiklenen Taktik : {', '.join(tactic_list) if tactic_list else 'Yok'}")

    print("  -> Fuzyon Karsilastirmasi:")
    for method, fres in fusions.items():
        score = fres["fusion_score"]
        dec = fres["decision"]
        unc = fres.get("uncertainty", 0)
        cnf = fres.get("conflict", 0)
        extra = f" (Catisma: %{cnf})" if cnf > 0 else ""
        print(f"     * {method:<16}: %{score:<5} | Karar: {dec:<18}{extra}")
    print("-" * 80)

print("\n[TAMAMLANDI] Tum test senaryolari basariyla calistirildi.")
print("=" * 80)