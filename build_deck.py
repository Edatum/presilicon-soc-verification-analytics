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
add_textbox(s1, 0.95, 2.95, 10.8, 0.72, "I analyzed all 628 real hardware and verification bugs from the OpenTitan silicon project to find which subsystems stall tape-out and how well a leak-free triage model flags slow bugs at filing.", size=13.0, bold=False, color=SLATE, font=FONT_SANS, line_spacing=1.28)

add_rect(s1, 0.95, 3.85, 11.4, 0.015, fill_rgb=BORDER, border_rgb=None)
add_textbox(s1, 0.95, 4.02, 5.5, 0.55, "Eduardo Santos Flores\nData Analytics & Silicon Verification Portfolio", size=10.5, bold=True, color=NAVY, font=FONT_SANS)
add_textbox(s1, 6.8, 4.02, 5.55, 0.55, "Dataset: lowRISC/opentitan Type:Bug Census (2019-2026)\nStack: Python, SciPy, scikit-learn, GitHub REST API", size=9.5, bold=False, color=SLATE, font=FONT_MONO, align=PP_ALIGN.RIGHT)

# Bottom 4 KPI cards
add_kpi_card(s1, 0.55, 5.10, 2.90, 1.45, "628", "Verified SoC Bugs", "596 closed and 32 open issues", NAVY)
add_kpi_card(s1, 3.66, 5.10, 2.90, 1.45, "9.96 d", "Median Resolution", "P75 = 73.7d, P90 = 320.3d", BLUE)
add_kpi_card(s1, 6.77, 5.10, 2.90, 1.45, "1.90x", "DV vs. RTL Gap", "15.8d vs. 8.3d median (p=0.0094)", MID_BLUE)
add_kpi_card(s1, 9.88, 5.10, 2.90, 1.45, "1.49x", "Top-20% ML Lift", "50.0% slow rate vs. 33.6% base", CYAN)

# Cover footer with subtle EdoAnalytics watermark
add_textbox(s1, 0.55, 7.05, 8.5, 0.25, "Public hardware verification telemetry  |  Zero fabricated data  |  Reproducible Python workflow", size=8.0, color=SLATE, font=FONT_MONO)
add_textbox(s1, 9.5, 7.05, 3.28, 0.25, "EdoAnalytics  |  01 / 09", size=8.5, bold=True, color=MUTED, font=FONT_MONO, align=PP_ALIGN.RIGHT)

# ==========================================================
# SLIDE 2: EXECUTIVE SUMMARY & DECISION CONTEXT
# ==========================================================
s2 = new_slide()
add_header(s2, "01  Executive Summary", "DV bugs stall nearly twice as long as RTL bugs and 59% lack priority tags", 2)

# Decision banner
add_rect(s2, 0.55, 1.06, 12.23, 0.72, fill_rgb=SOFT_BLUE, border_rgb=BORDER, border_pt=0.75)
add_rect(s2, 0.55, 1.06, 0.10, 0.72, fill_rgb=NAVY, border_rgb=None)
add_textbox(s2, 0.80, 1.14, 11.8, 0.56, "Core Question for SoC DV Managers  |  Which silicon subsystems drive long bug resolution tails before tape-out, and can a leak-free model flag slow bugs (>30 days) when engineers file them?", size=10.8, bold=True, color=NAVY, font=FONT_SANS)

# 4 KPI cards
add_kpi_card(s2, 0.55, 1.96, 2.90, 1.32, "33.6%", "Slow-Bug Rate (>30d)", "200 of 596 closed bugs", NAVY)
add_kpi_card(s2, 3.66, 1.96, 2.90, 1.32, "44.1%", "DV Slow-Bug Rate", "vs. 26.1% for RTL bugs", BLUE)
add_kpi_card(s2, 6.77, 1.96, 2.90, 1.32, "58.8%", "Unlabeled Priority", "369 of 628 filed bugs", MID_BLUE)
add_kpi_card(s2, 9.88, 1.96, 2.90, 1.32, "0.659", "Best CV ROC-AUC", "Extra Trees (PR-AUC 0.497)", CYAN)

# Two content cards below
add_rect(s2, 0.55, 3.48, 7.35, 3.38, fill_rgb=WHITE, border_rgb=BORDER)
add_textbox(s2, 0.78, 3.64, 6.9, 0.30, "Key Analytical Findings", size=12, bold=True, color=NAVY)
add_bullets(s2, 0.78, 3.98, 6.9, 2.75, [
    ("Tape-out volume spikes sharply.", "In 2021 and 2022 OpenTitan logged 410 bugs, which is 65.3% of the entire 8-year census during the Earlgrey pre-silicon push."),
    ("DV and Tooling hold the longest tails.", "DV bugs take 15.8 days median versus 8.3 days for RTL-only bugs, and Tooling reaches 838.8 days at the 90th percentile."),
    ("Priority labels govern speed.", "P0 blockers close in 3.6 days median while P2 bugs take 34.3 days and P3 bugs sit for 455.0 days median."),
    ("ML triage works inside a tape-out phase.", "Ranking the top 20% highest-risk bugs captures 50.0% slow bugs versus the 33.6% base rate, although cross-year drift lowers out-of-time AUC to 0.540."),
], size=9.8, space_after=7)

add_rect(s2, 8.12, 3.48, 4.66, 3.38, fill_rgb=WHITE, border_rgb=BORDER)
add_rect(s2, 8.12, 3.48, 4.66, 0.06, fill_rgb=MID_BLUE, border_rgb=None)
add_textbox(s2, 8.34, 3.64, 4.2, 0.30, "Methodology & Honest Scope", size=12, bold=True, color=NAVY)
add_bullets(s2, 8.34, 3.98, 4.2, 2.75, [
    ("Complete census.", "I pulled all 628 Type:Bug issues directly from GitHub API and excluded pull requests."),
    ("Zero leakage.", "I excluded comment counts, assignees, and close timestamps because they happen after filing."),
    ("Statistical checks.", "I used Kruskal-Wallis, Mann-Whitney U, and 1,000-shuffle tests to separate real gaps from noise."),
    ("Open boundary.", "32 open bugs are tracked separately and never mixed into closed-duration targets."),
], size=9.5, space_after=7)

# ==========================================================
# SLIDE 3: VOLUME & COMPONENT BOTTLENECKS (CHART 1)
# ==========================================================
s3 = new_slide()
add_header(s3, "02  Defect Volume & Subsystems", "Bug filings peak before tape-out while DV and Tooling drive slow closures", 3)

add_rect(s3, 0.55, 1.04, 12.23, 4.52, fill_rgb=WHITE, border_rgb=BORDER)
s3.shapes.add_picture(os.path.join(chart_dir, "chart1_volume_and_components.png"), Inches(0.70), Inches(1.12), width=Inches(11.92))

# Two bottom insight cards
add_rect(s3, 0.55, 5.70, 5.98, 1.22, fill_rgb=WHITE, border_rgb=BORDER)
add_rect(s3, 0.55, 5.70, 0.08, 1.22, fill_rgb=BLUE, border_rgb=None)
add_textbox(s3, 0.76, 5.78, 5.65, 0.24, "Pre-Silicon Tape-Out Surge (2021-2022)", size=10.2, bold=True, color=NAVY)
add_textbox(s3, 0.76, 6.03, 5.65, 0.82, "Bug filings jumped from 95 in 2020 to 183 in 2021 and 227 in 2022 as the Earlgrey chip entered final verification. During those peak years median closure stayed fast at 4.9 to 10.0 days because full engineering teams were active.", size=9.2, color=DARK_TXT, line_spacing=1.18)

add_rect(s3, 6.80, 5.70, 5.98, 1.22, fill_rgb=WHITE, border_rgb=BORDER)
add_rect(s3, 6.80, 5.70, 0.08, 1.22, fill_rgb=NAVY, border_rgb=None)
add_textbox(s3, 7.01, 5.78, 5.65, 0.24, "Shuffle Test Separates Real Bottlenecks from Chance", size=10.2, bold=True, color=NAVY)
add_textbox(s3, 7.01, 6.03, 5.65, 0.82, "A 1,000-permutation shuffle test confirms that DV at 44.1% slow and Tooling at 47.1% slow exceed the 95% chance range, while RTL at 26.1% closes faster. Software at 42.6% sits inside its chance band due to smaller size (n=47).", size=9.2, color=DARK_TXT, line_spacing=1.18)

# ==========================================================
# SLIDE 4: RESOLUTION TIME BOTTLENECKS (CHART 2)
# ==========================================================
s4 = new_slide()
add_header(s4, "03  Resolution Latency", "Priority labels drive a 127x median gap and DV doubles RTL closure time", 4)

add_rect(s4, 0.55, 1.04, 12.23, 4.52, fill_rgb=WHITE, border_rgb=BORDER)
s4.shapes.add_picture(os.path.join(chart_dir, "chart2_resolution_bottlenecks.png"), Inches(0.70), Inches(1.12), width=Inches(11.92))

add_rect(s4, 0.55, 5.70, 5.98, 1.22, fill_rgb=WHITE, border_rgb=BORDER)
add_rect(s4, 0.55, 5.70, 0.08, 1.22, fill_rgb=BLUE, border_rgb=None)
add_textbox(s4, 0.76, 5.78, 5.65, 0.24, "Priority Triage Controls Queue Velocity", size=10.2, bold=True, color=NAVY)
add_textbox(s4, 0.76, 6.03, 5.65, 0.82, "Kruskal-Wallis confirms real separation across priorities (H=39.92, p<0.0001). P0 blockers close in 3.6 days median and 36.2 days at P90, whereas P2 bugs reach 516.6 days at P90 and P3 bugs average over a year.", size=9.2, color=DARK_TXT, line_spacing=1.18)

add_rect(s4, 6.80, 5.70, 5.98, 1.22, fill_rgb=WHITE, border_rgb=BORDER)
add_rect(s4, 6.80, 5.70, 0.08, 1.22, fill_rgb=NAVY, border_rgb=None)
add_textbox(s4, 7.01, 5.78, 5.65, 0.24, "Why DV Takes Longer Than Pure RTL", size=10.2, bold=True, color=NAVY)
add_textbox(s4, 7.01, 6.03, 5.65, 0.82, "Mann-Whitney U confirms DV bugs take significantly longer than RTL-only bugs (p=0.0094). Median latency rises from 8.3 to 15.8 days and P75 jumps from 34.9 to 98.0 days because testbench reproduction and coverage sign-off take extra cycles.", size=9.2, color=DARK_TXT, line_spacing=1.18)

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
add_textbox(s5, 0.76, 6.03, 5.65, 0.82, "Among the 193 bugs tagged with a specific IP block, Crypto & Security leads with 80 bugs and Peripherals & I/O follows with 55. Top individual blocks are spi_device (17), flash_ctrl (16), rv_dm (15), and otbn (15).", size=9.2, color=DARK_TXT, line_spacing=1.18)

add_rect(s5, 6.80, 5.70, 5.98, 1.22, fill_rgb=WHITE, border_rgb=BORDER)
add_rect(s5, 6.80, 5.70, 0.08, 1.22, fill_rgb=NAVY, border_rgb=None)
add_textbox(s5, 7.01, 5.78, 5.65, 0.24, "High-Friction Blocks Need Early DV Coverage", size=10.2, bold=True, color=NAVY)
add_textbox(s5, 7.01, 6.03, 5.65, 0.82, "Clock, Power & Top has the highest domain slow rate at 52.4% (30.9d median). At the block level, entropy_src takes 149.2 days median (58% slow) and clkmgr takes 30.9 days (57% slow), whereas flash_ctrl closes fast in 5.1 days.", size=9.2, color=DARK_TXT, line_spacing=1.18)

# ==========================================================
# SLIDE 6: LEAK-FREE ML TRIAGE MODEL (CHART 4)
# ==========================================================
s6 = new_slide()
add_header(s6, "05  Predictive Bug Triage", "Extra Trees reaches 0.659 ROC-AUC and lifts slow-bug detection 1.49x in Top 20%", 6)

add_rect(s6, 0.55, 1.04, 12.23, 4.52, fill_rgb=WHITE, border_rgb=BORDER)
s6.shapes.add_picture(os.path.join(chart_dir, "chart4_ml_triage_performance.png"), Inches(0.70), Inches(1.12), width=Inches(11.92))

add_rect(s6, 0.55, 5.70, 5.98, 1.22, fill_rgb=WHITE, border_rgb=BORDER)
add_rect(s6, 0.55, 5.70, 0.08, 1.22, fill_rgb=BLUE, border_rgb=None)
add_textbox(s6, 0.76, 5.78, 5.65, 0.24, "Strict Filing-Time Features Prevent Data Leakage", size=10.2, bold=True, color=NAVY)
add_textbox(s6, 0.76, 6.03, 5.65, 0.82, "I trained 4 models inside 5-fold stratified pipelines using only title TF-IDF, body length, code blocks, component, IP domain, and filing date. Extra Trees scores 0.659 ROC-AUC with priority and 0.607 without it.", size=9.2, color=DARK_TXT, line_spacing=1.18)

add_rect(s6, 6.80, 5.70, 5.98, 1.22, fill_rgb=WHITE, border_rgb=BORDER)
add_rect(s6, 6.80, 5.70, 0.08, 1.22, fill_rgb=NAVY, border_rgb=None)
add_textbox(s6, 7.01, 5.78, 5.65, 0.24, "Actionable Ranking Over Default 0.50 Cutoffs", size=10.2, bold=True, color=NAVY)
add_textbox(s6, 7.01, 6.03, 5.65, 0.82, "Reviewing the Top 20% highest-risk queue (120 bugs) catches 60 slow bugs at 50.0% precision, which is 1.49x better than random triage. Logistic Regression trails by only 0.023 AUC and remains fully interpretable.", size=9.2, color=DARK_TXT, line_spacing=1.18)

# ==========================================================
# SLIDE 7: DEVIL'S ADVOCATE AUDIT (CHART 5)
# ==========================================================
s7 = new_slide()
add_header(s7, "06  Model Stress Testing", "Stability holds across 20 seeds, but temporal drift proves static models decay", 7)

add_rect(s7, 0.55, 1.04, 12.23, 4.52, fill_rgb=WHITE, border_rgb=BORDER)
s7.shapes.add_picture(os.path.join(chart_dir, "chart5_devils_advocate_audit.png"), Inches(0.70), Inches(1.12), width=Inches(11.92))

add_rect(s7, 0.55, 5.70, 5.98, 1.22, fill_rgb=WHITE, border_rgb=BORDER)
add_rect(s7, 0.55, 5.70, 0.08, 1.22, fill_rgb=BLUE, border_rgb=None)
add_textbox(s7, 0.76, 5.78, 5.65, 0.24, "What Passes Stress Testing", size=10.2, bold=True, color=NAVY)
add_textbox(s7, 0.76, 6.03, 5.65, 0.82, "Random Forest stays stable across 20 random 70/30 splits at 0.652 mean AUC (std 0.034). Dropping the 7 not-planned closures barely moves AUC to 0.643. Risk drivers match silicon reality like P3, otbn dv, and verilator.", size=9.2, color=DARK_TXT, line_spacing=1.18)

add_rect(s7, 6.80, 5.70, 5.98, 1.22, fill_rgb=WHITE, border_rgb=BORDER)
add_rect(s7, 6.80, 5.70, 0.08, 1.22, fill_rgb=NAVY, border_rgb=None)
add_textbox(s7, 7.01, 5.78, 5.65, 0.24, "Honest Verdict on Temporal Drift (2022-2026)", size=10.2, bold=True, color=NAVY)
add_textbox(s7, 7.01, 6.03, 5.65, 0.82, "Training on 2019-2021 bugs and testing on 2022-2026 drops AUC to 0.540 because OpenTitan moved from Earlgrey bring-up to post-tapeout maintenance. A triage model must retrain on a rolling quarterly window.", size=9.2, color=DARK_TXT, line_spacing=1.18)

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
    ["Active Open Backlog", "32 open bugs (13 Unlabeled, 5 CI, 4 RTL, 4 Tooling, 3 DV)", "Medium", "Excluded from closed-duration model"],
]

tbl_shape = s8.shapes.add_table(len(rows_data), 4, Inches(0.55), Inches(1.10), Inches(12.23), Inches(3.85))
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
add_rect(s8, 0.55, 5.18, 12.23, 1.72, fill_rgb=WHITE, border_rgb=BORDER)
add_rect(s8, 0.55, 5.18, 0.10, 1.72, fill_rgb=MID_BLUE, border_rgb=None)
add_textbox(s8, 0.80, 5.28, 11.7, 0.28, "What This Dataset Does Not Measure (Honest Limitations)", size=11.0, bold=True, color=NAVY)
add_bullets(s8, 0.80, 5.58, 11.7, 1.25, [
    ("No engineer hours or EDA license cost.", "Resolution days measure calendar wait time rather than active debug hours or simulator compute spend."),
    ("No code-coverage or silicon-bug severity score.", "Public GitHub issues do not report whether a bug would have caused a metal-layer respin if missed."),
    ("Open-source rhythm differs from commercial tape-out.", "OpenTitan uses distributed contributors, so absolute day counts should be calibrated against internal Jira data."),
], size=9.3, space_after=4.5)

# ==========================================================
# SLIDE 9: RECOMMENDATIONS FOR SOC DV TEAMS
# ==========================================================
s9 = new_slide()
add_header(s9, "08  Tape-Out Readiness Actions", "Four practical changes to speed up pre-silicon bug closure and triage", 9)

cards = [
    ("01  Enforce Filing Metadata", "Close the 58.8% Priority Blind Spot",
     "Require Priority (P0-P3), Component (RTL/DV/Tooling), and IP block fields on every new bug ticket. Unlabeled tickets hide slow tails and cut triage model AUC from 0.659 down to 0.607.", NAVY),
    ("02  Deploy Rolling ML Triage", "Flag Top-20% Slow-Risk Bugs Weekly",
     "Run a lightweight Extra Trees or Logistic Regression scorer during weekly DV triage to spotlight high-risk tickets early. Retrain every quarter or milestone so temporal drift does not erode ranking lift.", BLUE),
    ("03  Buffer DV & Crypto Capacity", "Protect High-Friction IP Before Freeze",
     "Because DV bugs take 1.9x longer than RTL bugs and Crypto/Clock blocks accumulate the slowest closures, assign dedicated verification debug owners to entropy, crypto, and clock managers early.", MID_BLUE),
    ("04  Track P75 & P90 Latency", "Stop Relying on Median Alone",
     "Overall median closure looks healthy at 9.96 days while P90 stretches to 320.3 days and Tooling hits 838.8 days. Review P75 and P90 tail metrics by subsystem before declaring tape-out readiness.", CYAN),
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
add_textbox(s9, 0.78, 6.32, 11.75, 0.48, "Next Validation Step  |  Treat these four actions as testable hypotheses on internal SoC Jira telemetry by piloting mandatory tagging and weekly Top-20% risk review on one IP subsystem for one quarter.", size=9.6, bold=True, color=NAVY)

prs.save(out_pptx)
print("PPTX_SAVED:", out_pptx)
