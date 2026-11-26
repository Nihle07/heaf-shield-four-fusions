"""
HEAF Shield - Mimari Diyagram Üretici (generate_architecture_diagrams.py)
Yazılım mimarisi belgesine eklenecek yüksek çözünürlüklü diyagramları üretir.
1. Genel Sistem Mimarisi (genel_mimari_diyagrami.png)
2. Eğitim Veri Akışı ve Veri Mühendisliği Boru Hattı (egitim_veri_akisi_diyagrami.png)
3. Mesaj Analizi Sıralama Diyagramı (mesaj_analizi_siralama_diyagrami.png)
"""

import os
import sys

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, ArrowStyle

os.makedirs("belgeler/diyagramlar", exist_ok=True)

# Ortak Stil Ayarları
plt.rcParams['font.sans-serif'] = 'DejaVu Sans'
plt.rcParams['font.family'] = 'sans-serif'

# ==============================================================================
# DİYAGRAM 1: GENEL SİSTEM MİMARİSİ
# ==============================================================================
def create_general_architecture_diagram():
    fig, ax = plt.subplots(figsize=(14, 10), dpi=300)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis('off')
    
    # Arka plan
    fig.patch.set_facecolor('#F8FAFC')
    ax.set_facecolor('#F8FAFC')
    
    # Başlık
    ax.text(50, 96, "HEAF SHIELD — GENEL YAZILIM MİMARİSİ", 
            fontsize=18, fontweight='bold', ha='center', va='center', color='#0F172A')
    ax.text(50, 93, "Katmanlı Güvenlik, Hibrit Çıkarım ve Çoklu Karar Füzyonu Bileşenleri", 
            fontsize=11, fontstyle='italic', ha='center', va='center', color='#475569')

    # Fonksiyon: Şık Kutu Çizimi
    def draw_box(x, y, w, h, bg_color, border_color, title, subtitle=None, badge=None):
        box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.8,rounding_size=1.5",
                             facecolor=bg_color, edgecolor=border_color, linewidth=1.5, zorder=2)
        ax.add_patch(box)
        if badge:
            badge_box = FancyBboxPatch((x + 2, y + h - 4), len(badge)*2.2 + 4, 3.2, 
                                       boxstyle="round,pad=0.2,rounding_size=0.8",
                                       facecolor=border_color, edgecolor='none', zorder=3)
            ax.add_patch(badge_box)
            ax.text(x + 2 + (len(badge)*2.2 + 4)/2, y + h - 2.4, badge, 
                    fontsize=7, fontweight='bold', ha='center', va='center', color='#FFFFFF', zorder=4)
            ax.text(x + w/2, y + h - 5.5, title, fontsize=11, fontweight='bold', ha='center', va='center', color='#0F172A', zorder=3)
        else:
            ax.text(x + w/2, y + h - 3.5, title, fontsize=11, fontweight='bold', ha='center', va='center', color='#0F172A', zorder=3)
        
        if subtitle:
            ax.text(x + w/2, y + (h/2) - 1.5, subtitle, fontsize=8.5, ha='center', va='center', color='#334155', zorder=3)

    # 1. KULLANICI ARAYÜZÜ (İstemci Katmanı)
    draw_box(5, 76, 26, 13, '#EEF2FF', '#6366F1', "Web Panosu (Frontend)", 
             "• Tekil & Karşılaştırmalı Analiz\n• Canlı Füzyon Seçimi Butonları\n• Geri Bildirim (/feedback) Arayüzü\n• HTML5 + Vanilla JS + Inter Font", "İSTEMCİ")

    # 2. FASTAPI & ASGI SUNUCU (Orkestrasyon)
    draw_box(37, 76, 26, 13, '#F0FDFA', '#0D9488', "FastAPI & Uvicorn (REST API)", 
             "• /predict & /predict/compare\n• /fusion/select & /feedback\n• Pydantic DTO Doğrulama\n• Asenkron Pipeline Orkestrasyonu", "API & ASGI")

    # 3. VERİ VE KURAL AMBARI
    draw_box(69, 76, 26, 13, '#FEF3C7', '#D97706', "Veri & Yapılandırma Deposu", 
             "• rules.json (7 Kategori / 298 Kural)\n• saved_bertturk_phishing_model/\n• data/processed/ (train_robust vb.)\n• Otomatik Geri Bildirim Güncellemesi", "DEPOLAMA")

    # 4. KATMAN 1: HIZLI KAPI
    draw_box(5, 48, 42, 19, '#FEE2E2', '#EF4444', "KATMAN 1: Heuristik İlk Kapı (Gatekeeper)", 
             "• normalize_tr() Türkçe Karakter Normalizasyonu\n• 7 Yüksek Risk İmzası (URL, Otorite, Şifre, Aile, Ödül, Şantaj)\n• 1 Yanlış Alarm Koruma Kalkanı (Resmi Banka Bildirimi)\n• Gecikme: < 0.5 ms | Karar: DOLANDIRICILIK_HIZLI_KAPI (Erken Çıkış)", "KATMAN 1 (<0.5 ms)")

    # 5. KATMAN 2.1: BERTurk
    draw_box(53, 48, 42, 19, '#E0E7FF', '#4338CA', "KATMAN 2.1: BERTurk Dil Modeli Çıkarımı", 
             "• Model: dbmdz/bert-base-turkish-cased (110M Parametre)\n• BertTokenizer (max_length: 256, [CLS], [SEP])\n• Softmax(Logits) -> p_bert Ham Dolandırıcılık İhtimali\n• GPU / CPU PyTorch Çıkarım Motoru (Eval Modu)", "KATMAN 2.1 (SEMANTİK)")

    # 6. KATMAN 2.2: XAI MANİPÜLASYON ANALİZÖRÜ
    draw_box(5, 20, 42, 19, '#FEF9C3', '#CA8A04', "KATMAN 2.2: XAI Manipülasyon Analizörü", 
             "• Cialdini İkna Prensipleri (5 Boyut):\n  F_urgency, F_authority, F_fear, F_action, F_url\n• Dinamik Ağırlık Dağıtımı (URL'li vs Linksiz Modlar)\n• Akıllı Masum Bağlam Azaltması (False-Positive Shield)\n• S_xai Manipülasyon Skoru ve Taktik Bayrakları Çıktısı", "KATMAN 2.2 (AÇIKLANABİLİR)")

    # 7. KATMAN 2.3: ÇOKLU FÜZYON MOTORU
    draw_box(53, 20, 42, 19, '#F3E8FF', '#7E22CE', "KATMAN 2.3: Çoklu Karar Füzyon Motoru", 
             "• 1. Attention-Gated Dynamic Late Fusion (Context-Aware)\n• 2. Dempster-Shafer Kanıt Teorisi (DST - Çatışma & Belirsizlik)\n• 3. Mamdani Bulanık Mantık & Sugeno Durulama (Fuzzy Logic)\n• 4. Bayesian Fusion (Referans Bayes Güncellemesi)\n• Nihai Karar: DOLANDIRICILIK_URL / SOSYAL_MUHENDİSLİK / ŞÜPHELİ / GÜVENLİ", "KATMAN 2.3 (FÜZYON)")

    # Çıktı / İstemciye Dönüş
    draw_box(30, 3, 40, 10, '#ECFDF5', '#059669', "Nihai Karar & Arayüz Raporu", 
             "JSON Yanıtı: Risk Skoru, Karar, Güven Aralığı, Belirsizlik,\nÇatışma Oranı ve Tetiklenen İkna Taktikleri Dökümü", "NİHAİ ÇIKTI")

    # Bağlantı Okları
    arrow_props = dict(arrowstyle="-|>", color="#475569", lw=1.8, mutation_scale=15)
    dash_arrow_props = dict(arrowstyle="-|>", color="#EF4444", lw=2, linestyle='dashed', mutation_scale=15)
    green_arrow_props = dict(arrowstyle="-|>", color="#059669", lw=2, mutation_scale=15)

    # UI -> FastAPI
    ax.annotate("", xy=(37, 82.5), xytext=(31, 82.5), arrowprops=arrow_props)
    # FastAPI -> rules.json
    ax.annotate("", xy=(69, 82.5), xytext=(63, 82.5), arrowprops=arrow_props)
    # FastAPI -> Katman 1
    ax.annotate("", xy=(26, 67), xytext=(45, 76), arrowprops=arrow_props)
    
    # Katman 1 -> ERKEN ÇIKIŞ (UI / Çıktı)
    ax.annotate("", xy=(30, 8), xytext=(10, 48), arrowprops=dash_arrow_props)
    ax.text(12, 33, "⚡ ERKEN ENGELLEME\n(İmza Eşleşti, Model Bypass)", 
            fontsize=8, fontweight='bold', color='#DC2626', bbox=dict(boxstyle='round,pad=0.3', facecolor='#FEE2E2', edgecolor='#EF4444'))

    # Katman 1 -> Katman 2 (Temiz Geçiş)
    ax.annotate("", xy=(53, 58), xytext=(47, 58), arrowprops=green_arrow_props)
    ax.text(47, 61, "✓ Temiz Geçiş", fontsize=8, fontweight='bold', color='#059669', ha='center')

    # Katman 1 -> Katman 2.2 (XAI)
    ax.annotate("", xy=(26, 39), xytext=(26, 48), arrowprops=arrow_props)

    # Katman 2.1 & Katman 2.2 -> Katman 2.3 Füzyon
    ax.annotate("", xy=(70, 39), xytext=(70, 48), arrowprops=arrow_props)
    ax.annotate("", xy=(53, 29), xytext=(47, 29), arrowprops=arrow_props)

    # Katman 2.3 -> Nihai Çıktı
    ax.annotate("", xy=(53, 13), xytext=(65, 20), arrowprops=green_arrow_props)
    # Nihai Çıktı -> UI'ya yanıt
    ax.annotate("", xy=(15, 76), xytext=(30, 10), arrowprops=dict(arrowstyle="-|>", color="#6366F1", lw=1.5, linestyle="dotted", mutation_scale=12))

    plt.tight_layout()
    output_path = "belgeler/diyagramlar/genel_mimari_diyagrami.png"
    plt.savefig(output_path, dpi=300, facecolor=fig.get_facecolor(), edgecolor='none')
    plt.close()
    print(f"✓ Genel mimari diyagramı oluşturuldu: {output_path}")

# ==============================================================================
# DİYAGRAM 2: EĞİTİM VERİ AKIŞI VE VERİ MÜHENDİSLİĞİ HATTI
# ==============================================================================
def create_training_pipeline_diagram():
    fig, ax = plt.subplots(figsize=(14, 9), dpi=300)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis('off')
    
    fig.patch.set_facecolor('#F8FAFC')
    ax.set_facecolor('#F8FAFC')

    ax.text(50, 96, "HEAF SHIELD — VERİ MÜHENDİSLİĞİ VE MODEL EĞİTİM BORU HATTI", 
            fontsize=17, fontweight='bold', ha='center', va='center', color='#0F172A')
    ax.text(50, 93, "Ham Veri Doğrulama, MinHash LSH Tekilleştirme, train_robust Tasarımı ve İnce Ayar", 
            fontsize=10.5, fontstyle='italic', ha='center', va='center', color='#475569')

    def draw_step_box(x, y, w, h, bg_color, border_color, step_no, title, items):
        box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.6,rounding_size=1.2",
                             facecolor=bg_color, edgecolor=border_color, linewidth=1.5, zorder=2)
        ax.add_patch(box)
        badge = FancyBboxPatch((x + 1.5, y + h - 3.5), 10, 2.8, boxstyle="round,pad=0.2,rounding_size=0.6",
                               facecolor=border_color, edgecolor='none', zorder=3)
        ax.add_patch(badge)
        ax.text(x + 6.5, y + h - 2.1, f"ADIM {step_no}", fontsize=7.5, fontweight='bold', ha='center', va='center', color='#FFFFFF', zorder=4)
        ax.text(x + 13 + (w - 13)/2, y + h - 2.2, title, fontsize=9.5, fontweight='bold', ha='center', va='center', color='#0F172A', zorder=3)
        
        y_text = y + h - 6
        for item in items:
            ax.text(x + 2, y_text, item, fontsize=7.5, ha='left', va='center', color='#334155', zorder=3)
            y_text -= 2.6

    # ADIM 1: Ham Veri Toplama ve Denetim
    draw_step_box(4, 58, 28, 30, '#EEF2FF', '#4F46E5', "1", "Ham Veri & Doğrulama", [
        "• tr_phishing.csv (11.082 Satır)",
        "• tr_legitimate.csv (7.223 Satır)",
        "• smishing_imc25.csv (33.869 Satır)",
        "• SHA-256 Kriptografik Özetler",
        "• 'data_audit.json' Sağlama Kütüğü",
        "• Toplam: 52.174 Ham Kayıt"
    ])

    # ADIM 2: MinHash LSH & Sızıntısız Gruplama
    draw_step_box(36, 58, 28, 30, '#F0FDFA', '#0D9488', "2", "MinHash LSH & Ayrıştırma", [
        "• Metin Normalizasyonu & 3-Shingle",
        "• 32 MinHash İmzası & 8 Bant LSH",
        "• Jaccard >= 0.85 Benzerlik Eşiği",
        "• Bağlı Bileşenler (Connected Comp.)",
        "• 18.305 E-posta -> 18.294 Grup",
        "• Karantina: quarantine.csv (Bozuk Satırlar)"
    ])

    # ADIM 3: Stratified Group K-Fold
    draw_step_box(68, 58, 28, 30, '#FEF3C7', '#D97706', "3", "Sızıntısız Veri Bölmesi", [
        "• StratifiedGroupKFold (k=5)",
        "• Şablonlar asla eğitime & teste dağılmaz",
        "• Eğitim Kümesi (%60): 10.983 e-posta",
        "• Doğrulama Kümesi (%20): 3.661 e-posta",
        "• Test Kümesi (%20): 3.661 e-posta",
        "• Sentetik Sızıntı Sıfırlandı"
    ])

    # ADIM 4: build_datasets.py & train_robust.csv
    draw_step_box(4, 15, 42, 35, '#FEE2E2', '#DC2626', "4", "train_robust.csv Tasarımı (build_datasets.py)", [
        "• Kestirme Öğrenme (Shortcut Learning) Engelleme:",
        "  - Saf Model: 'URL Varsa = 1, URL Yoksa = 0' ezberine saplanır",
        "• %40 URL'siz E-posta Harmanlama:",
        "  - train_without_url.csv ile maskelenmiş bağlamsal metinler",
        "• 200 Adet Sentetik Linksiz Tehdit Zenginleştirmesi:",
        "  - Savcılık, terör, FETÖ, icra, tazyik hapsi, anne-baba telefon tuzağı",
        "• 200 Adet Sentetik Linksiz Masum Kontrol Grubu:",
        "  - Maaş, asgari borç, randevu, yemek siparişi, veli toplantısı",
        "• Çıktı: data/processed/train_robust.csv & benchmark_golden.csv"
    ])

    # ADIM 5: train_model.py İnce Ayar
    draw_step_box(54, 15, 42, 35, '#F3E8FF', '#7E22CE', "5", "BERTurk İnce Ayar Hattı (train_model.py)", [
        "• Temel Model: dbmdz/bert-base-turkish-cased",
        "• Tokenizer: BertTokenizer (Truncation=True, max_length=128/256)",
        "• Omurga Dondurma (Freeze Backbone):",
        "  - Katman 0-9 dondurulur, sadece üst başlık katmanları eğitilir (CPU için)",
        "• Eğitim Parametreleri: AdamW, lr=2e-5, warmup=0.1, weight_decay=0.01",
        "• CPU Hızlı Mod (--fast): 800 eğitim, 400 val örneği, 1 epoch (76.9 sn)",
        "• Model Çıktısı: saved_bertturk_phishing_model/ (safetensors & config)",
        "• Colab T4 GPU Notebook: train_on_colab.ipynb (Tam Ölçekli 3 Epoch)"
    ])

    # Oklar
    arrow_props = dict(arrowstyle="-|>", color="#334155", lw=2, mutation_scale=15)
    ax.annotate("", xy=(36, 73), xytext=(32, 73), arrowprops=arrow_props)
    ax.annotate("", xy=(68, 73), xytext=(64, 73), arrowprops=arrow_props)
    
    # Adım 3 -> Adım 4
    ax.annotate("", xy=(25, 50), xytext=(82, 58), arrowprops=dict(arrowstyle="-|>", color="#4F46E5", lw=2, connectionstyle="arc3,rad=-0.3", mutation_scale=15))
    # Adım 4 -> Adım 5
    ax.annotate("", xy=(54, 32), xytext=(46, 32), arrowprops=arrow_props)

    plt.tight_layout()
    output_path = "belgeler/diyagramlar/egitim_veri_akisi_diyagrami.png"
    plt.savefig(output_path, dpi=300, facecolor=fig.get_facecolor(), edgecolor='none')
    plt.close()
    print(f"✓ Eğitim veri akışı diyagramı oluşturuldu: {output_path}")

# ==============================================================================
# DİYAGRAM 3: BİR MESAJIN ANALİZ EDİLMESİNİ GÖSTEREN SIRALAMA DİYAGRAMI (SEQUENCE)
# ==============================================================================
def create_sequence_diagram():
    fig, ax = plt.subplots(figsize=(15, 11), dpi=300)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis('off')
    
    fig.patch.set_facecolor('#F8FAFC')
    ax.set_facecolor('#F8FAFC')

    ax.text(50, 97, "HEAF SHIELD — UÇTAN UCA MESAJ ANALİZİ SIRALAMA DİYAGRAMI", 
            fontsize=17, fontweight='bold', ha='center', va='center', color='#0F172A')
    ax.text(50, 94, "Kullanıcı İstek Akışı, Hızlı Kapı Erken Çıkışı ve Katman 2 Hibrit Füzyon Çıkarımı", 
            fontsize=10.5, fontstyle='italic', ha='center', va='center', color='#475569')

    # Aktörler (Lifelines)
    actors = [
        {"id": "user", "name": "Kullanıcı / Arayüz\n(Browser Dashboard)", "x": 10, "color": "#6366F1"},
        {"id": "api", "name": "FastAPI Router\n(/predict)", "x": 28, "color": "#0D9488"},
        {"id": "l1", "name": "Katman 1 Gatekeeper\n(check_layer1_fast_path)", "x": 48, "color": "#EF4444"},
        {"id": "bert", "name": "Katman 2.1 BERTurk\n(Transformer Model)", "x": 68, "color": "#4338CA"},
        {"id": "xai", "name": "Katman 2.2 XAI & Kurallar\n(extract_rule_features)", "x": 84, "color": "#D97706"},
        {"id": "fusion", "name": "Katman 2.3 Füzyon\n(Attention/DST/Fuzzy/Bayes)", "x": 96, "color": "#7E22CE"}
    ]

    for a in actors:
        # Aktör Başlığı
        box = FancyBboxPatch((a["x"] - 5.5, 84), 11, 7, boxstyle="round,pad=0.3,rounding_size=0.8",
                             facecolor=a["color"], edgecolor='none', zorder=3)
        ax.add_patch(box)
        ax.text(a["x"], 87.5, a["name"], fontsize=7.5, fontweight='bold', ha='center', va='center', color='#FFFFFF', zorder=4)
        
        # Yaşam Hattı (Lifeline)
        ax.plot([a["x"], a["x"]], [10, 84], color='#94A3B8', linestyle='--', lw=1.2, zorder=1)

    # Mesaj Çizim Yardımcısı
    def draw_msg(y, x_from, x_to, text, color="#0F172A", is_dashed=False, is_response=False):
        style = "-|>" if not is_response else "-|>"
        ls = "--" if is_dashed or is_response else "-"
        ax.annotate("", xy=(x_to, y), xytext=(x_from, y),
                    arrowprops=dict(arrowstyle=style, color=color, lw=1.4, linestyle=ls, mutation_scale=12), zorder=3)
        x_mid = (x_from + x_to) / 2
        va_pos = 'bottom' if not is_response else 'top'
        ax.text(x_mid, y + 0.8, text, fontsize=7.5, fontweight='bold', ha='center', va=va_pos, color=color,
                bbox=dict(boxstyle='round,pad=0.2', facecolor='#FFFFFF', edgecolor='none', alpha=0.85), zorder=4)

    # 1. İstek Gönderimi
    draw_msg(80, 10, 28, "1. POST /predict {text: '...'}")

    # 2. Katman 1 Çağrısı
    draw_msg(76, 28, 48, "2. check_layer1_fast_path(text, rules)")

    # 3. Katman 1 İçi Normalizasyon ve Regex İmzası
    ax.text(48, 72, "[normalize_tr() & 7 Tehdit İmzası Kontrolü]", fontsize=7, fontstyle='italic', ha='center', color='#DC2626',
            bbox=dict(boxstyle='square,pad=0.2', facecolor='#FEE2E2', edgecolor='#EF4444', lw=0.8))

    # ================== SENARYO 1: ERKEN ÇIKIŞ (ALT KUTUSU) ==================
    alt1_box = FancyBboxPatch((5, 53), 48, 16, boxstyle="round,pad=0.4,rounding_size=0.8",
                              facecolor='#FEF2F2', edgecolor='#EF4444', lw=1.2, linestyle=':')
    ax.add_patch(alt1_box)
    ax.text(7, 67, "ALT-1: ERKEN ÇIKIŞ (HIZLI KAPI İMZA EŞLEŞTİ - < 0.5 ms)", fontsize=7.5, fontweight='bold', color='#DC2626')

    draw_msg(63, 48, 28, "3a. {is_blocked: True, signature: 'IMZA_B_...', decision: 'DOLANDIRICILIK_HIZLI_KAPI'}", color="#DC2626", is_response=True)
    draw_msg(57, 28, 10, "4a. JSON Yanıtı: Fast-Path Erken Engelleme (BERTurk Bypass Edildi)", color="#DC2626", is_response=True)

    # ================== SENARYO 2: TEMİZ GEÇİŞ & KATMAN 2 HİBRİT ÇIKARIM ==================
    alt2_box = FancyBboxPatch((5, 12), 93, 38, boxstyle="round,pad=0.4,rounding_size=0.8",
                              facecolor='#F0FDF4', edgecolor='#16A34A', lw=1.2, linestyle=':')
    ax.add_patch(alt2_box)
    ax.text(7, 48, "ALT-2: TEMİZ GEÇİŞ -> KATMAN 2 HİBRİT ÇIKARIM MOTORU", fontsize=7.5, fontweight='bold', color='#16A34A')

    draw_msg(45, 48, 28, "3b. {is_blocked: False, signature: 'TEMIZ_GECIS'}", color="#16A34A", is_response=True)

    # 2.1 BERTurk Tokenize ve İnference
    draw_msg(41, 28, 68, "4b. tokenizer(text) + model(**inputs) -> Logits Softmax", color="#4338CA")
    draw_msg(36, 68, 28, "5b. p_bert Olasılığı (%94.2)", color="#4338CA", is_response=True)

    # 2.2 XAI Manipülasyon Analizörü
    draw_msg(32, 28, 84, "6b. extract_rule_based_features(text)", color="#D97706")
    draw_msg(28, 84, 28, "7b. rule_score, urls, tactics, features", color="#D97706", is_response=True)

    # 2.3 Füzyon
    draw_msg(24, 28, 96, "8b. ACTIVE_FUSION(p_bert, rule_score, features)", color="#7E22CE")
    draw_msg(19, 96, 28, "9b. fusion_result (Skor, Karar, Detaylar)", color="#7E22CE", is_response=True)

    # Final Yanıt
    draw_msg(15, 28, 10, "10b. 200 OK JSON (Nihai Füzyon Kararı & SOC Raporu)", color="#16A34A", is_response=True)

    plt.tight_layout()
    output_path = "belgeler/diyagramlar/mesaj_analizi_siralama_diyagrami.png"
    plt.savefig(output_path, dpi=300, facecolor=fig.get_facecolor(), edgecolor='none')
    plt.close()
    print(f"✓ Sıralama diyagramı oluşturuldu: {output_path}")

if __name__ == "__main__":
    create_general_architecture_diagram()
    create_training_pipeline_diagram()
    create_sequence_diagram()
    print("\n✓ Tüm mimari diyagramlar başarıyla üretildi!")
