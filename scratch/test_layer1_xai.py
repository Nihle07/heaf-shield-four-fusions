import re
import json
import time

with open("rules.json", "r", encoding="utf-8") as f:
    RULES = json.load(f)

def normalize_tr(text: str) -> str:
    """Türkçe karakterleri ASCII eşleniklerine çevirip küçük harfe dönüştürür."""
    tr_map = str.maketrans("çğıöşüÇĞİÖŞÜİI", "cgiosucgiosuii")
    return text.translate(tr_map).lower()

def check_layer1_fast_path(text: str, rules: dict = RULES):
    t0 = time.perf_counter()
    text_norm = normalize_tr(text)
    
    # 1. URL ve Kısaltıcı Tespiti
    url_pattern = r'(?:https?://)?(?:www\.)?(?:[a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}(?:/[^\s]*)?|https?://[^\s]+|bit\.ly/[^\s]+|t\.co/[^\s]+'
    urls = re.findall(url_pattern, text)
    shortener_domains = [normalize_tr(sd) for sd in rules.get("shortener_domains", [])]
    has_shortener = any(any(sd in u.lower() for sd in shortener_domains) for u in urls)
    threat_keywords = [normalize_tr(kw) for kw in rules.get("threat_keywords", [])]
    threat_domain = any(any(kw in u.lower() for kw in threat_keywords) for u in urls) or has_shortener
    
    urgency_words = [normalize_tr(w) for w in rules.get("urgency_words", [])]
    has_urgency = any(w in text_norm for w in urgency_words)
    
    authority_words = [normalize_tr(w) for w in rules.get("authority_words", [])]
    has_authority = any(w in text_norm for w in authority_words)
    
    fear_words = [normalize_tr(w) for w in rules.get("fear_reward_words", [])]
    has_fear = any(w in text_norm for w in fear_words)
    
    action_words = [normalize_tr(w) for w in rules.get("action_demands", [])]
    has_action = any(w in text_norm for w in action_words)
    
    # İMZA A: Bilinen Tehdit Domaini veya Kısaltıcı + Oltalama Tetikleyicisi
    if threat_domain and (has_urgency or has_authority or has_fear or has_action):
        t1 = time.perf_counter()
        return {
            "is_blocked": True,
            "signature": "IMZA_A_TEHDIT_URL",
            "reason": "Tehdit İstihbarat Listeli veya Kısaltılmış Sahte Bağlantı",
            "decision": "DOLANDIRICILIK_HIZLI_KAPI",
            "confidence": 0.99,
            "latency_ms": round((t1 - t0) * 1000, 3)
        }
        
    # İMZA B: Linksiz Otorite + Finansal Eylem Gaspı (Polis/Savcılık/Terör/İcra + IBAN/Transfer/Hesaba Aktar)
    severe_authorities = ["savci", "savcilik", "bassarvcilik", "polis", "emniyet", "teror", "feto", "sorusturma", "icra", "cimer", "mahkeme"]
    has_severe_auth = any(sa in text_norm for sa in severe_authorities)
    
    # Kök bazlı esnek eylem yakalama
    severe_actions = ["iban", "hesaba aktar", "hesaba yatir", "para yatir", "para gonder", "havale", "transfer", "guvenlik hesabi", "emanet hesabi", "aktariniz", "parinizi aktar", "paranizi aktar"]
    has_severe_action = any(act in text_norm for act in severe_actions)
    
    if has_severe_auth and has_severe_action:
        t1 = time.perf_counter()
        return {
            "is_blocked": True,
            "signature": "IMZA_B_LINKSIZ_OTORITE_GASP",
            "reason": "Yetkili Kurum Taklidi ile Zorla Para/IBAN Transfer Talebi",
            "decision": "DOLANDIRICILIK_HIZLI_KAPI",
            "confidence": 0.98,
            "latency_ms": round((t1 - t0) * 1000, 3)
        }
        
    # İMZA C: Doğrudan Şifre / Onay Kodu İntihali
    cred_theft_words = ["sms kod", "onay kod", "sifrenizi soyle", "sifrenizi tusla", "arayan gorevli"]
    if any(cw in text_norm for cw in cred_theft_words):
        t1 = time.perf_counter()
        return {
            "is_blocked": True,
            "signature": "IMZA_C_SIFRE_INTIHALI",
            "reason": "Doğrudan SMS Onay Kodu veya Bankacılık Şifresi Talebi",
            "decision": "DOLANDIRICILIK_HIZLI_KAPI",
            "confidence": 0.98,
            "latency_ms": round((t1 - t0) * 1000, 3)
        }
        
    # İMZA D: Acil Yakın / Aile Numarası Taklidi ile Para Talebi
    if ("anne" in text_norm or "baba" in text_norm) and ("telefonum" in text_norm or "hattim" in text_norm) and ("havale" in text_norm or "para" in text_norm or "gonder" in text_norm):
        t1 = time.perf_counter()
        return {
            "is_blocked": True,
            "signature": "IMZA_D_AILE_PARA_TUZAGI",
            "reason": "Acil Aile Bireyi Taklidi ile Para / Havale Talebi",
            "decision": "DOLANDIRICILIK_HIZLI_KAPI",
            "confidence": 0.95,
            "latency_ms": round((t1 - t0) * 1000, 3)
        }

    t1 = time.perf_counter()
    return {
        "is_blocked": False,
        "signature": "TEMIZ_GECIS",
        "reason": "Katman 1 Bariz İmza Eşleşmedi (2. Katmana Sevk Edildi)",
        "decision": None,
        "confidence": 0.0,
        "latency_ms": round((t1 - t0) * 1000, 3)
    }

def extract_xai_features(text: str, rules: dict = RULES):
    text_norm = normalize_tr(text)
    
    # 1. Masum bağlam kontrolü
    innocent_phrases = [normalize_tr(p) for p in rules.get("innocent_context_phrases", [])]
    has_innocent = any(p in text_norm for p in innocent_phrases)
    
    # 2. Aciliyet
    urgency_words = [normalize_tr(w) for w in rules.get("urgency_words", [])]
    urgency_count = sum(1 for w in urgency_words if w in text_norm)
    urgency_norm = min(1.0, urgency_count / 1.5)
    
    # 3. Otorite
    authority_words = [normalize_tr(w) for w in rules.get("authority_words", [])]
    authority_count = sum(1 for w in authority_words if w in text_norm)
    authority_score = min(1.0, authority_count / 1.0)
    
    # 4. Korku / Tehdit / Ödül
    fear_words = [normalize_tr(w) for w in rules.get("fear_reward_words", [])]
    fear_count = sum(1 for w in fear_words if w in text_norm)
    fear_reward_norm = min(1.0, fear_count / 1.5)
    
    # 5. Eylem Talebi (IBAN, Şifre, Kod vb.)
    action_words = [normalize_tr(w) for w in rules.get("action_demands", [])]
    action_count = sum(1 for w in action_words if w in text_norm)
    action_norm = min(1.0, action_count / 1.0)
    
    # 6. URL Tespiti ve Riski
    url_pattern = r'(?:https?://)?(?:www\.)?(?:[a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}(?:/[^\s]*)?|https?://[^\s]+|bit\.ly/[^\s]+|t\.co/[^\s]+'
    urls = re.findall(url_pattern, text)
    has_url = len(urls) > 0
    shortener_domains = [normalize_tr(sd) for sd in rules.get("shortener_domains", [])]
    has_shortener = any(any(sd in u.lower() for sd in shortener_domains) for u in urls)
    threat_keywords = [normalize_tr(kw) for kw in rules.get("threat_keywords", [])]
    threat_domain = any(any(kw in u.lower() for kw in threat_keywords) for u in urls) or has_shortener
    
    url_risk = 0.0
    if has_url:
        url_risk = 1.0 if threat_domain else 0.6
        
    # Dinamik Ağırlık Dağılımı (Dynamic Weight Allocation)
    if has_url:
        weights = {"urgency": 0.15, "authority": 0.20, "fear": 0.20, "action": 0.25, "url": 0.20}
    else:
        # URL yoksa ağırlık kaybolmaz; eylem, otorite ve korkuya aktarılır!
        weights = {"urgency": 0.20, "authority": 0.25, "fear": 0.25, "action": 0.30, "url": 0.00}
        
    raw_score = (
        urgency_norm * weights["urgency"] +
        authority_score * weights["authority"] +
        fear_reward_norm * weights["fear"] +
        action_norm * weights["action"] +
        url_risk * weights["url"]
    )
    
    # Akıllı Masum Bağlam Azaltması
    # Sadece ve sadece kritik eylem ve ağır tehdit YOKSA indirim yap
    has_critical_indicators = (action_norm > 0 and (authority_score > 0 or fear_reward_norm > 0)) or url_risk >= 0.8
    if has_innocent and not has_url and not has_critical_indicators:
        raw_score *= 0.20
        
    manipulation_score = min(1.0, raw_score)
    
    tactics = {
        "acil_baski": urgency_count > 0,
        "otorite_taklidi": authority_score > 0,
        "korku_tehdit": fear_count > 0,
        "eylem_iban_sifre_talebi": action_count > 0,
        "tehdit_istihbarat_domain": threat_domain,
        "masum_baglam": has_innocent
    }
    
    features = {
        "urgency_norm": urgency_norm,
        "authority_score": authority_score,
        "fear_reward_norm": fear_reward_norm,
        "action_norm": action_norm,
        "url_risk": url_risk,
        "url_count": len(urls),
        "has_url": has_url,
        "weights": weights
    }
    
    return manipulation_score, urls, tactics, features

# Test edelim:
test_threat = "Sayin vatandasimiz hakkınızda teror ve fetö sorusturmasi baslatilmistir, polis tarafindan tutuklanmamak icin derhal savcilik guvenlik hesabina tum paranizi aktariniz"
test_safe = "Garanti Bankasi maas hesabima arkadasim borcunu havale etmis, acil olarak mobil uygulamadan kontrol edip hemen sana donecegim."

print("--- TEST 1: LINKSİZ TEHDİT MESAJI ---")
fp1 = check_layer1_fast_path(test_threat)
print("Katman 1 Hızlı Kapı:", fp1)
xai1, urls1, tac1, feat1 = extract_xai_features(test_threat)
print(f"Katman 2 XAI Skoru : %{xai1*100:.2f} (Taktikler: {tac1})")

print("\n--- TEST 2: MASUM BANKA MESAJI ---")
fp2 = check_layer1_fast_path(test_safe)
print("Katman 1 Hızlı Kapı:", fp2)
xai2, urls2, tac2, feat2 = extract_xai_features(test_safe)
print(f"Katman 2 XAI Skoru : %{xai2*100:.2f} (Taktikler: {tac2})")
