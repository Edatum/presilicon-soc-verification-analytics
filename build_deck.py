import json
import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
base_dir = BASE_DIR
chart_dir = os.path.join(base_dir, "charts")
out_pptx = os.path.join(base_dir, "Qualcomm_SoC_PreSilicon_Verification_Analytics_Eduardo_Santos.pptx")

with open(os.path.join(base_dir, "data", "analysis_summary.json"), "r") as f:
    S = json.load(f)

# Fresh 16:9 widescreen presentation (zero external template metadata)
prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
prs.core_properties.author = "Eduardo Santos Flores"
prs.core_properties.title = "Pre-Silicon SoC Verification & Hardware Bug Triage Analytics"
prs.core_properties.subject = "Semiconductor Analytics Portfolio | EdoAnalytics"
prs.core_properties.comments = "Built with real public OpenTitan verification bug data."

blank_layout = prs.slide_layouts[6]

# Strict BI Contraste Gris blue-only palette (matching Project #2)
BG_GRAY = RGBColor(0xE9, 0xED, 0xF0)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
SOFT_BLUE = RGBColor(0xE6, 0xF2, 0xFB)
INSET_BG = RGBColor(0xF4, 0xF7, 0xFA)
BORDER = RGBColor(0xD1, 0xDC, 0xE3)
NAVY = RGBColor(0x0F, 0x29, 0x44)
BLUE = RGBColor(0x00, 0x78, 0xD4)
MID_BLUE = RGBColor(0x00, 0x5A, 0x9E)
CYAN = RGBColor(0x3B, 0xBB, 0xD0)
SLATE = RGBColor(0x4B, 0x60, 0x70)
MUTED = RGBColor(0x7B, 0x8D, 0x9B)
DARK_TXT = RGBColor(0x1E, 0x29, 0x3B)

FONT_SANS = "IBM Plex Sans"
FONT_MONO = "IBM Plex Mono"

def new_slide():
    slide = prs.slides.add_slide(blank_layout)
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = BG_GRAY
    return slide

def add_rect(slide, x, y, w, h, fill_rgb=WHITE, border_rgb=BORDER, border_pt=0.75, rounded=False):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    sh = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill_rgb
    if border_rgb is not None:
        sh.line.color.rgb = border_rgb
        sh.line.width = Pt(border_pt)
    else:
        sh.line.fill.background()
    if rounded:
        try:
            sh.adjustments[0] = 0.04
        except Exception:
            pass
    return sh

def add_textbox(slide, x, y, w, h, text, size=11, bold=False, color=DARK_TXT, font=FONT_SANS, align=PP_ALIGN.LEFT, line_spacing=1.18):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line_spacing
    run = p.add_run()
    run.text = text
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    return tb

def add_bullets(slide, x, y, w, h, items, size=10.0, color=DARK_TXT, space_after=5.5):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    for idx, item in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = 1.15
        if isinstance(item, tuple):
            lead, body = item
            r0 = p.add_run()
            r0.text = "▪  " + lead + " "
            r0.font.name = FONT_SANS
            r0.font.size = Pt(size)
            r0.font.bold = True
            r0.font.color.rgb = NAVY
            r1 = p.add_run()
            r1.text = body
            r1.font.name = FONT_SANS
            r1.font.size = Pt(size)
            r1.font.bold = False
            r1.font.color.rgb = color
        else:
            r0 = p.add_run()
            r0.text = "▪  " + item
            r0.font.name = FONT_SANS
            r0.font.size = Pt(size)
            r0.font.color.rgb = color
    return tb

def add_kpi_card(slide, x, y, w, h, value, label, sublabel, accent_rgb=BLUE):
    add_rect(slide, x, y, w, h, fill_rgb=WHITE, border_rgb=BORDER, border_pt=0.8)
    add_rect(slide, x, y, w, 0.06, fill_rgb=accent_rgb, border_rgb=None)
    add_textbox(slide, x + 0.16, y + 0.15, w - 0.32, 0.45, value, size=24, bold=True, color=NAVY, font=FONT_SANS)
    add_textbox(slide, x + 0.16, y + 0.62, w - 0.32, 0.28, label, size=9.5, bold=True, color=MID_BLUE, font=FONT_SANS)
    add_textbox(slide, x + 0.16, y + 0.89, w - 0.32, 0.36, sublabel, size=8.3, bold=False, color=SLATE, font=FONT_SANS)

def add_header(slide, kicker, title, slide_num, total_slides=9):
    add_rect(slide, 0, 0, 13.333, 0.08, fill_rgb=BLUE, border_rgb=None)
    add_textbox(slide, 0.55, 0.20, 9.5, 0.24, kicker.upper(), size=8.5, bold=True, color=MID_BLUE, font=FONT_MONO)
    add_textbox(slide, 0.55, 0.44, 11.9, 0.48, title, size=19.5, bold=True, color=NAVY, font=FONT_SANS)
    # Subtle footer line + left citation + right EdoAnalytics watermark + slide counter
    add_rect(slide, 0.55, 7.06, 12.23, 0.012, fill_rgb=BORDER, border_rgb=None)
    add_textbox(slide, 0.55, 7.12, 8.6, 0.25, "Eduardo Santos Flores  |  Pre-Silicon SoC Verification & Bug Triage Analytics  |  Source: lowRISC/opentitan", size=7.8, color=SLATE, font=FONT_MONO)
    add_textbox(slide, 9.3, 7.12, 2.35, 0.25, "EdoAnalytics", size=8.2, bold=True, color=MUTED, font=FONT_MONO, align=PP_ALIGN.RIGHT)
    add_textbox(slide, 11.75, 7.12, 1.03, 0.25, f"{slide_num:02d} / {total_slides:02d}", size=8.2, bold=True, color=MID_BLUE, font=FONT_MONO, align=PP_ALIGN.RIGHT)

# ==========================================================
# SLIDE 1: COVER
# ==========================================================
s1 = new_slide()
add_rect(s1, 0, 0, 13.333, 0.14, fill_rgb=NAVY, border_rgb=None)
add_rect(s1, 0, 0.14, 13.333, 0.05, fill_rgb=BLUE, border_rgb=None)

# Left main cover card
add_rect(s1, 0.55, 0.65, 12.23, 4.15, fill_rgb=WHITE, border_rgb=BORDER, border_pt=0.9)
add_rect(s1, 0.55, 0.65, 0.12, 4.15, fill_rgb=BLUE, border_rgb=None)

# Top brand pill
add_rect(s1, 0.95, 1.00, 4.85, 0.36, fill_rgb=SOFT_BLUE, border_rgb=None, rounded=True)
add_textbox(s1, 1.05, 1.05, 4.65, 0.28, "EdoAnalytics  |  Semiconductor Analytics Portfolio", size=9.2, bold=True, color=MID_BLUE, font=FONT_MONO)

add_textbox(s1, 0.95, 1.52, 11.2, 1.25, "Pre-Silicon SoC Verification &\nHardware Bug Triage Analytics", size=33, bold=True, color=NAVY, font=FONT_SANS, line_spacing=1.10)
add_textbox(s1, 0.95, 2.95, 10.8, 0.72, "I analyzed all 628 real hardware and verification bugs from the OpenTitan silicon project to find which subsystems are associated with long closure times and how well snapshot-label triage models rank slow bugs.", size=13.0, bold=False, color=SLATE, font=FONT_SANS, line_spacing=1.28)

add_rect(s1, 0.95, 3.85, 11.4, 0.015, fill_rgb=BORDER, border_rgb=None)
add_textbox(s1, 0.95, 4.02, 5.5, 0.55, "Eduardo Santos Flores\nData Analytics & Silicon Verification Portfolio", size=10.5, bold=True, color=NAVY, font=FONT_SANS)
add_textbox(s1, 6.8, 4.02, 5.55, 0.55, "Dataset: lowRISC/opentitan Type:Bug Census (2019-2026)\nStack: Python, SciPy, scikit-learn, GitHub REST API", size=9.5, bold=False, color=SLATE, font=FONT_MONO, align=PP_ALIGN.RIGHT)

# Bottom 4 KPI cards
add_kpi_card(s1, 0.55, 5.10, 2.90, 1.45, "628", "Verified SoC Bugs", "596 closed and 32 open issues", NAVY)
add_kpi_card(s1, 3.66, 5.10, 2.90, 1.45, "9.96 d", "Closed Median", "KM median 10.99d with 32 open censored", BLUE)
add_kpi_card(s1, 6.77, 5.10, 2.90, 1.45, "1.90x", "DV vs. RTL Gap", "15.79d vs. 8.31d median (p=0.0094)", MID_BLUE)
add_kpi_card(s1, 9.88, 5.10, 2.90, 1.45, "1.49x", "CV Top-20% Lift", "Holdout lift is 0.98 with priority", CYAN)

# Cover footer with subtle EdoAnalytics watermark
add_textbox(s1, 0.55, 7.05, 8.5, 0.25, "Public hardware verification telemetry  |  Zero fabricated data  |  Reproducible Python workflow", size=8.0, color=SLATE, font=FONT_MONO)
add_textbox(s1, 9.5, 7.05, 3.28, 0.25, "EdoAnalytics  |  01 / 09", size=8.5, bold=True, color=MUTED, font=FONT_MONO, align=PP_ALIGN.RIGHT)

# ==========================================================
# SLIDE 2: EXECUTIVE SUMMARY & DECISION CONTEXT
# ==========================================================
s2 = new_slide()
add_header(s2, "01  Executive Summary", "DV bugs stay open longer than RTL bugs, and 32 open bugs raise the KM tail", 2)

# Decision banner
add_rect(s2, 0.55, 1.06, 12.23, 0.72, fill_rgb=SOFT_BLUE, border_rgb=BORDER, border_pt=0.75)
add_rect(s2, 0.55, 1.06, 0.10, 0.72, fill_rgb=NAVY, border_rgb=None)
add_textbox(s2, 0.80, 1.14, 11.8, 0.56, "Core Question for SoC DV Managers  |  Which silicon subsystems are associated with long closure tails, and how do with-priority and without-priority models score when open bugs stay censored?", size=10.8, bold=True, color=NAVY, font=FONT_SANS)

# 4 KPI cards
add_kpi_card(s2, 0.55, 1.96, 2.90, 1.32, "33.56%", "Closed Slow Rate (>30d)", "200 of 596 closed bugs", NAVY)
add_kpi_card(s2, 3.66, 1.96, 2.90, 1.32, "36.4%", "KM Still Open After 30d", "32 open bugs right-censored", BLUE)
add_kpi_card(s2, 6.77, 1.96, 2.90, 1.32, "10.99 d", "KM Median", "Closed median 9.96d; KM P90 463.37d", MID_BLUE)
add_kpi_card(s2, 9.88, 1.96, 2.90, 1.32, "0.6589 / 0.607", "CV AUC With / Without Prio", "Holdout Extra Trees 0.5292 / 0.4944", CYAN)

# Two content cards below
add_rect(s2, 0.55, 3.48, 7.35, 3.38, fill_rgb=WHITE, border_rgb=BORDER)
add_textbox(s2, 0.78, 3.64, 6.9, 0.30, "Key Analytical Findings", size=12, bold=True, color=NAVY)
add_bullets(s2, 0.78, 3.98, 6.9, 2.75, [
    ("Filing volume peaks in 2021-2022.", "OpenTitan logged 410 bugs in those two years, 65.3% of the 8-year census."),
    ("Closed metrics understate the open tail.", "KM median is 10.99 days and KM P90 is 463.37 days. Tooling closed P90 is 838.77 days versus KM P90 1600.96 days."),
    ("Priority labels are associated with speed.", "P0 median is 3.58 days, P2 is 34.27 days, and P3 is 454.99 days. Labels are snapshot values, not guaranteed filing-time values."),
    ("CV lift does not hold out of time.", "With-priority Extra Trees CV AUC is 0.6589. On the 2022-2026 holdout, AUC is 0.5292 and top-20% lift is 0.98."),
], size=9.6, space_after=6)

add_rect(s2, 8.12, 3.48, 4.66, 3.38, fill_rgb=WHITE, border_rgb=BORDER)
add_rect(s2, 8.12, 3.48, 4.66, 0.06, fill_rgb=MID_BLUE, border_rgb=None)
add_textbox(s2, 8.34, 3.64, 4.2, 0.30, "Methodology & Honest Scope", size=12, bold=True, color=NAVY)
add_bullets(s2, 8.34, 3.98, 4.2, 2.75, [
    ("Complete census.", "I pulled all 628 Type:Bug issues from the GitHub API and excluded pull requests."),
    ("Snapshot labels.", "priority, component, IP domain, is_dv, and is_rtl come from 2026-12-27 labels, not guaranteed filing-time labels."),
    ("Leakage scope.", "Preprocessing-leak-free pipeline excludes comments, assignees, updated_at, and state_reason. Snapshot labels still carry triage-time risk, so both model sets are reported."),
    ("Open backlog.", "32 open bugs are right-censored in Kaplan-Meier estimates. 22 were already older than 30 days and 21 older than 1 year."),
], size=9.2, space_after=6)

# ==========================================================
# SLIDE 3: VOLUME & COMPONENT BOTTLENECKS (CHART 1)
# ==========================================================
s3 = new_slide()
add_header(s3, "02  Defect Volume & Subsystems", "Bug filings peak in 2021-2022; DV and Tooling slow rates sit above the closed average", 3)

add_rect(s3, 0.55, 1.04, 12.23, 4.52, fill_rgb=WHITE, border_rgb=BORDER)
s3.shapes.add_picture(os.path.join(chart_dir, "chart1_volume_and_components.png"), Inches(0.70), Inches(1.12), width=Inches(11.92))

# Two bottom insight cards
add_rect(s3, 0.55, 5.70, 5.98, 1.22, fill_rgb=WHITE, border_rgb=BORDER)
add_rect(s3, 0.55, 5.70, 0.08, 1.22, fill_rgb=BLUE, border_rgb=None)
add_textbox(s3, 0.76, 5.78, 5.65, 0.24, "Filing Peak and Open-Backlog Censoring", size=10.2, bold=True, color=NAVY)
add_textbox(s3, 0.76, 6.03, 5.65, 0.82, "Filings rose from 95 in 2020 to 183 in 2021 and 227 in 2022. Closed medians in those years were 4.90 and 10.01 days. KM estimates that keep 32 open bugs censored raise the overall median to 10.99 days.", size=9.2, color=DARK_TXT, line_spacing=1.18)

add_rect(s3, 6.80, 5.70, 5.98, 1.22, fill_rgb=WHITE, border_rgb=BORDER)
add_rect(s3, 6.80, 5.70, 0.08, 1.22, fill_rgb=NAVY, border_rgb=None)
add_textbox(s3, 7.01, 5.78, 5.65, 0.24, "Chart Uses the Same Multi-Label Flags as the Shuffle Test", size=10.2, bold=True, color=NAVY)
add_textbox(s3, 7.01, 6.03, 5.65, 0.82, "DV 44.1% (n=93) and Tooling 47.1% (n=68) sit outside the 95% chance band. RTL is 26.1% (n=261). Software at 42.6% (n=47) is Possible chance. Tooling closed median is 9.39 days versus KM median 16.48 days.", size=9.2, color=DARK_TXT, line_spacing=1.18)

# ==========================================================
# SLIDE 4: RESOLUTION TIME BOTTLENECKS (CHART 2)
# ==========================================================
s4 = new_slide()
add_header(s4, "03  Resolution Latency", "Snapshot priority labels are associated with a wide median gap; DV medians exceed RTL", 4)

add_rect(s4, 0.55, 1.04, 12.23, 4.52, fill_rgb=WHITE, border_rgb=BORDER)
s4.shapes.add_picture(os.path.join(chart_dir, "chart2_resolution_bottlenecks.png"), Inches(0.70), Inches(1.12), width=Inches(11.92))

add_rect(s4, 0.55, 5.70, 5.98, 1.22, fill_rgb=WHITE, border_rgb=BORDER)
add_rect(s4, 0.55, 5.70, 0.08, 1.22, fill_rgb=BLUE, border_rgb=None)
add_textbox(s4, 0.76, 5.78, 5.65, 0.24, "Closed vs KM Medians by Snapshot Priority", size=10.2, bold=True, color=NAVY)
add_textbox(s4, 0.76, 6.03, 5.65, 0.82, "Kruskal-Wallis H=39.92, p < 0.001. P0 closed and KM medians are both 3.58 days. P3 closed median is 454.99 days and KM median is 527.38 days. The P3 vs P0 gap is larger for filings on or before 2021.", size=9.2, color=DARK_TXT, line_spacing=1.18)

add_rect(s4, 6.80, 5.70, 5.98, 1.22, fill_rgb=WHITE, border_rgb=BORDER)
add_rect(s4, 6.80, 5.70, 0.08, 1.22, fill_rgb=NAVY, border_rgb=None)
add_textbox(s4, 7.01, 5.78, 5.65, 0.24, "DV vs RTL-Only Closed Times", size=10.2, bold=True, color=NAVY)
add_textbox(s4, 7.01, 6.03, 5.65, 0.82, "Mann-Whitney U finds DV closed times longer than RTL-only times (p=0.0094). Median is 15.79 vs 8.31 days and P75 is 98.0 vs 34.9 days. A testbench-cycle explanation is a hypothesis to validate.", size=9.2, color=DARK_TXT, line_spacing=1.18)

# ==========================================================
# SLIDE 5: SOC IP HOTSPOTS (CHART 3)
# ==========================================================
s5 = new_slide()
add_header(s5, "04  SoC IP Defect Hotspots", "Crypto blocks generate the most bugs while Clock and Entropy blocks stall longest", 5)

add_rect(s5, 0.55, 1.04, 12.23, 4.52, fill_rgb=WHITE, border_rgb=BORDER)
s5.shapes.add_picture(os.path.join(chart_dir, "chart3_ip_hotspots.png"), Inches(0.70), Inches(1.12), width=Inches(11.92))

add_rect(s5, 0.55, 5.70, 5.98, 1.22, fill_rgb=WHITE, border_rgb=BORDER)
add_rect(s5, 0.55, 5.70, 0.08, 1.22, fill_rgb=BLUE, border_rgb=None)
add_textbox(s5, 0.76, 5.78, 5.65, 0.24, "Crypto & I/O Dominate IP-Tagged Volume", size=10.2, bold=True, color=NAVY)
add_textbox(s5, 0.76, 6.03, 5.65, 0.82, "Among 193 IP-tagged bugs, Crypto & Security has 80 and Peripherals & I/O has 55. IP labels start on 2021-03-01. Top blocks: spi_device n=17, flash_ctrl n=16, rv_dm n=15, otbn n=15. flash_ctrl is mapped to Crypto & Security.", size=9.2, color=DARK_TXT, line_spacing=1.18)

add_rect(s5, 6.80, 5.70, 5.98, 1.22, fill_rgb=WHITE, border_rgb=BORDER)
add_rect(s5, 6.80, 5.70, 0.08, 1.22, fill_rgb=NAVY, border_rgb=None)
add_textbox(s5, 7.01, 5.78, 5.65, 0.24, "Hotspots Need n and Label Period", size=10.2, bold=True, color=NAVY)
add_textbox(s5, 7.01, 6.03, 5.65, 0.82, "Clock, Power & Top slow rate is 52.4% (n=22, 30.92d median). entropy_src median is 149.22 days (n=12). flash_ctrl median is 5.11 days (n=16). Issue #15052 has both P0 and P2; P0 is kept.", size=9.2, color=DARK_TXT, line_spacing=1.18)

# ==========================================================
# SLIDE 6: LEAK-FREE ML TRIAGE MODEL (CHART 4)
# ==========================================================
s6 = new_slide()
add_header(s6, "05  Predictive Bug Triage", "Extra Trees CV AUC is 0.6589 with priority and 0.607 without priority", 6)

add_rect(s6, 0.55, 1.04, 12.23, 4.52, fill_rgb=WHITE, border_rgb=BORDER)
s6.shapes.add_picture(os.path.join(chart_dir, "chart4_ml_triage_performance.png"), Inches(0.70), Inches(1.12), width=Inches(11.92))

add_rect(s6, 0.55, 5.70, 5.98, 1.22, fill_rgb=WHITE, border_rgb=BORDER)
add_rect(s6, 0.55, 5.70, 0.08, 1.22, fill_rgb=BLUE, border_rgb=None)
add_textbox(s6, 0.76, 5.78, 5.65, 0.24, "Snapshot Labels Carry Triage-Time Leakage Risk", size=10.2, bold=True, color=NAVY)
add_textbox(s6, 0.76, 6.03, 5.65, 0.82, "priority, component, IP domain, is_dv, and is_rtl are 2026-12-27 snapshot labels, not guaranteed filing-time labels. The pipeline excludes comments, assignees, updated_at, and state_reason. Both with-priority and without-priority AUCs are reported.", size=9.2, color=DARK_TXT, line_spacing=1.18)

add_rect(s6, 6.80, 5.70, 5.98, 1.22, fill_rgb=WHITE, border_rgb=BORDER)
add_rect(s6, 6.80, 5.70, 0.08, 1.22, fill_rgb=NAVY, border_rgb=None)
add_textbox(s6, 7.01, 5.78, 5.65, 0.24, "Actionable Ranking Over Default 0.50 Cutoffs", size=10.2, bold=True, color=NAVY)
add_textbox(s6, 7.01, 6.03, 5.65, 0.82, "In CV, the Top 20% queue (120 bugs) catches 60 slow bugs at 50.0% precision, a 1.49x lift. Without priority, Extra Trees top-20% lift is 1.12. Holdout lift is reported on the next slide.", size=9.2, color=DARK_TXT, line_spacing=1.18)

# ==========================================================
# SLIDE 7: DEVIL'S ADVOCATE AUDIT (CHART 5)
# ==========================================================
s7 = new_slide()
add_header(s7, "06  Model Stress Testing", "Each model is compared with itself: CV versus 2022-2026 temporal holdout", 7)

add_rect(s7, 0.55, 1.04, 12.23, 4.52, fill_rgb=WHITE, border_rgb=BORDER)
s7.shapes.add_picture(os.path.join(chart_dir, "chart5_devils_advocate_audit.png"), Inches(0.70), Inches(1.12), width=Inches(11.92))

add_rect(s7, 0.55, 5.70, 5.98, 1.22, fill_rgb=WHITE, border_rgb=BORDER)
add_rect(s7, 0.55, 5.70, 0.08, 1.22, fill_rgb=BLUE, border_rgb=None)
add_textbox(s7, 0.76, 5.78, 5.65, 0.24, "Same-Model CV vs Holdout", size=10.2, bold=True, color=NAVY)
add_textbox(s7, 0.76, 6.03, 5.65, 0.82, "Extra Trees with priority: CV 0.6589 vs holdout 0.5292 (CI 0.4680-0.5999). Random Forest with priority: CV 0.6465 vs holdout 0.5395 (CI 0.4783-0.6112). Without priority, holdout AUCs are 0.4944 and 0.4848.", size=9.2, color=DARK_TXT, line_spacing=1.18)

add_rect(s7, 6.80, 5.70, 5.98, 1.22, fill_rgb=WHITE, border_rgb=BORDER)
add_rect(s7, 6.80, 5.70, 0.08, 1.22, fill_rgb=NAVY, border_rgb=None)
add_textbox(s7, 7.01, 5.78, 5.65, 0.24, "Out-of-Time Top-20% Lift", size=10.2, bold=True, color=NAVY)
add_textbox(s7, 7.01, 6.03, 5.65, 0.82, "Holdout top-20% lift is 0.98 for Extra Trees and 0.93 for Random Forest with priority. Without priority, lift is 1.03 and 0.88. A rolling-window retrain is a hypothesis to validate, not a demonstrated fix.", size=9.2, color=DARK_TXT, line_spacing=1.18)

# ==========================================================
# SLIDE 8: DATA QUALITY AUDIT & OPEN BACKLOG
# ==========================================================
s8 = new_slide()
add_header(s8, "07  Data Quality & Backlog Audit", "Metadata hygiene gaps are the biggest hidden drag on verification analytics", 8)

# Native clean table on top
rows_data = [
    ["Audit Dimension", "Observed Evidence", "Severity", "Analytical Decision"],
    ["Census Completeness", "628 real Type:Bug issues (PRs excluded), 0 duplicate IDs", "Pass", "Kept 100% of verified bugs"],
    ["Timestamp Integrity", "596 closed bugs have valid duration >= 0 days, 0 negatives", "Pass", "Marked entra_analisis = 1"],
    ["Missing Priority Tags", "369 of 628 bugs (58.8%) carry no Priority:P0-P3 label", "High", "Kept as explicit Unlabeled category"],
    ["Unscoped IP Blocks", "435 of 628 bugs (69.3%) have no IP:* subsystem tag", "High", "Analyzed IP hotspots on n=193 tagged"],
    ["Not-Planned Closures", "7 of 596 closed bugs (1.2%) closed as not_planned", "Low", "Sensitivity test proved <0.004 AUC shift"],
    ["Active Open Backlog", "32 open bugs; 22 older than 30d, 21 older than 1 year", "Medium", "Right-censored in Kaplan-Meier estimates"],
    ["Snapshot Label Timing", "priority, component, IP, is_dv, is_rtl from 2026-12-27 labels", "High", "Report with-priority and without-priority models"],
]

tbl_shape = s8.shapes.add_table(len(rows_data), 4, Inches(0.55), Inches(1.08), Inches(12.23), Inches(4.05))
tbl = tbl_shape.table
col_widths = [Inches(2.35), Inches(4.75), Inches(1.25), Inches(3.88)]
for i, w in enumerate(col_widths):
    tbl.columns[i].width = w

for r_idx, row in enumerate(rows_data):
    for c_idx, val in enumerate(row):
        cell = tbl.cell(r_idx, c_idx)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = Inches(0.10)
        cell.margin_right = Inches(0.08)
        cell.margin_top = Inches(0.05)
        cell.margin_bottom = Inches(0.05)
        cell.fill.solid()
        if r_idx == 0:
            cell.fill.fore_color.rgb = NAVY
        elif r_idx % 2 == 1:
            cell.fill.fore_color.rgb = WHITE
        else:
            cell.fill.fore_color.rgb = INSET_BG
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER if c_idx == 2 else PP_ALIGN.LEFT
        run = p.add_run()
        run.text = val
        run.font.name = FONT_SANS
        run.font.size = Pt(9.5 if r_idx == 0 else 9.2)
        run.font.bold = (r_idx == 0 or c_idx in (0, 2))
        if r_idx == 0:
            run.font.color.rgb = WHITE
        elif c_idx == 2:
            run.font.color.rgb = NAVY if val == "High" else (MID_BLUE if val == "Medium" else SLATE)
        else:
            run.font.color.rgb = NAVY if c_idx == 0 else DARK_TXT

# Bottom limitations card
add_rect(s8, 0.55, 5.28, 12.23, 1.62, fill_rgb=WHITE, border_rgb=BORDER)
add_rect(s8, 0.55, 5.28, 0.10, 1.62, fill_rgb=MID_BLUE, border_rgb=None)
add_textbox(s8, 0.80, 5.36, 11.7, 0.26, "Closed Metrics vs Kaplan-Meier, and What This Dataset Does Not Measure", size=11.0, bold=True, color=NAVY)
add_bullets(s8, 0.80, 5.64, 11.7, 1.18, [
    ("Closed vs KM overall.", "Closed median 9.96d and P90 320.25d. KM median 10.99d, KM P90 463.37d, KM still-open after 30d 36.4%."),
    ("No engineer hours or severity score.", "Resolution days measure calendar wait time. Public issues do not report debug hours or silicon-respin impact."),
    ("Open-source rhythm differs from commercial tape-out.", "Absolute day counts should be calibrated against internal tracker data."),
], size=9.2, space_after=3.8)

# ==========================================================
# SLIDE 9: RECOMMENDATIONS FOR SOC DV TEAMS
# ==========================================================
s9 = new_slide()
add_header(s9, "08  Tape-Out Readiness Actions", "Four practical changes to speed up pre-silicon bug closure and triage", 9)

cards = [
    ("01  Record Filing-Time Metadata", "Close the 58.8% Priority Blind Spot",
     "Hypothesis to validate: require Priority, Component, and IP fields at filing and store the filing-time values. Snapshot labels cut Extra Trees CV AUC from 0.6589 to 0.607 when priority is removed.", NAVY),
    ("02  Test Rolling ML Triage", "Hold Weekly Top-20% Flags Until Lift Is Shown",
     "A weekly top-20% slow-risk flag is a hypothesis to test only after a rolling-window evaluation shows positive top-20% lift with verified filing-time labels. Current holdout lift is 0.98 for Extra Trees with priority.", BLUE),
    ("03  Review DV and Clock Tails", "Use Closed and KM Metrics Together",
     "DV closed median is 15.79 days versus 8.31 days for RTL-only bugs. Clock, Power & Top slow rate is 52.4% (n=22). Treat extra debug coverage as a hypothesis to validate on internal data.", MID_BLUE),
    ("04  Track P75, P90, and KM Tails", "Closed Medians Alone Hide Open Backlog",
     "Closed median is 9.96 days and closed P90 is 320.25 days. KM P90 is 463.37 days. Tooling closed P90 is 838.77 days and Tooling KM P90 is 1600.96 days.", CYAN),
]

positions = [(0.55, 1.12), (6.80, 1.12), (0.55, 3.68), (6.80, 3.68)]
for (x, y), (kicker, heading, body, accent) in zip(positions, cards):
    add_rect(s9, x, y, 5.98, 2.34, fill_rgb=WHITE, border_rgb=BORDER)
    add_rect(s9, x, y, 5.98, 0.07, fill_rgb=accent, border_rgb=None)
    add_textbox(s9, x + 0.22, y + 0.20, 5.5, 0.26, kicker.upper(), size=8.8, bold=True, color=accent, font=FONT_MONO)
    add_textbox(s9, x + 0.22, y + 0.48, 5.5, 0.34, heading, size=13.0, bold=True, color=NAVY)
    add_textbox(s9, x + 0.22, y + 0.90, 5.54, 1.28, body, size=9.8, color=DARK_TXT, line_spacing=1.24)

# Closing hypothesis note
add_rect(s9, 0.55, 6.22, 12.23, 0.66, fill_rgb=SOFT_BLUE, border_rgb=BORDER)
add_textbox(s9, 0.78, 6.32, 11.75, 0.48, "Next Validation Step  |  Treat these four actions as hypotheses on internal tracker data. Test weekly Top-20% review only after rolling-window lift is positive with verified filing-time labels.", size=9.6, bold=True, color=NAVY)

prs.save(out_pptx)
print("PPTX_SAVED:", out_pptx)

# Rebuild the PDF next to the PPTX when LibreOffice is available.
pdf_path = out_pptx.replace(".pptx", ".pdf")
import shutil
import subprocess
soffice = shutil.which("soffice") or shutil.which("libreoffice")
if soffice:
    subprocess.run(
        [soffice, "--headless", "--convert-to", "pdf", "--outdir", base_dir, out_pptx],
        check=True,
    )
    print("PDF_SAVED:", pdf_path)
else:
    print("PDF_SKIPPED: LibreOffice not found")
