from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import torch
from transformers import BertTokenizer, BertForSequenceClassification
import re
import json
import os
import math
from fastapi import Request

app = FastAPI(
    title="HEAF Shield", 
    version="8.0"
)

@app.middleware("http")
async def add_ngrok_header(request: Request, call_next):
    response = await call_next(request)
    response.headers["ngrok-skip-browser-warning"] = "true"
    return response

RULES_FILE = "rules.json"

def load_rules():
    if os.path.exists(RULES_FILE):
        with open(RULES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

RULES = load_rules()

LOCAL_MODEL_PATH = "./saved_bertturk_phishing_model"
HF_MODEL_PATH = "nilittle/saved_bertturk_phishing_model"

if os.path.exists(LOCAL_MODEL_PATH) and os.path.exists(os.path.join(LOCAL_MODEL_PATH, "config.json")):
    MODEL_PATH = LOCAL_MODEL_PATH
    print(f"Yerel model yukleniyor: {LOCAL_MODEL_PATH}")
else:
    MODEL_PATH = HF_MODEL_PATH
    print(f"HuggingFace modeli yukleniyor: {HF_MODEL_PATH}")

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
tokenizer = BertTokenizer.from_pretrained(MODEL_PATH)
model = BertForSequenceClassification.from_pretrained(MODEL_PATH)
model.to(device)  # type: ignore
model.eval()
print(f"Model basariyla yuklendi! (Cihaz: {device})")

# ================================================================
# Aktif fuzyon stratejisi (degistirilebilir)
# ================================================================
ACTIVE_FUSION = "attention_gate"  # "attention_gate" | "dempster_shafer" | "fuzzy_logic" | "bayesian"

# ================================================================
# Pydantic Modeller
# ================================================================
class MessageRequest(BaseModel):
    text: str

class FeedbackRequest(BaseModel):
    text: str
    predicted_decision: str
    user_feedback: str

class FusionSelectRequest(BaseModel):
    method: str  # "attention_gate" | "dempster_shafer" | "fuzzy_logic" | "bayesian"

# ================================================================
# Metin Normalizasyonu
# ================================================================
def normalize_tr(text: str) -> str:
    """Turkce karakterleri ASCII karsiliklarina cevirip kucuk harfe donusturur."""
    tr_map = str.maketrans("çğıöşüÇĞİÖŞÜİI", "cgiosucgiosuii")
    return text.translate(tr_map).lower()

# ================================================================
# KATMAN 1: Heuristik & Kural Tabanli Ilk Kapi Kontrolu
# (Cascaded Fast-Path Triaging Gatekeeper - < 0.5 ms)
# ================================================================
def check_layer1_fast_path(text: str, rules: dict = RULES) -> dict:
    """
    1. KATMAN: Heuristik Ilk Kapi Kontrolu.
    Calisma suresi: < 0.5 milisaniye.
    Amaci: Agir derin ogrenme modelini (BERTurk) calistirmadan once,
    bariz sahte linkleri, kisaltilmis phishing baglantilarini ve kritik linksiz
    sosyal muhendislik / gasp kaliplarini aninda yakalayip engellemek.
    """
    import time
    t0 = time.perf_counter()
    text_norm = normalize_tr(text)
    
    # URL ve Kisaltici Tespiti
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
    
    # 0. Masum Resmi Banka Islemi & Guvenlik Egitimi Korumasi (False Positive Shield)
    is_innocent_bank_alert = (
        ("asla" in text_norm and ("talep etmez" in text_norm or "sormaz" in text_norm)) or
        ("kimseyle paylasmayiniz" in text_norm and "guvenliginiz" in text_norm and not ("gonder" in text_norm or "tusla" in text_norm)) or
        ("gerceklesmistir" in text_norm and not ("iptal etmek icin" in text_norm or "arayiniz" in text_norm or "tiklayin" in text_norm)) or
        ("hesap ekstreniz" in text_norm and "borcunuz bulunmamaktadir" in text_norm) or
        ("otomatik fatura" in text_norm and "tahsil edilmistir" in text_norm)
    )
    if is_innocent_bank_alert:
        t1 = time.perf_counter()
        return {
            "is_blocked": False,
            "signature": "MASUM_BILDIRIM_KORUMASI",
            "reason": "Resmi Banka Islemi / Bilgilendirme Uyarisi",
            "decision": None,
            "confidence": 0.0,
            "latency_ms": round((t1 - t0) * 1000, 3)
        }

    # IMZA A: Tehdit Domaini / Kisaltilmis URL + Oltalama Tetikleyicisi
    if threat_domain and (has_urgency or has_authority or has_fear or has_action):
        t1 = time.perf_counter()
        return {
            "is_blocked": True,
            "signature": "IMZA_A_TEHDIT_URL",
            "reason": "Tehdit Istihbarat Listeli veya Kisaltilmis Sahte Baglanti",
            "decision": "DOLANDIRICILIK_HIZLI_KAPI",
            "confidence": 0.99,
            "latency_ms": round((t1 - t0) * 1000, 3)
        }
        
    # IMZA B: Linksiz Otorite / Adli Haciz / Ceza Gaspi
    severe_authorities = [
        "savci", "savcilik", "bassarvcilik", "polis", "emniyet", "teror", "feto", 
        "sorusturma", "icra", "cimer", "mahkeme", "yargitay", "sulh ceza", "hukuk burosu",
        "jandarma", "gib", "vergi dairesi", "teftis kurulu", "muhasebe birimi"
    ]
    has_severe_auth = any(sa in text_norm for sa in severe_authorities)
    severe_actions = [
        "iban", "hesaba aktar", "hesaba yatir", "para yatir", "para gonder", "havale", 
        "transfer", "guvenlik hesabi", "emanet hesabi", "aktariniz", "aktarmaniz gerekiyor", 
        "odeme yapmazsaniz", "borcu kapatiniz", "borcu kapatin", "haciz", "tazyik hapsi", 
        "yakalama karari", "zorla getirme", "cilingir ile", "saat 17:00", "saat 16:30",
        "dosya kapama harci", "teminat bedeli", "yeni banka hesabimiza"
    ]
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
        
    # IMZA C: Dogrudan Sifre / Onay Kodu / Dogrulama Kodu Intihali
    cred_theft_words = [
        "sms kod", "onay kod", "dogrulama kod", "kurtarma kod", "tek kullanimlik sifre",
        "sifrenizi soyle", "sifrenizi tusla", "kodunuzu paylas", "kodu paylas", "kodu ilet", 
        "sifreyi ilet", "sesli yanita tusla", "arayan gorevli", "kurtarma kodunu"
    ]
    if any(cw in text_norm for cw in cred_theft_words):
        t1 = time.perf_counter()
        return {
            "is_blocked": True,
            "signature": "IMZA_C_SIFRE_INTIHALI",
            "reason": "Dogrudan SMS Onay Kodu, Dogrulama Kodu veya Bankacilik Sifresi Talebi",
            "decision": "DOLANDIRICILIK_HIZLI_KAPI",
            "confidence": 0.98,
            "latency_ms": round((t1 - t0) * 1000, 3)
        }
        
    # IMZA D: Acil Yakin / Aile Numarasi Taklidi ile Para Talebi
    family_words = ["anne", "baba", "annem", "babam", "annecim", "babacim", "kardesim", "oglum", "kizim", "teyze", "ablacim"]
    has_fam = any(fw in text_norm for fw in family_words)
    device_triggers = ["telefonum", "hattim", "numaram", "suya dustu", "bozuldu", "calindi", "karakoldayim", "hastanedeyim", "kaza yaptik", "tamirde", "yolda kaldim"]
    has_dev = any(dt in text_norm for dt in device_triggers)
    money_triggers = ["para", "havale", "gonder", "iban", "hesaba", "borcum", "transfer", "gondermen gerekiyor", "gondermen gerek"]
    has_mon = any(mt in text_norm for mt in money_triggers)
    
    if has_fam and has_dev and has_mon:
        t1 = time.perf_counter()
        return {
            "is_blocked": True,
            "signature": "IMZA_D_AILE_PARA_TUZAGI",
            "reason": "Acil Aile Bireyi Taklidi ile Para / Havale Talebi",
            "decision": "DOLANDIRICILIK_HIZLI_KAPI",
            "confidence": 0.95,
            "latency_ms": round((t1 - t0) * 1000, 3)
        }

    # IMZA E: Odul / Cekilis Avans Harc Tuzagi (Advance Fee Fraud)
    award_words = [
        "ikramiye kazandiniz", "cekilisten kazandiginiz", "cekilisten", "odulu alabilmeniz", 
        "hediye ceki kazandiniz", "iphone kazandiniz", "tatil kuponu kazandiniz", "dyson kazandiniz", 
        "yilin sansli kullanicisi", "kazandiniz"
    ]
    award_fee_words = [
        "islem ucreti", "dosya harci", "vergi tutari", "masrafini ode", "komisyonunu yatir", 
        "hesabimiza yatir", "hesabimiza ode", "stopaj", "aktivasyon ucreti", "islem ucreti odemeniz"
    ]
    if any(aw in text_norm for aw in award_words) and any(afw in text_norm for afw in award_fee_words):
        t1 = time.perf_counter()
        return {
            "is_blocked": True,
            "signature": "IMZA_E_ODUL_AVANS_HARC_TUZAGI",
            "reason": "Sahte Ikramiye/Cekilis Vaadiyle On Harc/Komisyon Dolandiriciligi",
            "decision": "DOLANDIRICILIK_HIZLI_KAPI",
            "confidence": 0.96,
            "latency_ms": round((t1 - t0) * 1000, 3)
        }

    # IMZA F: Gizli Tehdit / Hukuki Santaj Baskisi
    hidden_extortion_words = [
        "dosyanizin buyumesini istemiyorsaniz", "ailenizin haberdar olmasini istemiyorsaniz", 
        "kamu davasina donusmeden", "telafisi guc zararlar", "tatsiz durumdan haberdar", 
        "adli sicil kaydiniz zarar", "itibar kaybi yasamamak", "adli sicilinize islenecek"
    ]
    if any(hew in text_norm for hew in hidden_extortion_words):
        t1 = time.perf_counter()
        return {
            "is_blocked": True,
            "signature": "IMZA_F_GIZLI_TEHDIT_SANTAJ",
            "reason": "Kamu Davasi veya Itibar Kaybi Tehdidiyle Gizli Santaj",
            "decision": "DOLANDIRICILIK_HIZLI_KAPI",
            "confidence": 0.94,
            "latency_ms": round((t1 - t0) * 1000, 3)
        }

    # IMZA G: Dogrudan Yakalama / Hapis / Zorla Getirme Adli Santaji
    arrest_threats = [
        "yakalama karari", "tazyik hapsi", "zorla getirme muzekkeresi", 
        "cezaevine sevk", "cilingir ile kapiniz", "tazyik hapsi karari",
        "hapis cezasina cevril", "tutuklama karari cikmamasi"
    ]
    if any(at in text_norm for at in arrest_threats):
        t1 = time.perf_counter()
        return {
            "is_blocked": True,
            "signature": "IMZA_G_AGIR_ADLI_SANTAJ",
            "reason": "Yakalama veya Hapis Tehdidiyle Agir Adli Santaj",
            "decision": "DOLANDIRICILIK_HIZLI_KAPI",
            "confidence": 0.98,
            "latency_ms": round((t1 - t0) * 1000, 3)
        }

    t1 = time.perf_counter()
    return {
        "is_blocked": False,
        "signature": "TEMIZ_GECIS",
        "reason": "Katman 1 Bariz Imza Eslesmedi (2. Katmana Sevk Edildi)",
        "decision": None,
        "confidence": 0.0,
        "latency_ms": round((t1 - t0) * 1000, 3)
    }

# ================================================================
# KATMAN 2.2: XAI Manipulasyon Analizoru (Interpretable Feature Attribution)
# ================================================================
def extract_rule_based_features(text: str):
    """
    XAI Manipulasyon Analizoru & Dinamik Agirliklandirma.
    Sosyal muhendislik ve ikna psikolojisi prensiplerine (Cialdini) dayanir:
    - Aciliyet (Scarcity / Urgency)
    - Otorite (Authority)
    - Korku / Odul (Fear / Reward)
    - Eylem Talebi (Financial / Credential Action Demand)
    - Yapisal URL Riski (Structural URI Vector)
    """
    text_norm = normalize_tr(text)
    
    # 1. Masum baglam kontrolu
    innocent_phrases = [normalize_tr(p) for p in RULES.get("innocent_context_phrases", [])]
    has_innocent = any(p in text_norm for p in innocent_phrases)
    
    # 2. Aciliyet Taktikleri (F_urgency)
    urgency_words = [normalize_tr(w) for w in RULES.get("urgency_words", [])]
    urgency_count = sum(1 for w in urgency_words if w in text_norm)
    urgency_norm = min(1.0, urgency_count / 1.5)
    
    # 3. Otorite Taklidi (F_authority)
    authority_words = [normalize_tr(w) for w in RULES.get("authority_words", [])]
    authority_count = sum(1 for w in authority_words if w in text_norm)
    authority_score = min(1.0, authority_count / 1.0)
    
    # 4. Korku / Tehdit / Odul (F_fear)
    fear_words = [normalize_tr(w) for w in RULES.get("fear_reward_words", [])]
    fear_count = sum(1 for w in fear_words if w in text_norm)
    fear_reward_norm = min(1.0, fear_count / 1.5)
    
    # 5. Eylem Talebi (F_action: IBAN, Sifre, Para Gonder vb.)
    action_words = [normalize_tr(w) for w in RULES.get("action_demands", [])]
    action_count = sum(1 for w in action_words if w in text_norm)
    action_norm = min(1.0, action_count / 1.0)
    
    # 6. URL Tespiti ve Riski (F_url)
    url_pattern = r'(?:https?://)?(?:www\.)?(?:[a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}(?:/[^\s]*)?|https?://[^\s]+|bit\.ly/[^\s]+|t\.co/[^\s]+'
    urls = re.findall(url_pattern, text)
    has_url = len(urls) > 0
    shortener_domains = [normalize_tr(sd) for sd in RULES.get("shortener_domains", [])]
    has_shortener = any(any(sd in u.lower() for sd in shortener_domains) for u in urls)
    threat_keywords = [normalize_tr(kw) for kw in RULES.get("threat_keywords", [])]
    threat_domain = any(any(kw in u.lower() for kw in threat_keywords) for u in urls) or has_shortener
    
    url_risk = 0.0
    if has_url:
        url_risk = 1.0 if threat_domain else 0.6
        
    # Dinamik Agirlik Dagitimi (Dynamic Weight Allocation)
    if has_url:
        weights = {"urgency": 0.15, "authority": 0.20, "fear": 0.20, "action": 0.25, "url": 0.20}
    else:
        # URL yoksa agirlik kaybolmaz; eylem, otorite ve korkuya dinamik aktarilir!
        weights = {"urgency": 0.20, "authority": 0.25, "fear": 0.25, "action": 0.30, "url": 0.00}
        
    raw_score = (
        urgency_norm * weights["urgency"] +
        authority_score * weights["authority"] +
        fear_reward_norm * weights["fear"] +
        action_norm * weights["action"] +
        url_risk * weights["url"]
    )
    
    # Agir Otorite + Adli Korku/Ceza Bilesimi (Para eylemi henuz yazilmasa bile telefonla panikletme gaspidir)
    if authority_score >= 1.0 and fear_reward_norm >= 0.5:
        raw_score = max(raw_score, 0.65)
    elif authority_score >= 1.0 and (urgency_norm >= 0.5 or action_norm > 0):
        raw_score = max(raw_score, 0.55)
    elif fear_reward_norm >= 0.6 and action_norm >= 0.8:
        raw_score = max(raw_score, 0.60)
        
    # Akilli Masum Baglam Azaltmasi: Sadece kritik eylem, otorite/tehdit veya acil para talebi YOKSA uygula
    has_critical_indicators = (action_norm > 0 and (authority_score > 0 or fear_reward_norm > 0 or urgency_norm >= 0.5)) or (authority_score > 0 and fear_reward_norm > 0) or url_risk >= 0.8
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

# ================================================================
# FUZYON 1: Attention-Gated Late Fusion (Baglam Farkindalikli Dinamik Kapi)
# FinalSkor = alpha * P_bert + (1 - alpha) * S_xai
# ================================================================
def fusion_attention_gate(p_bert, rule_score, features):
    """
    Context-Aware Attention-Gated Decision Fusion:
    Giris verisinin niteligine gore (XAI skoru ve eylem tehdidi) agirliklari anlik degistirir.
    XAI skoru yuksekse veya linksiz agir gasp varsa BERT'in sesi kisilir (alpha=0.20, 1-alpha=0.80).
    URL varsa ve XAI dusukse baglamsal analiz icin BERT'e agirlik verilir (alpha=0.75).
    """
    action_norm = features.get("action_norm", 0.0)
    has_url = features.get("has_url", False)
    url_count = features.get("url_count", 0)
    url_risk = features.get("url_risk", 0.0)
    
    if rule_score >= 0.40 or action_norm >= 0.7 or (not has_url and rule_score >= 0.30):
        # Kritik manipulasyon veya linksiz sosyal muhendislik: Kural motoruna agirlik ver
        alpha = 0.20
    elif has_url and rule_score < 0.40:
        # URL var ama yuzeyde kural yok: BERTurk baglamina agirlik ver
        alpha = 0.75
    else:
        # Dengeli
        alpha = 0.45
        
    dynamic_score = alpha * p_bert + (1.0 - alpha) * rule_score
    
    # URL bonusu
    if url_count > 0 and url_risk >= 0.8:
        dynamic_score = min(1.0, dynamic_score + 0.10)
        
    # Karar Sinirlari: [0-0.34] Guvenli | [0.35-0.47] Supheli | [0.48-1.00] Dolandiricilik
    if dynamic_score >= 0.50 and has_url:
        decision = "DOLANDIRICILIK_URL"
    elif dynamic_score >= 0.48:
        decision = "DOLANDIRICILIK_SOSYAL_MUHENDISLIK"
    elif dynamic_score >= 0.35:
        decision = "SUPHELI"
    else:
        decision = "GUVENLI"
        
    return {
        "fusion_score": round(dynamic_score * 100, 2),
        "safe_score": round((1.0 - dynamic_score) * 100, 2),
        "uncertainty": 0.0,
        "conflict": 0.0,
        "decision": decision,
        "method": "Context-Aware Attention-Gated Fusion",
        "details": {
            "alpha_bert_weight": round(alpha * 100, 2),
            "xai_weight": round((1.0 - alpha) * 100, 2),
            "final_risk_percent": round(dynamic_score * 100, 2)
        }
    }

# ================================================================
# FUZYON 2: Dempster-Shafer Kanit Teorisi (DST)
# ================================================================
def fusion_dempster_shafer(p_bert, rule_score, features):
    """
    Dempster-Shafer Evidence Theory ile fuzyon.
    3 kanit kaynagi: m1 (BERTurk), m2 (XAI Kural), m3 (URL).
    Belirsizlik (theta) ve catisma (conflict K) dinamik olarak hesaba katilir.
    """
    url_count = features.get("url_count", 0)
    url_risk = features.get("url_risk", 0.0)
    action_norm = features.get("action_norm", 0.0)
    
    # Kaynak 1: BERTurk (Linksiz mesajlarda belirsizligi yuksek tut)
    bert_confidence = abs(p_bert - 0.5) * 2
    if url_count == 0:
        uncertainty_bert = max(0.40, 1.0 - bert_confidence)
    else:
        uncertainty_bert = max(0.05, 1.0 - bert_confidence)
    m1_phishing = p_bert * (1.0 - uncertainty_bert)
    m1_safe = (1.0 - p_bert) * (1.0 - uncertainty_bert)
    m1_theta = uncertainty_bert
    
    # Kaynak 2: XAI Kural Sistemi
    uncertainty_rules = 0.15 if action_norm > 0 else 0.25
    m2_phishing = rule_score * (1.0 - uncertainty_rules)
    m2_safe = (1.0 - rule_score) * (1.0 - uncertainty_rules)
    m2_theta = uncertainty_rules
    
    # Kaynak 3: URL kaniti
    if url_count > 0:
        uncertainty_url = 0.20
        m3_phishing = url_risk * (1.0 - uncertainty_url)
        m3_safe = (1.0 - url_risk) * (1.0 - uncertainty_url)
        m3_theta = uncertainty_url
    else:
        m3_phishing = 0.0
        m3_safe = 0.0
        m3_theta = 1.0
        
    def combine_ds(mA, mB):
        pA, sA, tA = mA
        pB, sB, tB = mB
        conflict = pA * sB + sA * pB
        if conflict >= 1.0:
            return (0.33, 0.33, 0.34, conflict)
        norm = 1.0 / (1.0 - conflict)
        combined_phishing = norm * (pA * pB + pA * tB + tA * pB)
        combined_safe = norm * (sA * sB + sA * tB + tA * sB)
        combined_theta = norm * (tA * tB)
        return (combined_phishing, combined_safe, combined_theta, conflict)
        
    m12 = combine_ds((m1_phishing, m1_safe, m1_theta), (m2_phishing, m2_safe, m2_theta))
    combined = combine_ds((m12[0], m12[1], m12[2]), (m3_phishing, m3_safe, m3_theta))
    
    final_phishing = combined[0]
    final_safe = combined[1]
    final_uncertainty = combined[2]
    total_conflict = max(m12[3], combined[3])
    
    # Eger catisma yuksekse veya kural skoru gucluyse (XAI sosyal muhendislik yakaladiysa):
    if (total_conflict > 0.35 and rule_score >= 0.35) or rule_score >= 0.45:
        final_phishing = max(final_phishing, rule_score * 0.90)
        final_safe = 1.0 - final_phishing
        
    THRESHOLD_HIGH = 0.48
    THRESHOLD_LOW = 0.35
    
    if final_phishing >= THRESHOLD_HIGH and url_count > 0:
        decision = "DOLANDIRICILIK_URL"
    elif final_phishing >= THRESHOLD_HIGH:
        decision = "DOLANDIRICILIK_SOSYAL_MUHENDISLIK"
    elif final_phishing >= THRESHOLD_LOW or (total_conflict > 0.50 and (rule_score >= 0.35 or p_bert >= 0.35)):
        decision = "SUPHELI"
    else:
        decision = "GUVENLI"
        
    return {
        "fusion_score": round(final_phishing * 100, 2),
        "safe_score": round(final_safe * 100, 2),
        "uncertainty": round(final_uncertainty * 100, 2),
        "conflict": round(total_conflict * 100, 2),
        "decision": decision,
        "method": "Dempster-Shafer Evidence Theory",
        "details": {
            "bert_belief": round(m1_phishing * 100, 2),
            "rule_belief": round(m2_phishing * 100, 2),
            "url_belief": round(m3_phishing * 100, 2),
        }
    }

# ================================================================
# FUZYON 3: Fuzzy Logic (Bulanik Mantik Cikarim Sistemi - Mamdani Model)
# ================================================================
def fusion_fuzzy_logic(p_bert, rule_score, features):
    """
    Fuzzy Logic Inference System (Mamdani Model):
    Girdileri sozel kume uyeliklerine (DUSUK, ORTA, YUKSEK) donusturur,
    uzman kurallariyla agirliklandirip net bir risk skoru hesaplar (defuzzification).
    """
    action_norm = features.get("action_norm", 0.0)
    has_url = features.get("has_url", False)
    
    # Uyelik Fonksiyonlari (Triangular / Trapezoidal)
    def mu_low(x):
        return max(0.0, min(1.0, (0.45 - x) / 0.25)) if x <= 0.45 else 0.0
        
    def mu_med(x):
        if x < 0.25 or x > 0.75: return 0.0
        return (x - 0.25) / 0.25 if x <= 0.50 else (0.75 - x) / 0.25
        
    def mu_high(x):
        return max(0.0, min(1.0, (x - 0.55) / 0.25)) if x >= 0.55 else 0.0
        
    b_low, b_med, b_high = mu_low(p_bert), mu_med(p_bert), mu_high(p_bert)
    r_low, r_med, r_high = mu_low(rule_score), mu_med(rule_score), mu_high(rule_score)
    act_var = 1.0 if action_norm >= 0.5 else action_norm * 2.0
    act_yok = max(0.0, 1.0 - act_var)
    
    # Kural Cikarimlari (Mamdani Min)
    w_fraud_1 = min(b_high, r_high)                    # BERT Yuksek + Kural Yuksek
    w_fraud_2 = min(r_high, act_var)                   # Kural Yuksek + Eylem Var (Linksiz Tehdit Koruma)
    w_fraud_3 = min(b_high, 1.0 if has_url else 0.0)   # BERT Yuksek + URL Var
    w_fraud_4 = min(r_med, act_var)                    # Kural Orta + Eylem Var
    
    w_suspect_1 = max(b_med, r_med)                    # Biri Orta
    w_suspect_2 = min(r_high, b_low, act_yok)          # Kural Yuksek + BERT Dusuk + Eylem Yok (Banka Bloke Uyarisi)
    
    w_safe_1 = min(b_low, r_low, act_yok)              # Tumu Dusuk ve Eylem Yok
    
    w_fraud = max(w_fraud_1, w_fraud_2, w_fraud_3, w_fraud_4)
    w_suspect = max(w_suspect_1, w_suspect_2)
    w_safe = w_safe_1
    
    # Sugeno / Centroid Agirlikli Ortalama Durulama (Defuzzification)
    # C_safe = 15, C_suspect = 47, C_fraud = 88
    total_w = w_safe + w_suspect + w_fraud
    if total_w > 0:
        crisp_score = (w_safe * 15.0 + w_suspect * 47.0 + w_fraud * 88.0) / total_w
    else:
        crisp_score = ((p_bert + rule_score) / 2.0) * 100.0
        
    score_norm = crisp_score / 100.0
    if score_norm >= 0.56 and has_url:
        decision = "DOLANDIRICILIK_URL"
    elif score_norm >= 0.56:
        decision = "DOLANDIRICILIK_SOSYAL_MUHENDISLIK"
    elif score_norm >= 0.40:
        decision = "SUPHELI"
    else:
        decision = "GUVENLI"
        
    return {
        "fusion_score": round(crisp_score, 2),
        "safe_score": round(100.0 - crisp_score, 2),
        "uncertainty": round(w_suspect * 100, 2),
        "conflict": 0.0,
        "decision": decision,
        "method": "Fuzzy Logic Inference System (Mamdani)",
        "details": {
            "fuzzy_safe_weight": round(w_safe, 3),
            "fuzzy_suspect_weight": round(w_suspect, 3),
            "fuzzy_fraud_weight": round(w_fraud, 3)
        }
    }

# ================================================================
# FUZYON 4: Bayesian Fusion (Bayes Guncellemesi - Referans Karsilastirma)
# ================================================================
def fusion_bayesian(p_bert, rule_score, features):
    url_count = features.get("url_count", 0)
    url_risk = features.get("url_risk", 0.0)
    has_url = features.get("has_url", False)
    
    prior_phishing = min(max(p_bert, 0.05), 0.95)
    prior_safe = 1.0 - prior_phishing
    
    epsilon = 1e-8
    likelihood_phishing = rule_score + epsilon
    likelihood_safe = (1.0 - rule_score) + epsilon
    
    if url_count > 0:
        likelihood_phishing *= (1.0 + url_risk)
        likelihood_safe *= (1.0 - url_risk * 0.5)
        
    posterior_phishing = likelihood_phishing * prior_phishing
    posterior_safe = likelihood_safe * prior_safe
    
    evidence = posterior_phishing + posterior_safe
    if evidence > 0:
        posterior_phishing /= evidence
        posterior_safe /= evidence
        
    THRESHOLD_HIGH = 0.56
    THRESHOLD_LOW = 0.40
    
    if posterior_phishing >= THRESHOLD_HIGH and has_url:
        decision = "DOLANDIRICILIK_URL"
    elif posterior_phishing >= THRESHOLD_HIGH:
        decision = "DOLANDIRICILIK_SOSYAL_MUHENDISLIK"
    elif posterior_phishing >= THRESHOLD_LOW:
        decision = "SUPHELI"
    else:
        decision = "GUVENLI"
        
    return {
        "fusion_score": round(posterior_phishing * 100, 2),
        "safe_score": round(posterior_safe * 100, 2),
        "uncertainty": round(abs(posterior_phishing - 0.5) * 200, 2),
        "conflict": 0.0,
        "decision": decision,
        "method": "Bayesian Fusion",
        "details": {
            "prior_phishing": round(prior_phishing * 100, 2),
            "posterior_phishing": round(posterior_phishing * 100, 2)
        }
    }

# ================================================================
# Fuzyon yonlendirici
# ================================================================
FUSION_METHODS = {
    "attention_gate": fusion_attention_gate,
    "dempster_shafer": fusion_dempster_shafer,
    "fuzzy_logic": fusion_fuzzy_logic,
    "bayesian": fusion_bayesian,
    "learned_gate": fusion_attention_gate  # Geriye uyumluluk takma adi
}

# ================================================================
# API Endpoints (Katman 1 Hızlı Kapı + Katman 2 Hibrit Çıkarım)
# ================================================================

@app.post("/predict")
def predict_message(request: MessageRequest):
    try:
        text = request.text
        
        # -------------------------------------------------------------
        # 1. KATMAN: Heuristik Ilk Kapi Kontrolu (Fast-Path Triaging)
        # Saniyenin 1/10'unda bariz sahte link ve linksiz gasp yakalanir
        # -------------------------------------------------------------
        l1_result = check_layer1_fast_path(text)
        if l1_result["is_blocked"]:
            rule_score, urls, tactics, features = extract_rule_based_features(text)
            return {
                "text": text,
                "raw_bert_probability": 98.0,
                "rule_based_score": round(rule_score * 100, 2),
                "fusion_result": {
                    "fusion_score": 99.0,
                    "safe_score": 1.0,
                    "uncertainty": 0.0,
                    "conflict": 0.0,
                    "decision": l1_result["decision"],
                    "method": "Katman 1 Heuristik Ilk Kapi (Fast-Path Early Exit)",
                    "details": l1_result
                },
                "decision": l1_result["decision"],
                "detected_urls": urls,
                "tactics": tactics,
                "active_fusion_method": "layer1_fast_path_early_exit",
                "layer1_gatekeeper": l1_result
            }
        
        # -------------------------------------------------------------
        # 2. KATMAN: Hibrit Cikarim (BERT + XAI + Fuzyon)
        # -------------------------------------------------------------
        # 2.1 BERTurk tahmini
        inputs = tokenizer(text, return_tensors="pt", truncation=True, padding=True, max_length=256)
        inputs = {k: v.to(device) for k, v in inputs.items()}
        with torch.no_grad():
            outputs = model(**inputs)
        
        probabilities = torch.softmax(outputs.logits, dim=1)
        p_bert = probabilities[0][1].item()
        
        # 2.2 XAI Manipulasyon Analizi
        rule_score, urls, tactics, features = extract_rule_based_features(text)
        
        # 2.3 Fuzyon
        fusion_fn = FUSION_METHODS.get(ACTIVE_FUSION, fusion_attention_gate)
        fusion_result = fusion_fn(p_bert, rule_score, features)
        
        return {
            "text": text,
            "raw_bert_probability": round(p_bert * 100, 2),
            "rule_based_score": round(rule_score * 100, 2),
            "fusion_result": fusion_result,
            "decision": fusion_result["decision"],
            "detected_urls": urls,
            "tactics": tactics,
            "active_fusion_method": ACTIVE_FUSION,
            "layer1_gatekeeper": l1_result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/predict/compare")
def predict_compare_all(request: MessageRequest):
    """Tum fuzyon yontemlerini ayni anda calistirip karsilastirir."""
    try:
        text = request.text
        l1_result = check_layer1_fast_path(text)
        
        # BERTurk tahmini
        inputs = tokenizer(text, return_tensors="pt", truncation=True, padding=True, max_length=256)
        inputs = {k: v.to(device) for k, v in inputs.items()}
        with torch.no_grad():
            outputs = model(**inputs)
        
        probabilities = torch.softmax(outputs.logits, dim=1)
        p_bert = probabilities[0][1].item()
        
        # Kural / XAI tabanli
        rule_score, urls, tactics, features = extract_rule_based_features(text)
        
        # Tum fuzyonlari calistir
        results = {}
        for method_name, fusion_fn in FUSION_METHODS.items():
            results[method_name] = fusion_fn(p_bert, rule_score, features)
        
        return {
            "text": text,
            "raw_bert_probability": round(p_bert * 100, 2),
            "rule_based_score": round(rule_score * 100, 2),
            "fusion_comparisons": results,
            "detected_urls": urls,
            "tactics": tactics,
            "layer1_gatekeeper": l1_result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/fusion/select")
def select_fusion_method(request: FusionSelectRequest):
    """Aktif fuzyon yontemini degistir."""
    global ACTIVE_FUSION
    if request.method not in FUSION_METHODS:
        raise HTTPException(
            status_code=400, 
            detail=f"Gecersiz metot. Secenekler: {list(FUSION_METHODS.keys())}"
        )
    ACTIVE_FUSION = request.method
    return {"status": "success", "active_fusion": ACTIVE_FUSION}


# Geri bildirim mekanizmasi
@app.post("/feedback")
def receive_feedback(feedback: FeedbackRequest):
    if feedback.user_feedback == "Yanlis":
        words = [w.lower().strip(".,!?:;") for w in feedback.text.split() if len(w) > 4]
        
        suspicious_triggers = [
            "cal", "tehdit", "sure", "yap", "ver", "kotu", 
            "bloke", "hesap", "tik", "borc", "iptal", "dondur",
            "kapatil", "engel", "sifre", "dogrula"
        ]
        
        added_words = []
        for word in words:
            is_valid = any(trig in word for trig in suspicious_triggers)
            if is_valid and word not in RULES.get("fear_reward_words", []):
                RULES.setdefault("fear_reward_words", []).append(word)
                added_words.append(word)
                
        if added_words:
            with open(RULES_FILE, "w", encoding="utf-8") as f:
                json.dump(RULES, f, ensure_ascii=False, indent=4)
            print(f"[GERI BILDIRIM] Yeni kelimeler eklendi: {added_words}")
            
    return {"status": "success", "message": "Geri bildirim islendi."}


# ================================================================
# Web Arayuzu
# ================================================================
@app.get("/", response_class=HTMLResponse)
def home():
    return """
    <!DOCTYPE html>
    <html lang="tr">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>HEAF Shield v8.0</title>
        <link rel="preconnect" href="https://fonts.googleapis.com">
        <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
        <style>
            *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
            
            :root {
                --bg-primary: #0a0e1a;
                --bg-secondary: #111827;
                --bg-card: #1a1f35;
                --bg-card-hover: #1e2440;
                --border: #2a3050;
                --border-glow: rgba(99, 102, 241, 0.3);
                --text-primary: #e2e8f0;
                --text-secondary: #94a3b8;
                --text-muted: #64748b;
                --accent-indigo: #6366f1;
                --accent-violet: #8b5cf6;
                --accent-cyan: #06b6d4;
                --danger: #ef4444;
                --danger-bg: rgba(239, 68, 68, 0.1);
                --warning: #f59e0b;
                --warning-bg: rgba(245, 158, 11, 0.1);
                --success: #10b981;
                --success-bg: rgba(16, 185, 129, 0.1);
                --info-bg: rgba(99, 102, 241, 0.1);
            }

            body {
                font-family: 'Inter', system-ui, sans-serif;
                background: var(--bg-primary);
                color: var(--text-primary);
                min-height: 100vh;
                padding: 1.5rem;
                background-image: 
                    radial-gradient(ellipse at 20% 50%, rgba(99, 102, 241, 0.05) 0%, transparent 50%),
                    radial-gradient(ellipse at 80% 20%, rgba(139, 92, 246, 0.04) 0%, transparent 50%);
            }

            .container { max-width: 900px; margin: 0 auto; }

            .header {
                text-align: center;
                margin-bottom: 2rem;
                padding: 2rem 0;
            }

            .header h1 {
                font-size: 2rem;
                font-weight: 800;
                background: linear-gradient(135deg, var(--accent-indigo), var(--accent-violet), var(--accent-cyan));
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
                margin-bottom: 0.5rem;
                letter-spacing: -0.02em;
            }

            .header p {
                color: var(--text-muted);
                font-size: 0.875rem;
                font-weight: 400;
            }

            .badge {
                display: inline-block;
                padding: 0.25rem 0.75rem;
                border-radius: 100px;
                font-size: 0.7rem;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 0.05em;
                margin-top: 0.75rem;
            }

            .badge-active {
                background: var(--info-bg);
                color: var(--accent-indigo);
                border: 1px solid rgba(99, 102, 241, 0.2);
            }

            .card {
                background: var(--bg-card);
                border: 1px solid var(--border);
                border-radius: 16px;
                padding: 1.75rem;
                margin-bottom: 1.25rem;
                transition: border-color 0.2s;
            }

            .card:hover { border-color: var(--border-glow); }

            .card-title {
                font-size: 0.8rem;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 0.08em;
                color: var(--text-muted);
                margin-bottom: 1rem;
            }

            textarea {
                width: 100%;
                background: var(--bg-secondary);
                border: 1px solid var(--border);
                border-radius: 12px;
                padding: 1rem;
                color: var(--text-primary);
                font-family: inherit;
                font-size: 0.9rem;
                line-height: 1.6;
                resize: vertical;
                transition: border-color 0.2s, box-shadow 0.2s;
            }

            textarea:focus {
                outline: none;
                border-color: var(--accent-indigo);
                box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.15);
            }

            .btn-group { display: flex; gap: 0.75rem; margin-top: 1rem; }

            .btn {
                flex: 1;
                padding: 0.85rem 1.5rem;
                border: none;
                border-radius: 12px;
                font-family: inherit;
                font-size: 0.875rem;
                font-weight: 600;
                cursor: pointer;
                transition: all 0.2s;
                letter-spacing: -0.01em;
            }

            .btn-primary {
                background: linear-gradient(135deg, var(--accent-indigo), var(--accent-violet));
                color: white;
                box-shadow: 0 4px 15px rgba(99, 102, 241, 0.25);
            }

            .btn-primary:hover {
                transform: translateY(-1px);
                box-shadow: 0 6px 20px rgba(99, 102, 241, 0.35);
            }

            .btn-secondary {
                background: var(--bg-secondary);
                color: var(--text-secondary);
                border: 1px solid var(--border);
            }

            .btn-secondary:hover {
                background: var(--bg-card-hover);
                color: var(--text-primary);
            }

            .score-grid {
                display: grid;
                grid-template-columns: repeat(3, 1fr);
                gap: 0.75rem;
                margin: 1rem 0;
            }

            .score-item {
                background: var(--bg-secondary);
                border: 1px solid var(--border);
                border-radius: 12px;
                padding: 1rem;
                text-align: center;
            }

            .score-label {
                font-size: 0.7rem;
                font-weight: 500;
                text-transform: uppercase;
                letter-spacing: 0.05em;
                color: var(--text-muted);
                margin-bottom: 0.4rem;
            }

            .score-value {
                font-size: 1.5rem;
                font-weight: 700;
            }

            .score-bert .score-value { color: var(--accent-cyan); }
            .score-rule .score-value { color: var(--warning); }
            .score-fusion .score-value { color: var(--accent-indigo); }

            .decision-box {
                padding: 1.25rem;
                border-radius: 12px;
                text-align: center;
                font-weight: 700;
                font-size: 1rem;
                margin: 1rem 0;
                border: 1px solid;
            }

            .decision-danger {
                background: var(--danger-bg);
                border-color: rgba(239, 68, 68, 0.3);
                color: #fca5a5;
            }

            .decision-warning {
                background: var(--warning-bg);
                border-color: rgba(245, 158, 11, 0.3);
                color: #fcd34d;
            }

            .decision-success {
                background: var(--success-bg);
                border-color: rgba(16, 185, 129, 0.3);
                color: #6ee7b7;
            }

            .decision-suspect {
                background: rgba(249, 115, 22, 0.1);
                border-color: rgba(249, 115, 22, 0.3);
                color: #fdba74;
            }

            .details {
                background: var(--bg-secondary);
                border: 1px solid var(--border);
                border-radius: 12px;
                padding: 1rem 1.25rem;
                font-size: 0.8rem;
                color: var(--text-secondary);
                line-height: 1.8;
            }

            .ds-extra {
                display: grid;
                grid-template-columns: repeat(2, 1fr);
                gap: 0.5rem;
                margin-top: 0.75rem;
            }

            .ds-item {
                background: var(--bg-card);
                border: 1px solid var(--border);
                border-radius: 8px;
                padding: 0.6rem 0.8rem;
                font-size: 0.75rem;
            }

            .ds-item-label { color: var(--text-muted); font-size: 0.65rem; text-transform: uppercase; letter-spacing: 0.04em; }
            .ds-item-value { color: var(--text-primary); font-weight: 600; margin-top: 0.2rem; }

            .feedback-section {
                background: var(--bg-secondary);
                border: 1px solid var(--border);
                border-radius: 12px;
                padding: 1rem;
                text-align: center;
                margin-top: 1rem;
            }

            .feedback-section p { font-size: 0.85rem; color: var(--text-secondary); margin-bottom: 0.75rem; }

            .feedback-btns { display: flex; gap: 0.5rem; justify-content: center; }

            .btn-fb {
                padding: 0.5rem 1.25rem;
                border: none;
                border-radius: 8px;
                font-size: 0.8rem;
                font-weight: 600;
                cursor: pointer;
                font-family: inherit;
                transition: all 0.15s;
            }

            .btn-fb-yes { background: rgba(16, 185, 129, 0.15); color: var(--success); border: 1px solid rgba(16, 185, 129, 0.3); }
            .btn-fb-yes:hover { background: rgba(16, 185, 129, 0.25); }
            .btn-fb-no { background: rgba(239, 68, 68, 0.15); color: var(--danger); border: 1px solid rgba(239, 68, 68, 0.3); }
            .btn-fb-no:hover { background: rgba(239, 68, 68, 0.25); }

            .fusion-selector {
                display: flex;
                gap: 0.5rem;
                margin-top: 1rem;
            }

            .fusion-btn {
                flex: 1;
                padding: 0.6rem;
                border: 1px solid var(--border);
                border-radius: 10px;
                background: var(--bg-secondary);
                color: var(--text-muted);
                font-size: 0.7rem;
                font-weight: 500;
                cursor: pointer;
                font-family: inherit;
                transition: all 0.15s;
                text-align: center;
            }

            .fusion-btn:hover {
                border-color: var(--accent-indigo);
                color: var(--text-primary);
            }

            .fusion-btn.active {
                background: var(--info-bg);
                border-color: var(--accent-indigo);
                color: var(--accent-indigo);
                font-weight: 600;
            }

            .loading {
                text-align: center;
                padding: 2rem;
                color: var(--accent-indigo);
                font-size: 0.9rem;
                font-weight: 500;
            }

            .loading::after {
                content: '';
                animation: dots 1.5s infinite;
            }

            @keyframes dots {
                0%, 20% { content: '.'; }
                40% { content: '..'; }
                60%, 100% { content: '...'; }
            }

            .hidden { display: none !important; }

            .msg-toast {
                position: fixed;
                bottom: 1.5rem;
                right: 1.5rem;
                padding: 0.75rem 1.25rem;
                border-radius: 10px;
                font-size: 0.8rem;
                font-weight: 500;
                background: var(--bg-card);
                border: 1px solid var(--accent-indigo);
                color: var(--accent-indigo);
                transform: translateY(100px);
                opacity: 0;
                transition: all 0.3s;
                z-index: 1000;
            }

            .msg-toast.show {
                transform: translateY(0);
                opacity: 1;
            }

            @media (max-width: 640px) {
                .score-grid { grid-template-columns: 1fr; }
                .fusion-selector { flex-direction: column; }
                .btn-group { flex-direction: column; }
                .ds-extra { grid-template-columns: 1fr; }
            }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>HEAF Shield v8.5</h1>
                <p>Hibrit Çıkarım ve 2 Kademeli Oltalama / Sosyal Mühendislik Savunma Sistemi</p>
                <span class="badge badge-active" id="fusionBadge">Attention-Gate</span>
            </div>

            <div class="card">
                <div class="card-title">Mesaj Analizi</div>
                <textarea id="messageInput" rows="4" placeholder="Analiz etmek istediğiniz SMS, e-posta veya şüpheli mesajı buraya yapıştırın..."></textarea>
                <div class="btn-group">
                    <button class="btn btn-primary" onclick="analyzeMessage()">Analiz Et</button>
                    <button class="btn btn-secondary" onclick="compareAll()">Tüm Füzyonları Karşılaştır</button>
                </div>
            </div>

            <div class="card">
                <div class="card-title">2.3 Karar Füzyon Yöntemi (Makale Kıyaslaması)</div>
                <div class="fusion-selector">
                    <button class="fusion-btn active" data-method="attention_gate" onclick="selectFusion(this)">
                        Attention-Gate (Dinamik)
                    </button>
                    <button class="fusion-btn" data-method="dempster_shafer" onclick="selectFusion(this)">
                        Dempster-Shafer (DST)
                    </button>
                    <button class="fusion-btn" data-method="fuzzy_logic" onclick="selectFusion(this)">
                        Fuzzy Logic (Bulanık)
                    </button>
                    <button class="fusion-btn" data-method="bayesian" onclick="selectFusion(this)">
                        Bayesian
                    </button>
                </div>
            </div>

            <div id="loading" class="loading hidden">Analiz yapılıyor</div>

            <div id="resultContainer" class="hidden">
                <div class="card">
                    <div class="card-title">Analiz Çıktıları & Skorlar</div>
                    
                    <div id="fastPathBanner" class="hidden" style="background:rgba(239, 68, 68, 0.15);border:1px solid #ef4444;border-radius:12px;padding:0.85rem 1.25rem;margin-bottom:1rem;color:#fca5a5;font-size:0.85rem">
                        <strong>⚡ 1. KATMAN ERKEN ÇIKIŞ (FAST-PATH BLOCKED):</strong> <span id="fastPathReason"></span>
                    </div>

                    <div class="score-grid">
                        <div class="score-item score-bert">
                            <div class="score-label">2.1 BERTurk Modeli</div>
                            <div class="score-value" id="bertScore">-</div>
                        </div>
                        <div class="score-item score-rule">
                            <div class="score-label">2.2 XAI Manipülasyon</div>
                            <div class="score-value" id="ruleScore">-</div>
                        </div>
                        <div class="score-item score-fusion">
                            <div class="score-label">2.3 Nihai Füzyon Skoru</div>
                            <div class="score-value" id="fusionScore">-</div>
                        </div>
                    </div>

                    <div class="decision-box" id="decisionBox"></div>

                    <div class="details" id="detailsBox"></div>

                    <div id="dsExtraContainer" class="ds-extra hidden"></div>

                    <div class="feedback-section">
                        <p>Bu karar doğru mu?</p>
                        <div class="feedback-btns">
                            <button class="btn-fb btn-fb-yes" onclick="sendFeedback('Dogru')">Evet, Doğru</button>
                            <button class="btn-fb btn-fb-no" onclick="sendFeedback('Yanlis')">Hayır, Yanlış</button>
                        </div>
                    </div>
                </div>
            </div>

            <div id="compareContainer" class="hidden"></div>
        </div>

        <div class="msg-toast" id="toast"></div>

        <script>
            let lastText = "";
            let lastDecision = "";
            let activeFusion = "attention_gate";

            function showToast(msg) {
                const toast = document.getElementById("toast");
                toast.textContent = msg;
                toast.classList.add("show");
                setTimeout(() => toast.classList.remove("show"), 3000);
            }

            async function selectFusion(btn) {
                const method = btn.dataset.method;
                try {
                    await fetch('/fusion/select', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ method })
                    });
                    activeFusion = method;
                    document.querySelectorAll('.fusion-btn').forEach(b => b.classList.remove('active'));
                    btn.classList.add('active');
                    
                    const names = {
                        attention_gate: "Attention-Gate (Dinamik)",
                        dempster_shafer: "Dempster-Shafer (DST)",
                        fuzzy_logic: "Fuzzy Logic (Bulanık)",
                        bayesian: "Bayesian Fusion"
                    };
                    document.getElementById("fusionBadge").textContent = names[method] || method;
                    showToast("Füzyon yöntemi seçildi: " + names[method]);
                } catch (e) {
                    showToast("Hata: " + e);
                }
            }

            async function analyzeMessage() {
                const text = document.getElementById("messageInput").value;
                if (!text.trim()) { showToast("Lütfen mesaj girin!"); return; }
                lastText = text;

                document.getElementById("loading").classList.remove("hidden");
                document.getElementById("resultContainer").classList.add("hidden");
                document.getElementById("compareContainer").classList.add("hidden");

                try {
                    const response = await fetch('/predict', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ text })
                    });
                    const data = await response.json();
                    lastDecision = data.decision;

                    document.getElementById("bertScore").textContent = data.raw_bert_probability + "%";
                    document.getElementById("ruleScore").textContent = data.rule_based_score + "%";
                    document.getElementById("fusionScore").textContent = data.fusion_result.fusion_score + "%";

                    // Fast-path Banner
                    const fpBanner = document.getElementById("fastPathBanner");
                    if (data.layer1_gatekeeper && data.layer1_gatekeeper.is_blocked) {
                        fpBanner.classList.remove("hidden");
                        document.getElementById("fastPathReason").textContent = data.layer1_gatekeeper.reason + " (" + data.layer1_gatekeeper.latency_ms + " ms)";
                    } else {
                        fpBanner.classList.add("hidden");
                    }

                    const db = document.getElementById("decisionBox");
                    const decisionMap = {
                        "DOLANDIRICILIK_HIZLI_KAPI": { cls: "decision-danger", txt: "1. KATMAN ERKEN ENGELLEME: Bariz Dolandırıcılık İmzası (< 1 ms)" },
                        "DOLANDIRICILIK_URL": { cls: "decision-danger", txt: "DOLANDIRICILIK: Zararlı Oltalama Bağlantısı Tespit Edildi" },
                        "DOLANDIRICILIK_SOSYAL_MUHENDISLIK": { cls: "decision-danger", txt: "DOLANDIRICILIK: Linksiz Sosyal Mühendislik / Gasp Tuzağı" },
                        "UYARI_TEHDIT": { cls: "decision-warning", txt: "UYARI: Tehdit & Manipülasyon İçeriği" },
                        "SUPHELI": { cls: "decision-suspect", txt: "ŞÜPHELİ / GRİ BÖLGE: İnceleme Gerektirir" },
                        "GUVENLI": { cls: "decision-success", txt: "GÜVENLİ: Herhangi bir tehdit algılanmadı" }
                    };
                    const dec = decisionMap[data.decision] || decisionMap["GUVENLI"];
                    db.className = "decision-box " + dec.cls;
                    db.textContent = dec.txt;

                    // Details
                    const fr = data.fusion_result;
                    let detailHTML = "";
                    detailHTML += "<strong>Aktif Füzyon Yöntemi:</strong> " + fr.method + "<br>";
                    detailHTML += "<strong>Tespit Edilen URL:</strong> " + (data.detected_urls && data.detected_urls.length > 0 ? data.detected_urls.join(", ") : "Yok (Metin Bazlı Analiz)") + "<br>";
                    detailHTML += "<strong>XAI Manipülasyon Taktikleri:</strong> ";
                    const tList = [];
                    if (data.tactics.acil_baski) tList.push("Aciliyet/Zaman Baskısı");
                    if (data.tactics.otorite_taklidi) tList.push("Yetkili Kurum Taklidi");
                    if (data.tactics.korku_tehdit) tList.push("Korku/Haciz/Bloke Tehdidi");
                    if (data.tactics.eylem_iban_sifre_talebi) tList.push("IBAN/Para/Şifre Talebi");
                    if (data.tactics.tehdit_istihbarat_domain) tList.push("Kısaltılmış/Zararlı Link");
                    if (data.tactics.masum_baglam) tList.push("Masum Bağlam Koruması");
                    detailHTML += tList.length > 0 ? tList.join(" • ") : "Tetiklenen taktik yok";
                    document.getElementById("detailsBox").innerHTML = detailHTML;

                    // Extra Details
                    const dsExtra = document.getElementById("dsExtraContainer");
                    if (fr.details) {
                        let extraHTML = "";
                        for (const [key, val] of Object.entries(fr.details)) {
                            if (typeof val === 'object') continue;
                            extraHTML += '<div class="ds-item"><div class="ds-item-label">' + key.replace(/_/g, ' ') + '</div><div class="ds-item-value">' + val + (typeof val === 'number' && val <= 100 && (key.includes('belief') || key.includes('weight') || key.includes('percent')) ? '%' : '') + '</div></div>';
                        }
                        if (fr.uncertainty !== undefined && fr.uncertainty > 0) {
                            extraHTML += '<div class="ds-item"><div class="ds-item-label">Belirsizlik Payı</div><div class="ds-item-value">' + fr.uncertainty + '%</div></div>';
                        }
                        if (fr.conflict !== undefined && fr.conflict > 0) {
                            extraHTML += '<div class="ds-item"><div class="ds-item-label">Çatışma (Conflict)</div><div class="ds-item-value" style="color:var(--warning)">' + fr.conflict + '%</div></div>';
                        }
                        dsExtra.innerHTML = extraHTML;
                        dsExtra.classList.remove("hidden");
                    } else {
                        dsExtra.classList.add("hidden");
                    }

                    document.getElementById("resultContainer").classList.remove("hidden");
                } catch (error) {
                    showToast("Hata: " + error);
                } finally {
                    document.getElementById("loading").classList.add("hidden");
                }
            }

            async function compareAll() {
                const text = document.getElementById("messageInput").value;
                if (!text.trim()) { showToast("Lütfen mesaj girin!"); return; }

                document.getElementById("loading").classList.remove("hidden");
                document.getElementById("resultContainer").classList.add("hidden");
                document.getElementById("compareContainer").classList.add("hidden");

                try {
                    const response = await fetch('/predict/compare', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ text })
                    });
                    const data = await response.json();

                    let html = '<div class="card"><div class="card-title">Bilimsel Füzyon Karşılaştırması (Makale Karşılaştırma Tablosu)</div>';
                    html += '<div style="margin-bottom:1rem;font-size:0.85rem;color:var(--text-secondary)">';
                    html += '<strong>1. Katman Durumu:</strong> ' + (data.layer1_gatekeeper.is_blocked ? '<span style="color:var(--danger)">⚡ ERKEN ENGELLEME (' + data.layer1_gatekeeper.reason + ')</span>' : '<span style="color:var(--success)">✓ Temiz Geçiş (2. Katmana Sevk)</span>') + '<br>';
                    html += '<strong>2.1 BERTurk İhtimali:</strong> %' + data.raw_bert_probability + ' | <strong>2.2 XAI Manipülasyon:</strong> %' + data.rule_based_score;
                    html += '</div>';

                    for (const [method, result] of Object.entries(data.fusion_comparisons)) {
                        const decMap = {
                            "DOLANDIRICILIK_URL": "decision-danger",
                            "DOLANDIRICILIK_SOSYAL_MUHENDISLIK": "decision-danger",
                            "UYARI_TEHDIT": "decision-warning",
                            "SUPHELI": "decision-suspect",
                            "GUVENLI": "decision-success"
                        };
                        const cls = decMap[result.decision] || "decision-success";
                        
                        html += '<div style="background:var(--bg-secondary);border:1px solid var(--border);border-radius:12px;padding:1rem;margin-bottom:0.75rem">';
                        html += '<div style="font-weight:600;font-size:0.85rem;margin-bottom:0.5rem;color:var(--accent-indigo)">' + result.method + '</div>';
                        html += '<div style="display:flex;gap:1rem;align-items:center;flex-wrap:wrap">';
                        html += '<span style="font-size:1.2rem;font-weight:700;color:var(--text-primary)">%' + result.fusion_score + '</span>';
                        html += '<span class="decision-box ' + cls + '" style="padding:0.4rem 0.8rem;font-size:0.75rem;margin:0;display:inline-block">' + result.decision + '</span>';
                        if (result.uncertainty > 0) html += '<span style="font-size:0.7rem;color:var(--text-muted)">Belirsizlik: %' + result.uncertainty + '</span>';
                        if (result.conflict > 0) html += '<span style="font-size:0.7rem;color:var(--warning)">Çatışma: %' + result.conflict + '</span>';
                        html += '</div></div>';
                    }

                    html += '</div>';
                    document.getElementById("compareContainer").innerHTML = html;
                    document.getElementById("compareContainer").classList.remove("hidden");
                } catch (error) {
                    showToast("Hata: " + error);
                } finally {
                    document.getElementById("loading").classList.add("hidden");
                }
            }

            async function sendFeedback(vote) {
                try {
                    await fetch('/feedback', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ text: lastText, predicted_decision: lastDecision, user_feedback: vote })
                    });
                    showToast("Geri bildirim islendi!");
                } catch (e) {
                    showToast("Geri bildirim gonderilemedi.");
                }
            }
        </script>
    </body>
    </html>
    """