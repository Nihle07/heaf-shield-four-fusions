"""
HEAF Shield - 4 Füzyon Metrikleri → DOCX Oluşturucu
JSON'dan okuyup belgeler/ içine güzel bir Word belgesi oluşturur.
"""
import json
from docx import Document
from docx.shared import Pt, RGBColor, Cm, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

JSON_PATH  = r"c:\Users\nihle\1.yazem\hack\dolandırılmasak\scratch\fusion4_metrics.json"
OUTPUT_PATH= r"c:\Users\nihle\1.yazem\hack\dolandırılmasak\belgeler\HEAF_Shield_Fuzyon_Metrikleri.docx"

FUSION_LABELS = {
    "attention_gate":  "Attention-Gate (Dinamik)",
    "dempster_shafer": "Dempster-Shafer (DST)",
    "fuzzy_logic":     "Fuzzy Logic (Bulanık)",
    "bayesian":        "Bayesian Füzyon",
}
FUSION_METHODS = ["attention_gate", "dempster_shafer", "fuzzy_logic", "bayesian"]

NAVY   = RGBColor(0x1A, 0x25, 0x4E)   # koyu lacivert
BLUE   = RGBColor(0x2E, 0x5E, 0xA8)   # başlık mavisi
WHITE  = RGBColor(0xFF, 0xFF, 0xFF)
LGRAY  = RGBColor(0xF0, 0xF4, 0xFA)
GREEN  = RGBColor(0x1A, 0x7A, 0x3C)
RED    = RGBColor(0xC0, 0x39, 0x2B)

def set_cell_bg(cell, hex_color):
    tc   = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd  = OxmlElement('w:shd')
    shd.set(qn('w:val'),   'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'),  hex_color)
    tcPr.append(shd)

def set_cell_borders(table):
    tbl   = table._tbl
    tblPr = tbl.tblPr if tbl.tblPr is not None else OxmlElement('w:tblPr')
    brd   = OxmlElement('w:tblBorders')
    for side in ('top','left','bottom','right','insideH','insideV'):
        b = OxmlElement(f'w:{side}')
        b.set(qn('w:val'), 'single')
        b.set(qn('w:sz'), '4')
        b.set(qn('w:color'), '2E5EA8')
        brd.append(b)
    tblPr.append(brd)

def add_heading(doc, text, level=1):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = p.add_run(text)
    run.bold = True
    if level == 1:
        run.font.size = Pt(16)
        run.font.color.rgb = NAVY
    else:
        run.font.size = Pt(13)
        run.font.color.rgb = BLUE
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after  = Pt(4)
    return p

def pct(val):
    return f"%{val*100:.2f}"

def build_docx(data):
    doc = Document()

    # Sayfa kenar boşlukları
    for section in doc.sections:
        section.top_margin    = Cm(2.0)
        section.bottom_margin = Cm(2.0)
        section.left_margin   = Cm(2.2)
        section.right_margin  = Cm(2.2)

    # ── KAPAK ──────────────────────────────────────────────
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = title.add_run("HEAF Shield")
    r.bold = True; r.font.size = Pt(26); r.font.color.rgb = NAVY

    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r2 = sub.add_run("2.3 Karar Füzyon Yöntemleri — Model Performans Metrikleri Raporu")
    r2.font.size = Pt(13); r2.font.color.rgb = BLUE

    doc.add_paragraph()

    # Metrik tanımları
    add_heading(doc, "1. Metrik Tanımları", level=1)
    metriks = [
        ("Accuracy (Doğruluk)",
         "Tüm mesajların yüzde kaçı doğru sınıflandırıldı?",
         "(TP + TN) / (TP + FP + TN + FN)"),
        ("Precision (Kesinlik)",
         "Dolandırıcılık diye işaretlenen mesajların yüzde kaçı gerçekten dolandırıcılık?",
         "TP / (TP + FP)"),
        ("Recall (Duyarlılık)",
         "Gerçek dolandırıcılık mesajlarının yüzde kaçı yakalandı?",
         "TP / (TP + FN)"),
        ("F1-Score",
         "Precision ve recall arasındaki denge.",
         "2 × (Precision × Recall) / (Precision + Recall)"),
        ("Specificity (Özgüllük)",
         "Meşru mesajların yüzde kaçı doğru tanındı?",
         "TN / (TN + FP)"),
        ("False Positive Rate (FPR)",
         "Meşru mesajların yüzde kaçına yanlış alarm verildi?",
         "FP / (FP + TN)"),
        ("PR-AUC",
         "Karar eşiği değiştikçe precision ve recall birlikte ne kadar iyi? Sınıf dengesizliğinde özellikle faydalıdır.",
         "∫ Precision d(Recall)"),
        ("Confusion Matrix",
         "TP: Yakalanan dolandırıcılık | FP: Yanlış alarm | TN: Doğru tanınan meşru mesaj | FN: Kaçırılan dolandırıcılık",
         "—"),
    ]

    tbl = doc.add_table(rows=1, cols=3)
    tbl.style = 'Table Grid'
    set_cell_borders(tbl)
    hrow = tbl.rows[0].cells
    for i, h in enumerate(["Metrik", "Neyi Ölçer?", "Formül"]):
        hrow[i].text = h
        set_cell_bg(hrow[i], "1A254E")
        for par in hrow[i].paragraphs:
            par.runs[0].bold = True
            par.runs[0].font.color.rgb = WHITE
            par.runs[0].font.size = Pt(10)

    for i, (name, desc, form) in enumerate(metriks):
        row = tbl.add_row().cells
        row[0].text = name
        row[1].text = desc
        row[2].text = form
        bg = "F0F4FA" if i%2==0 else "FFFFFF"
        for c in row:
            set_cell_bg(c, bg)
            for par in c.paragraphs:
                for run in par.runs:
                    run.font.size = Pt(9)
    tbl.columns[0].width = Inches(1.8)
    tbl.columns[1].width = Inches(3.2)
    tbl.columns[2].width = Inches(2.2)

    doc.add_paragraph()

    # ── HER TEST KÜMESİ ────────────────────────────────────
    for ds_idx, ds in enumerate(data, 1):
        ds_name = ds["name"]
        total   = ds["total"]
        pos     = ds["pos"]
        neg     = ds["neg"]
        results = ds["results"]

        add_heading(doc, f"{ds_idx+1}. {ds_name}", level=1)

        info = doc.add_paragraph()
        r = info.add_run(f"Toplam Örnek: {total}   |   "
                         f"Gerçek Tehdit (Pos): {pos}   |   "
                         f"Gerçek Güvenli (Neg): {neg}")
        r.font.size = Pt(10); r.font.color.rgb = BLUE; r.italic = True
        info.paragraph_format.space_after = Pt(6)

        # ── Confusion Matrix tablosu ──
        add_heading(doc, "Confusion Matrix (Karışıklık Matrisi)", level=2)
        cm_tbl = doc.add_table(rows=1, cols=5)
        cm_tbl.style = 'Table Grid'
        set_cell_borders(cm_tbl)
        hcells = cm_tbl.rows[0].cells
        for i, h in enumerate(["Yöntem", "TP ✔ Yakalanan", "FP ✘ Yanlış Alarm",
                                "TN ✔ Doğru Meşru", "FN ✘ Kaçan"]):
            hcells[i].text = h
            set_cell_bg(hcells[i], "2E5EA8")
            for par in hcells[i].paragraphs:
                par.runs[0].bold = True
                par.runs[0].font.color.rgb = WHITE
                par.runs[0].font.size = Pt(9.5)

        for ri, m in enumerate(FUSION_METHODS):
            c  = results[m]
            rw = cm_tbl.add_row().cells
            rw[0].text = FUSION_LABELS[m]
            rw[1].text = str(c["TP"])
            rw[2].text = str(c["FP"])
            rw[3].text = str(c["TN"])
            rw[4].text = str(c["FN"])
            bg = "F0F4FA" if ri%2==0 else "FFFFFF"
            for cell in rw:
                set_cell_bg(cell, bg)
                for par in cell.paragraphs:
                    for run in par.runs:
                        run.font.size = Pt(10)
        cm_tbl.columns[0].width = Inches(2.0)
        for ci in range(1,5):
            cm_tbl.columns[ci].width = Inches(1.1)
        doc.add_paragraph()

        # ── Performans Metrikleri tablosu ──
        add_heading(doc, "Performans Metrikleri", level=2)
        pm_tbl = doc.add_table(rows=1, cols=8)
        pm_tbl.style = 'Table Grid'
        set_cell_borders(pm_tbl)
        ph = pm_tbl.rows[0].cells
        for i, h in enumerate(["Yöntem", "Accuracy", "Precision", "Recall",
                                "F1-Score", "Specificity", "FPR", "PR-AUC"]):
            ph[i].text = h
            set_cell_bg(ph[i], "1A254E")
            for par in ph[i].paragraphs:
                par.runs[0].bold = True
                par.runs[0].font.color.rgb = WHITE
                par.runs[0].font.size = Pt(9)

        # En iyi F1 bul
        best_f1_m = max(FUSION_METHODS, key=lambda m: results[m]["f1"])

        for ri, m in enumerate(FUSION_METHODS):
            mt = results[m]
            rw = pm_tbl.add_row().cells
            rw[0].text = FUSION_LABELS[m]
            rw[1].text = pct(mt["accuracy"])
            rw[2].text = pct(mt["precision"])
            rw[3].text = pct(mt["recall"])
            rw[4].text = pct(mt["f1"])
            rw[5].text = pct(mt["specificity"])
            rw[6].text = pct(mt["fpr"])
            rw[7].text = f"{mt['pr_auc']:.4f}"
            bg = "EAF4EE" if m == best_f1_m else ("F0F4FA" if ri%2==0 else "FFFFFF")
            for ci, cell in enumerate(rw):
                set_cell_bg(cell, bg)
                for par in cell.paragraphs:
                    for run in par.runs:
                        run.font.size = Pt(9)
                        if m == best_f1_m:
                            run.font.color.rgb = GREEN
                            run.bold = True
        pm_tbl.columns[0].width = Inches(2.0)
        for ci in range(1,8):
            pm_tbl.columns[ci].width = Inches(0.75)

        note = doc.add_paragraph()
        r = note.add_run(f"★ Yeşil satır = Bu test kümesinde en yüksek F1-Score değerine sahip yöntem: "
                         f"{FUSION_LABELS[best_f1_m]} ({pct(results[best_f1_m]['f1'])})")
        r.font.size = Pt(9); r.italic = True; r.font.color.rgb = GREEN
        note.paragraph_format.space_before = Pt(2)
        note.paragraph_format.space_after  = Pt(10)

    # ── GENEL KARŞILAŞTIRMA ────────────────────────────────
    add_heading(doc, "Genel Karşılaştırma — 3 Test Kümesi Ortalaması", level=1)

    avg_tbl = doc.add_table(rows=1, cols=8)
    avg_tbl.style = 'Table Grid'
    set_cell_borders(avg_tbl)
    ah = avg_tbl.rows[0].cells
    for i, h in enumerate(["Yöntem", "Accuracy", "Precision", "Recall",
                            "F1-Score", "Specificity", "FPR", "PR-AUC"]):
        ah[i].text = h
        set_cell_bg(ah[i], "1A254E")
        for par in ah[i].paragraphs:
            par.runs[0].bold = True
            par.runs[0].font.color.rgb = WHITE
            par.runs[0].font.size = Pt(9)

    metric_keys = ["accuracy","precision","recall","f1","specificity","fpr","pr_auc"]
    for ri, m in enumerate(FUSION_METHODS):
        avgs = {k: sum(ds["results"][m][k] for ds in data)/len(data) for k in metric_keys}
        rw = avg_tbl.add_row().cells
        rw[0].text = FUSION_LABELS[m]
        rw[1].text = pct(avgs["accuracy"])
        rw[2].text = pct(avgs["precision"])
        rw[3].text = pct(avgs["recall"])
        rw[4].text = pct(avgs["f1"])
        rw[5].text = pct(avgs["specificity"])
        rw[6].text = pct(avgs["fpr"])
        rw[7].text = f"{avgs['pr_auc']:.4f}"
        bg = "F0F4FA" if ri%2==0 else "FFFFFF"
        for cell in rw:
            set_cell_bg(cell, bg)
            for par in cell.paragraphs:
                for run in par.runs:
                    run.font.size = Pt(9)
    avg_tbl.columns[0].width = Inches(2.0)
    for ci in range(1,8):
        avg_tbl.columns[ci].width = Inches(0.75)

    # Footer notu
    doc.add_paragraph()
    fn = doc.add_paragraph()
    r = fn.add_run(
        "Not: PR-AUC değerleri olasılık skorları yerine tek karar eşiği üzerinden yaklaşık "
        "(Precision × Recall) yöntemiyle hesaplanmıştır. Veri kaynakları: "
        "stress_test_social_engineering.csv, test.csv, test_without_url.csv")
    r.font.size = Pt(8.5); r.italic = True; r.font.color.rgb = RGBColor(0x88,0x88,0x88)

    doc.save(OUTPUT_PATH)
    print(f"\n✓ Belge oluşturuldu: {OUTPUT_PATH}")

if __name__ == "__main__":
    with open(JSON_PATH, encoding="utf-8") as f:
        data = json.load(f)
    build_docx(data)
