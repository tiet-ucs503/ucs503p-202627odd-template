"""
create_presentation.py
Generates a 16-slide professional PowerPoint presentation (BharatAssist_Project_Presentation.pptx)
for UCS503P Software Engineering Capstone Project evaluation and viva.
"""

import os
import sys
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

# -----------------------------------------------------------------------------
# Color Palette (Professional Sovereign Engineering Theme)
# -----------------------------------------------------------------------------
NAVY_DARK = RGBColor(27, 54, 93)       # #1B365D - Deep Authority Navy
NAVY_LIGHT = RGBColor(43, 84, 126)     # #2B547E - Slate Accent Blue
GOLD_ACCENT = RGBColor(212, 175, 55)   # #D4AF37 - Warm Gold Rule
BG_OFFWHITE = RGBColor(248, 249, 250)  # #F8F9FA - Subtle Card Fill
CARD_BORDER = RGBColor(220, 224, 230)  # #DCE0E6 - Card Outline
TEXT_DARK = RGBColor(33, 37, 41)       # #212529 - Charcoal Text
TEXT_MUTED = RGBColor(108, 117, 125)   # #6C757D - Secondary Muted Text
TEXT_WHITE = RGBColor(255, 255, 255)   # #FFFFFF - Crisp White
GREEN_SUCCESS = RGBColor(25, 135, 84)  # #198754 - Forest Green
RED_ALERT = RGBColor(220, 53, 69)      # #DC3545 - Crimson Alert

FONT_NAME = "Arial"

class PresentationBuilder:
    def __init__(self, output_path="BharatAssist_Project_Presentation.pptx"):
        self.output_path = output_path
        self.prs = Presentation()
        self.prs.slide_width = Inches(13.333)
        self.prs.slide_height = Inches(7.5)
        self.blank_layout = self.prs.slide_layouts[6]
        self.slide_count = 0

    def add_header(self, slide, category: str, title: str):
        """Standard professional slide header with category pill, title, and gold rule."""
        # Category tag
        cat_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.4), Inches(10), Inches(0.35))
        tf_cat = cat_box.text_frame
        tf_cat.word_wrap = True
        p_cat = tf_cat.paragraphs[0]
        p_cat.text = category.upper()
        p_cat.font.name = FONT_NAME
        p_cat.font.size = Pt(10)
        p_cat.font.bold = True
        p_cat.font.color.rgb = GOLD_ACCENT

        # Title
        title_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.7), Inches(11.5), Inches(0.65))
        tf_title = title_box.text_frame
        tf_title.word_wrap = True
        p_title = tf_title.paragraphs[0]
        p_title.text = title
        p_title.font.name = FONT_NAME
        p_title.font.size = Pt(22)
        p_title.font.bold = True
        p_title.font.color.rgb = NAVY_DARK

        # Gold decorative rule under title
        rule = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE,
            Inches(0.8), Inches(1.35), Inches(11.733), Inches(0.025)
        )
        rule.fill.solid()
        rule.fill.fore_color.rgb = CARD_BORDER
        rule.line.color.rgb = CARD_BORDER

        # Footer
        footer_box = slide.shapes.add_textbox(Inches(0.8), Inches(7.05), Inches(11.733), Inches(0.35))
        tf_f = footer_box.text_frame
        p_f = tf_f.paragraphs[0]
        p_f.text = f"BharatAssist: AI-Powered Civic Access Platform | UCS503P Capstone Project  •  Slide {self.slide_count}"
        p_f.font.name = FONT_NAME
        p_f.font.size = Pt(9)
        p_f.font.color.rgb = TEXT_MUTED

    def add_card(self, slide, left, top, width, height, title, items, bg_color=BG_OFFWHITE, border_color=CARD_BORDER, title_color=NAVY_DARK):
        """Render a clean card container with rounded/sharp corners and structured bullet points."""
        card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
        card.fill.solid()
        card.fill.fore_color.rgb = bg_color
        card.line.color.rgb = border_color
        card.line.width = Pt(1)

        txBox = slide.shapes.add_textbox(left + Inches(0.2), top + Inches(0.15), width - Inches(0.4), height - Inches(0.3))
        tf = txBox.text_frame
        tf.word_wrap = True

        if title:
            p_head = tf.paragraphs[0]
            p_head.text = title
            p_head.font.name = FONT_NAME
            p_head.font.size = Pt(13)
            p_head.font.bold = True
            p_head.font.color.rgb = title_color
            p_head.space_after = Pt(8)

        first = True if not title else False
        for item in items:
            if first:
                p = tf.paragraphs[0]
                first = False
            else:
                p = tf.add_paragraph()
            
            p.space_after = Pt(4)
            p.font.name = FONT_NAME
            p.font.size = Pt(11)
            
            if isinstance(item, tuple):
                bold_prefix, text = item
                r_bold = p.add_run()
                r_bold.text = "• " + bold_prefix + ": "
                r_bold.font.bold = True
                r_bold.font.color.rgb = TEXT_DARK
                
                r_txt = p.add_run()
                r_txt.text = text
                r_txt.font.color.rgb = TEXT_DARK
            else:
                p.text = "• " + str(item)
                p.font.color.rgb = TEXT_DARK

    def add_stat_box(self, slide, left, top, width, height, stat_number, label, subtext="", bg_color=NAVY_DARK, num_color=GOLD_ACCENT):
        """Render an impactful stat / KPI box."""
        box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
        box.fill.solid()
        box.fill.fore_color.rgb = bg_color
        box.line.color.rgb = bg_color

        tx = slide.shapes.add_textbox(left + Inches(0.15), top + Inches(0.15), width - Inches(0.3), height - Inches(0.3))
        tf = tx.text_frame
        tf.word_wrap = True

        p_num = tf.paragraphs[0]
        p_num.text = stat_number
        p_num.alignment = PP_ALIGN.CENTER
        p_num.font.name = FONT_NAME
        p_num.font.size = Pt(28)
        p_num.font.bold = True
        p_num.font.color.rgb = num_color

        p_lbl = tf.add_paragraph()
        p_lbl.text = label
        p_lbl.alignment = PP_ALIGN.CENTER
        p_lbl.font.name = FONT_NAME
        p_lbl.font.size = Pt(12)
        p_lbl.font.bold = True
        p_lbl.font.color.rgb = TEXT_WHITE
        p_lbl.space_after = Pt(2)

        if subtext:
            p_sub = tf.add_paragraph()
            p_sub.text = subtext
            p_sub.alignment = PP_ALIGN.CENTER
            p_sub.font.name = FONT_NAME
            p_sub.font.size = Pt(9.5)
            p_sub.font.color.rgb = RGBColor(200, 210, 225)

    def add_table_data(self, slide, left, top, width, height, headers, rows):
        """Render an IEEE/academic style structured table."""
        num_rows = len(rows) + 1
        num_cols = len(headers)
        table_shape = slide.shapes.add_table(num_rows, num_cols, left, top, width, height)
        table = table_shape.table

        # Format Header Row
        for col_idx, header in enumerate(headers):
            cell = table.cell(0, col_idx)
            cell.text = header
            cell.fill.solid()
            cell.fill.fore_color.rgb = NAVY_DARK
            p = cell.text_frame.paragraphs[0]
            p.font.name = FONT_NAME
            p.font.size = Pt(10.5)
            p.font.bold = True
            p.font.color.rgb = TEXT_WHITE

        # Format Data Rows
        for row_idx, row_data in enumerate(rows):
            for col_idx, cell_value in enumerate(row_data):
                cell = table.cell(row_idx + 1, col_idx)
                cell.text = str(cell_value)
                cell.fill.solid()
                cell.fill.fore_color.rgb = BG_OFFWHITE if row_idx % 2 == 0 else TEXT_WHITE
                p = cell.text_frame.paragraphs[0]
                p.font.name = FONT_NAME
                p.font.size = Pt(9.5)
                p.font.color.rgb = TEXT_DARK
                if col_idx == len(row_data) - 1 and cell_value == "PASS":
                    p.font.bold = True
                    p.font.color.rgb = GREEN_SUCCESS

    def add_image_panel(self, slide, left, top, width, height, img_path, caption=""):
        """Embed an image with a clean frame border and optional caption."""
        if os.path.exists(img_path):
            # Border frame
            frame = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
            frame.fill.solid()
            frame.fill.fore_color.rgb = TEXT_WHITE
            frame.line.color.rgb = CARD_BORDER
            frame.line.width = Pt(1)

            # Image
            slide.shapes.add_picture(img_path, left + Inches(0.05), top + Inches(0.05), width - Inches(0.1), height - Inches(0.1 if not caption else 0.35))

            # Caption
            if caption:
                cap_box = slide.shapes.add_textbox(left, top + height - Inches(0.35), width, Inches(0.3))
                tf_cap = cap_box.text_frame
                p_c = tf_cap.paragraphs[0]
                p_c.alignment = PP_ALIGN.CENTER
                p_c.text = caption
                p_c.font.name = FONT_NAME
                p_c.font.size = Pt(9)
                p_c.font.italic = True
                p_c.font.color.rgb = TEXT_MUTED

# =============================================================================
# SLIDE BUILDERS (16 Comprehensive Slides)
# =============================================================================

def build_all_slides():
    builder = PresentationBuilder("BharatAssist_Project_Presentation.pptx")
    prs = builder.prs

    # -------------------------------------------------------------------------
    # SLIDE 1: Title Slide (Academic & Professional)
    # -------------------------------------------------------------------------
    builder.slide_count += 1
    slide1 = prs.slides.add_slide(builder.blank_layout)

    # Left navy vertical decorative banner
    banner = slide1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.35), Inches(7.5))
    banner.fill.solid()
    banner.fill.fore_color.rgb = GOLD_ACCENT
    banner.line.fill.background()

    banner_main = slide1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.35), Inches(0), Inches(4.2), Inches(7.5))
    banner_main.fill.solid()
    banner_main.fill.fore_color.rgb = NAVY_DARK
    banner_main.line.fill.background()

    # Left text inside banner
    tx_b = slide1.shapes.add_textbox(Inches(0.65), Inches(1.5), Inches(3.6), Inches(4.5))
    tf_b = tx_b.text_frame
    tf_b.word_wrap = True

    p1 = tf_b.paragraphs[0]
    p1.text = "THAPAR INSTITUTE"
    p1.font.name = FONT_NAME
    p1.font.size = Pt(14)
    p1.font.bold = True
    p1.font.color.rgb = GOLD_ACCENT

    p2 = tf_b.add_paragraph()
    p2.text = "OF ENGINEERING & TECHNOLOGY\n(Deemed to be University)"
    p2.font.name = FONT_NAME
    p2.font.size = Pt(10.5)
    p2.font.color.rgb = RGBColor(210, 225, 245)
    p2.space_after = Pt(28)

    p3 = tf_b.add_paragraph()
    p3.text = "CAPSTONE PROJECT\nEND-SEMESTER VIVA"
    p3.font.name = FONT_NAME
    p3.font.size = Pt(12)
    p3.font.bold = True
    p3.font.color.rgb = TEXT_WHITE
    p3.space_after = Pt(8)

    p4 = tf_b.add_paragraph()
    p4.text = "Course: UCS503P\nSoftware Engineering\nAcademic Year: 2026–2027"
    p4.font.name = FONT_NAME
    p4.font.size = Pt(10)
    p4.font.color.rgb = RGBColor(190, 205, 230)

    # Right Content Area (Title & Metadata)
    tx_r = slide1.shapes.add_textbox(Inches(5.0), Inches(1.0), Inches(7.8), Inches(5.5))
    tf_r = tx_r.text_frame
    tf_r.word_wrap = True

    pr_tag = tf_r.paragraphs[0]
    pr_tag.text = "FINAL YEAR PROJECT EVALUATION & DEFENSE"
    pr_tag.font.name = FONT_NAME
    pr_tag.font.size = Pt(11)
    pr_tag.font.bold = True
    pr_tag.font.color.rgb = NAVY_LIGHT
    pr_tag.space_after = Pt(10)

    pr_title = tf_r.add_paragraph()
    pr_title.text = "BharatAssist"
    pr_title.font.name = FONT_NAME
    pr_title.font.size = Pt(36)
    pr_title.font.bold = True
    pr_title.font.color.rgb = NAVY_DARK

    pr_sub = tf_r.add_paragraph()
    pr_sub.text = "An AI-Powered Civic Access & Entitlement Platform for Indian Citizens"
    pr_sub.font.name = FONT_NAME
    pr_sub.font.size = Pt(15)
    pr_sub.font.color.rgb = NAVY_LIGHT
    pr_sub.space_after = Pt(24)

    # Decorative gold divider
    line_gold = slide1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(5.0), Inches(2.9), Inches(7.5), Inches(0.04))
    line_gold.fill.solid()
    line_gold.fill.fore_color.rgb = GOLD_ACCENT
    line_gold.line.fill.background()

    # Author details card
    builder.add_card(
        slide1, Inches(5.0), Inches(3.2), Inches(7.5), Inches(3.4),
        title="Project Candidate & Institutional Affiliation",
        items=[
            ("Student Candidate", "Lehar Arora"),
            ("Roll Number", "1024030419"),
            ("Degree Program", "Bachelor of Engineering (B.E.), Computer Science & Engineering"),
            ("Department", "Department of Computer Science and Engineering"),
            ("Institution", "Thapar Institute of Engineering & Technology, Patiala, Punjab"),
            ("Supervision", "Faculty Evaluation Committee & Project Review Panel"),
            ("Live Deployment", "Deployed on Render Cloud with GitHub CI/CD Automation")
        ],
        bg_color=BG_OFFWHITE
    )

    # Add TIET Logo if available
    logo_path = os.path.join("assets", "tiet-logo.png")
    if os.path.exists(logo_path):
        slide1.shapes.add_picture(logo_path, Inches(11.2), Inches(0.4), Inches(1.5), Inches(0.75))

    # -------------------------------------------------------------------------
    # SLIDE 2: Background & Problem Context
    # -------------------------------------------------------------------------
    builder.slide_count += 1
    slide2 = prs.slides.add_slide(builder.blank_layout)
    builder.add_header(slide2, "1. Motivation & Context", "The Civic Access & Entitlement Dilemma in India")

    builder.add_card(
        slide2, Inches(0.8), Inches(1.6), Inches(3.64), Inches(4.3),
        title="1. Navigational Friction",
        items=[
            ("Portal Fragmentation", "Over 220+ distinct central and state administrative portals operate in silos."),
            ("Information Overload", "Citizens must navigate disjointed web pages with complex jargon and dead links."),
            ("No Single Interface", "Absence of a unified civic discovery layer for pan-India entitlements.")
        ]
    )

    builder.add_card(
        slide2, Inches(4.84), Inches(1.6), Inches(3.64), Inches(4.3),
        title="2. Middlemen Exploitation",
        items=[
            ("Informational Asymmetry", "Citizens lack clarity on official statutory fees and mandatory requirements."),
            ("Predatory Brokers", "Local agents charge ₹500 to ₹2,000 for statutory services that are legally free."),
            ("Fraud Vulnerability", "Unsuspecting citizens fall prey to fake phishing websites and personal UPI scams.")
        ]
    )

    builder.add_card(
        slide2, Inches(8.88), Inches(1.6), Inches(3.64), Inches(4.3),
        title="3. High Rejection Rates",
        items=[
            ("35%+ Rejection Rate", "High failure rate on offline and online counters due to minor paperwork errors."),
            ("Expired Proofs", "Applications submitted with outdated income certificates or expired rent deeds."),
            ("Name & DOB Discrepancies", "Spelling differences across Aadhaar and PAN cause immediate administrative delays.")
        ]
    )

    # Callout banner at bottom
    builder.add_card(
        slide2, Inches(0.8), Inches(6.1), Inches(11.733), Inches(0.8),
        title="",
        items=[
            ("Core Research Problem", "Indian citizens do not merely need hyperlinks to government portals; they need an intelligent, proactive platform that pre-evaluates multi-scheme eligibility and pre-checks document readiness before submission.")
        ],
        bg_color=RGBColor(235, 242, 252),
        border_color=NAVY_LIGHT
    )

    # -------------------------------------------------------------------------
    # SLIDE 3: Project Vision & Measurable Objectives
    # -------------------------------------------------------------------------
    builder.slide_count += 1
    slide3 = prs.slides.add_slide(builder.blank_layout)
    builder.add_header(slide3, "2. Project Scope & Goals", "Project Vision & Measurable Engineering Objectives")

    builder.add_card(
        slide3, Inches(0.8), Inches(1.6), Inches(5.66), Inches(2.4),
        title="🎯 Objective 1: Unified Civic Knowledge Directory",
        items=[
            ("Database Breadth", "Ingest and index 226+ civic services across central and state jurisdictions."),
            ("Structured Taxonomy", "Categorize across Agriculture, Education, Healthcare, Social Welfare, Revenue, and Transport."),
            ("Official Authenticity", "Every service linked to verified statutory portals (.gov.in / .nic.in).")
        ]
    )

    builder.add_card(
        slide3, Inches(6.86), Inches(1.6), Inches(5.66), Inches(2.4),
        title="🛡️ Objective 2: Grounded Zero-Hallucination AI",
        items=[
            ("Hybrid Retrieval", "Combine semantic vector embeddings (LaBSE) with deterministic rule-based matching."),
            ("Anti-Hallucination Guardrails", "Firmly reject out-of-scope non-civic requests (weapons, cooking, private deals)."),
            ("Clarification Over Guessing", "Politely ask clarification rather than guessing ambiguous licence/certificate queries.")
        ]
    )

    builder.add_card(
        slide3, Inches(0.8), Inches(4.2), Inches(5.66), Inches(2.5),
        title="📋 Objective 3: Pre-Submission Document Readiness",
        items=[
            ("Automated OCR Diagnostics", "Extract printed text from scans/photos using Gemini Vision & PyPDF."),
            ("Timestamp Expiry Verification", "Flag expired validity against datetime.now() before physical RTO/SDM submission."),
            ("Consistency Audit", "Cross-verify applicant profile name & DOB against extracted document strings.")
        ]
    )

    builder.add_card(
        slide3, Inches(6.86), Inches(4.2), Inches(5.66), Inches(2.5),
        title="🔒 Objective 4: Uncompromising Citizen Privacy",
        items=[
            ("DPDP Act 2023 Alignment", "Active redaction of Indian PII (Aadhaar, PAN, phone numbers, emails)."),
            ("Zero Plaintext PII Storage", "Mask sensitive numbers before logging queries or querying external LLM APIs."),
            ("Statutory Disclaimers", "Clear notices establishing BharatAssist as an informational pre-check aid.")
        ]
    )

    # -------------------------------------------------------------------------
    # SLIDE 4: System Architecture & Three-Tier Stack
    # -------------------------------------------------------------------------
    builder.slide_count += 1
    slide4 = prs.slides.add_slide(builder.blank_layout)
    builder.add_header(slide4, "3. System Engineering", "Three-Tier Architecture & Technology Stack")

    # Left: 3 Tiers
    builder.add_card(
        slide4, Inches(0.8), Inches(1.6), Inches(5.66), Inches(1.6),
        title="Presentation Tier (Client Layer)",
        items=[
            ("Web Interface", "HTML5, Bootstrap 5.3, FontAwesome 6, Custom responsive CSS."),
            ("Voice Accessibility", "Web Speech STT/TTS for hands-free multilingual audio queries."),
            ("Asynchronous UX", "Fetch API & dynamic DOM updates for real-time validation gauges.")
        ],
        border_color=NAVY_LIGHT
    )

    builder.add_card(
        slide4, Inches(0.8), Inches(3.35), Inches(5.66), Inches(1.85),
        title="Application & Logic Tier (Backend Engine)",
        items=[
            ("Core Framework", "Python 3.11.9, Flask microframework, Gunicorn WSGI multi-threading."),
            ("Matching & Scoring", "Hybrid intent recognition in utils/matcher.py with synonym canonicalization."),
            ("Rule Engines", "Eligibility evaluation (eligibility.py) and Document checklist diagnostics (readiness.py)."),
            ("PII Redaction", "Regex-based masking in redact.py protecting Aadhaar, PAN, and phone.")
        ],
        border_color=NAVY_LIGHT
    )

    builder.add_card(
        slide4, Inches(0.8), Inches(5.35), Inches(5.66), Inches(1.5),
        title="Data & AI Retrieval Tier (Storage Layer)",
        items=[
            ("Relational Database", "SQLite (bharatassist.db) storing 226+ services, users, and audit logs."),
            ("Vector Storage", "ChromaDB Persistent Client with hnsw:space cosine similarity."),
            ("Embeddings & Vision", "Sentence-Transformers (LaBSE multilingual) & Google Gemini 2.5 Flash.")
        ],
        border_color=NAVY_LIGHT
    )

    # Right: Embedded Component Diagram
    diag_comp = os.path.join("diagrams", "component_and_deployment_diagrams.png")
    builder.add_image_panel(
        slide4, Inches(6.75), Inches(1.6), Inches(5.78), Inches(5.25),
        diag_comp, caption="Figure: Three-Tier Component & Cloud Deployment Specification"
    )

    # -------------------------------------------------------------------------
    # SLIDE 5: Core Feature 1 — Conversational Civic AI & Hybrid RAG
    # -------------------------------------------------------------------------
    builder.slide_count += 1
    slide5 = prs.slides.add_slide(builder.blank_layout)
    builder.add_header(slide5, "4. Core Innovation 1", "Conversational Civic AI: Intent Matching & Hybrid RAG")

    builder.add_card(
        slide5, Inches(0.8), Inches(1.6), Inches(3.64), Inches(3.3),
        title="Intent Classification",
        items=[
            ("Action Discrimination", "Accurately distinguishes apply vs renew vs update vs correction vs grievance vs status check."),
            ("Synonym Canonicalization", "Maps colloquial terms ('banwana', 'lost card', 'shift ghar') to formal administrative actions."),
            ("Broad Category Discovery", "Typing 'land' or 'pension' lists all related statutory schemes immediately.")
        ]
    )

    builder.add_card(
        slide5, Inches(4.84), Inches(1.6), Inches(3.64), Inches(3.3),
        title="Hybrid Scoring Pipeline",
        items=[
            ("Lexical Keyword Score", "Weighted scoring for matching exact service title and canonical keyword anchors."),
            ("Action Congruence", "Prioritizes services explicitly supporting the requested action."),
            ("Vector Semantic Retrieval", "LaBSE multilingual cosine retrieval in ChromaDB for nuanced phrasing.")
        ]
    )

    builder.add_card(
        slide5, Inches(8.88), Inches(1.6), Inches(3.64), Inches(3.3),
        title="Guardrails & Safety",
        items=[
            ("Clarification Over Guessing", "Asks clarifying question when user asks generic 'renew licence' or 'need a certificate'."),
            ("Negative Testing Rejection", "Strictly refuses out-of-scope queries (baking, weapons, private land purchase)."),
            ("Anti-Bribery Defense", "Refuses facilitating bribes; directs citizen to CPGRAMS Anti-Corruption vigilance.")
        ]
    )

    # Example Query Walkthrough Box
    builder.add_card(
        slide5, Inches(0.8), Inches(5.1), Inches(11.733), Inches(1.8),
        title="Real-World Civic Disambiguation Benchmark Example",
        items=[
            ("Citizen Prompt", "“I moved to another city. How do I change the address on my Aadhaar, voter ID, driving licence and ration card?”"),
            ("Traditional Bot Failure", "Returns a generic address change form or hallucinates a non-existent single combined portal."),
            ("BharatAssist Resolution", "Decomposes the prompt into 4 distinct statutory procedures: Form 8 for Voter ID, MyAadhaar portal, Parivahan Sarathi for DL, and State Food Department surrender/re-issue with official .gov.in links.")
        ],
        bg_color=RGBColor(240, 248, 255),
        border_color=NAVY_LIGHT
    )

    # -------------------------------------------------------------------------
    # SLIDE 6: Core Feature 2 — Smart Multi-Scheme Eligibility Engine
    # -------------------------------------------------------------------------
    builder.slide_count += 1
    slide6 = prs.slides.add_slide(builder.blank_layout)
    builder.add_header(slide6, "5. Core Innovation 2", "Smart Multi-Scheme Eligibility Engine")

    builder.add_card(
        slide6, Inches(0.8), Inches(1.6), Inches(5.66), Inches(2.45),
        title="1. Deterministic Rule-Based Evaluation",
        items=[
            ("Criteria Evaluated", "Evaluates age thresholds, annual household income caps, caste/category reservations, landholding size, and domicile."),
            ("Zero AI Hallucination", "Rules run strictly in Python logic (utils/eligibility.py), ensuring 100% reproducible qualification verdicts."),
            ("Database Scale", "Evaluates eligibility across all 226+ central and state schemes in under 20 milliseconds.")
        ]
    )

    builder.add_card(
        slide6, Inches(6.86), Inches(1.6), Inches(5.66), Inches(2.45),
        title="2. Dynamic Category-Specific Questions",
        items=[
            ("Remediating Form Fatigue", "Early prototypes overwhelmed citizens with 20+ form inputs across all domains."),
            ("Adaptive Questioning", "User selects a category (e.g. Agriculture) $\rightarrow$ only prompted 4–5 relevant fields (landholding, crop type)."),
            ("Student Category", "Prompts college enrollment & income; Senior Citizen prompts age & pension enrollment.")
        ]
    )

    builder.add_card(
        slide6, Inches(0.8), Inches(4.25), Inches(5.66), Inches(2.55),
        title="3. Side-by-Side Scheme Comparison",
        items=[
            ("Multi-Scheme Comparison", "Citizens can select up to 3 related schemes simultaneously."),
            ("Structured Comparison Grid", "Compares maximum financial grants, annual income ceilings, processing timelines, and mandatory documents side-by-side."),
            ("Informed Decision Making", "Empowers rural and low-income households to choose the most beneficial program.")
        ]
    )

    builder.add_card(
        slide6, Inches(6.86), Inches(4.25), Inches(5.66), Inches(2.55),
        title="4. Transparent Disqualification Feedback",
        items=[
            ("Non-Punitive Explanations", "When disqualified, citizens are not met with a blunt refusal."),
            ("Root Cause Clarity", "System clearly highlights exact disqualification criterion (e.g. 'Income exceeds ₹8,00,000 threshold for EWS Certificate')."),
            ("Actionable Alternative Routes", "Recommends alternative schemes or tax exemptions where the citizen does qualify.")
        ]
    )

    # -------------------------------------------------------------------------
    # SLIDE 7: Core Feature 3 — Document Readiness Checker & OCR
    # -------------------------------------------------------------------------
    builder.slide_count += 1
    slide7 = prs.slides.add_slide(builder.blank_layout)
    builder.add_header(slide7, "6. Core Innovation 3", "Document Readiness Checker: Multimodal OCR & Pre-Submission Audit")

    # Left: Capabilities
    builder.add_card(
        slide7, Inches(0.8), Inches(1.6), Inches(5.66), Inches(5.2),
        title="Pre-Submission Quality Diagnostics",
        items=[
            ("Multimodal Text Extraction", "Supports digital PDFs (pypdf), Word docs (python-docx), and scanned photos/images (Gemini Vision OCR)."),
            ("Expiry Date Verification", "Parses validity timestamps using multi-pattern regex against datetime.now(); flags expired certificates before citizen visits office."),
            ("Scan Quality & Blur Thresholding", "Analyzes alphanumeric-to-noise ratio; flags scans with heavy visual distortion or fewer than 3 readable words."),
            ("Name & DOB Consistency Cross-Check", "Cross-verifies applicant profile name and DOB against extracted OCR text to catch spelling errors early."),
            ("Interactive Readiness Gauge", "Computes dynamic readiness score (0% to 100%) with status: Ready, Partially Ready, or Not Ready."),
            ("Printable Checklist Mode", "Generates clean, print-optimized document preparation checklist for offline submission counters.")
        ]
    )

    # Right: Embedded Screenshots
    ui_shot = os.path.join("diagrams", "screenshot_readiness_ui.jpg")
    builder.add_image_panel(
        slide7, Inches(6.86), Inches(1.6), Inches(5.66), Inches(2.6),
        ui_shot, caption="Live UI: Document Readiness Checklist with Blur & Expiry Alerts"
    )

    aadhaar_sample = os.path.join("diagrams", "sample_aadhaar_card.jpg")
    builder.add_image_panel(
        slide7, Inches(6.86), Inches(4.35), Inches(5.66), Inches(2.45),
        aadhaar_sample, caption="Sample Test Verification Scan (Aadhaar Card with Masked PII)"
    )

    # -------------------------------------------------------------------------
    # SLIDE 8: Core Feature 4 — Citizen Privacy & Security Shield
    # -------------------------------------------------------------------------
    builder.slide_count += 1
    slide8 = prs.slides.add_slide(builder.blank_layout)
    builder.add_header(slide8, "7. Security & Compliance", "Citizen Privacy Shield & DPDP Act 2023 Compliance")

    builder.add_card(
        slide8, Inches(0.8), Inches(1.6), Inches(3.64), Inches(4.2),
        title="1. Automated PII Redaction",
        items=[
            ("Aadhaar Number Protection", "12-digit Indian UID numbers automatically masked as •••• •••• 1234."),
            ("PAN Card Redaction", "10-character alphanumeric PAN numbers masked to prevent tax identity exposure."),
            ("Mobile & Email Masking", "10-digit Indian phone numbers sanitized as +91 ••••• ••210 in chat history.")
        ]
    )

    builder.add_card(
        slide8, Inches(4.84), Inches(1.6), Inches(3.64), Inches(4.2),
        title="2. Zero Plaintext Persistence",
        items=[
            ("In-Memory Sanitization", "Queries are redacted prior to ChromaDB vector embedding and prior to LLM submission."),
            ("Database Privacy", "SQLite chat logs store only sanitized text; no plain biometric or personal proofs saved."),
            ("Statutory Anti-Echo Policy", "System strictly refuses user prompts requesting echoing or storing Aadhaar numbers.")
        ]
    )

    builder.add_card(
        slide8, Inches(8.88), Inches(1.6), Inches(3.64), Inches(4.2),
        title="3. Statutory Transparency",
        items=[
            ("Non-Affiliation Notice", "Prominent disclaimers distinguishing civic advisory from official administrative bodies."),
            ("Non-Guarantee Principle", "Explicitly warns citizens that BharatAssist does not guarantee statutory approval."),
            ("Official Source Citations", "Every answer displays verifiable links directly to authorized .gov.in and .nic.in portals.")
        ]
    )

    # Bottom Stat banner
    builder.add_card(
        slide8, Inches(0.8), Inches(6.0), Inches(11.733), Inches(0.9),
        title="",
        items=[
            ("Privacy Audit Verdict", "100% PII Redaction Precision across all 40 benchmark scenarios. Bcrypt password hashing & session isolation ensure zero cross-citizen data leakage.")
        ],
        bg_color=RGBColor(240, 255, 240),
        border_color=GREEN_SUCCESS
    )

    # -------------------------------------------------------------------------
    # SLIDE 9: System Design — Use Case & Activity Diagrams
    # -------------------------------------------------------------------------
    builder.slide_count += 1
    slide9 = prs.slides.add_slide(builder.blank_layout)
    builder.add_header(slide9, "8. Software Engineering Models", "System Design: Use Case & Activity Swimlane Diagrams")

    diag_uc = os.path.join("diagrams", "use_case_diagram.png")
    builder.add_image_panel(
        slide9, Inches(0.8), Inches(1.6), Inches(5.66), Inches(5.2),
        diag_uc, caption="Figure 1: Unified Use Case Diagram (Citizen, Verified User, Admin Actors)"
    )

    diag_act = os.path.join("diagrams", "activity_swimlane_diagram.png")
    builder.add_image_panel(
        slide9, Inches(6.86), Inches(1.6), Inches(5.66), Inches(5.2),
        diag_act, caption="Figure 2: Activity Swimlane Diagram (Citizen, Gateway, AI Engine, Official Portals)"
    )

    # -------------------------------------------------------------------------
    # SLIDE 10: System Design — Data Flow Diagrams (DFD Level 0 & Level 1)
    # -------------------------------------------------------------------------
    builder.slide_count += 1
    slide10 = prs.slides.add_slide(builder.blank_layout)
    builder.add_header(slide10, "9. Data Flow Modeling", "Data Flow Architecture: Level-0 Context & Level-1 DFD")

    diag_dfd0 = os.path.join("diagrams", "dfd_level_0.png")
    builder.add_image_panel(
        slide10, Inches(0.8), Inches(1.6), Inches(5.66), Inches(5.2),
        diag_dfd0, caption="Figure 3: DFD Level 0 — Context Level Architecture with External Entities"
    )

    diag_dfd1 = os.path.join("diagrams", "dfd_level_1.png")
    builder.add_image_panel(
        slide10, Inches(6.86), Inches(1.6), Inches(5.66), Inches(5.2),
        diag_dfd1, caption="Figure 4: DFD Level 1 — Functional Decomposition of Core Subsystems"
    )

    # -------------------------------------------------------------------------
    # SLIDE 11: System Design — Class & Sequence Diagrams
    # -------------------------------------------------------------------------
    builder.slide_count += 1
    slide11 = prs.slides.add_slide(builder.blank_layout)
    builder.add_header(slide11, "10. Object-Oriented Modeling", "Object-Oriented Design: Class & Sequence Diagrams")

    diag_class = os.path.join("diagrams", "class_diagram.png")
    builder.add_image_panel(
        slide11, Inches(0.8), Inches(1.6), Inches(5.66), Inches(5.2),
        diag_class, caption="Figure 5: High-Cohesion Domain Class Model with Encapsulation"
    )

    diag_seq = os.path.join("diagrams", "sequence_diagram_readiness.png")
    builder.add_image_panel(
        slide11, Inches(6.86), Inches(1.6), Inches(5.66), Inches(5.2),
        diag_seq, caption="Figure 6: Sequence Diagram — Document Readiness Multimodal Verification"
    )

    # -------------------------------------------------------------------------
    # SLIDE 12: Implementation & Cloud Deployment Architecture
    # -------------------------------------------------------------------------
    builder.slide_count += 1
    slide12 = prs.slides.add_slide(builder.blank_layout)
    builder.add_header(slide12, "11. Implementation & Cloud Ops", "Production Deployment Architecture on Render")

    builder.add_card(
        slide12, Inches(0.8), Inches(1.6), Inches(5.66), Inches(2.6),
        title="Production Environment Specification",
        items=[
            ("Hosting Platform", "Render Cloud Web Services (Ubuntu Linux Container)."),
            ("Python Runtime", "Python 3.11.9 (pinned in .python-version)."),
            ("WSGI Web Server", "Gunicorn 22.0.0 with 1 worker and 4 threads (--timeout 180)."),
            ("CI/CD Pipeline", "Automated deployment webhook on Git push to origin/master branch."),
            ("Container Entrypoint", "Root app.py multi-path resolution ensuring zero chdir errors.")
        ]
    )

    builder.add_card(
        slide12, Inches(6.86), Inches(1.6), Inches(5.66), Inches(2.6),
        title="⚡ Critical Optimization: 17x Startup Boost",
        items=[
            ("Initial Problem", "Synchronous import of PyTorch & Sentence-Transformers on Render free-tier (0.1 CPU) took >90s, triggering port scan timeout ('No open ports detected')."),
            ("Engineering Fix", "Lazy-loaded SentenceTransformer & ChromaDB inside _get_embedder() and init_vector_store() rather than module root."),
            ("Latency Impact", "Import time plummeted from 12.8s down to 0.73s (17x faster)."),
            ("Live Status", "Gunicorn opens port in <2s; Render immediately detects port and sets service Live.")
        ],
        border_color=GREEN_SUCCESS
    )

    # Deployment Diagram at bottom
    diag_dep = os.path.join("diagrams", "component_and_deployment_diagrams.png")
    builder.add_image_panel(
        slide12, Inches(0.8), Inches(4.35), Inches(11.733), Inches(2.55),
        diag_dep, caption="Figure: Production Render Cloud Deployment & Multi-Threading Architecture"
    )

    # -------------------------------------------------------------------------
    # SLIDE 13: System Testing & Quality Assurance
    # -------------------------------------------------------------------------
    builder.slide_count += 1
    slide13 = prs.slides.add_slide(builder.blank_layout)
    builder.add_header(slide13, "12. Quality Assurance", "Automated Testing Framework & 40-Scenario Benchmark")

    # Table of Test Suites
    headers_t = ["Test Suite / Module", "Test Focus & Coverage Scope", "Executed Cases", "Pass Rate", "Status"]
    rows_t = [
        ["test_service_matching.py", "Intent recognition, Action discrimination, Anti-hallucination", "43", "100%", "PASS"],
        ["test_readiness.py", "Document parsing, Gemini OCR, Blur detection, Expiry audit", "20", "100%", "PASS"],
        ["test_eligibility.py", "Deterministic rule evaluation, Dynamic schemas, Disqualification", "19", "100%", "PASS"],
        ["test_redact.py", "PII redaction (Aadhaar, PAN, phone numbers, emails)", "14", "100%", "PASS"],
        ["test_rag.py & test_app.py", "Vector retrieval, Flask routing, API endpoints, Auth", "40", "100%", "PASS"],
        ["TOTAL AUTOMATION SUITE", "Comprehensive unit, integration, security, and regression tests", "136", "100%", "PASS"]
    ]
    builder.add_table_data(slide13, Inches(0.8), Inches(1.6), Inches(11.733), Inches(2.6), headers_t, rows_t)

    # Benchmark Summary
    builder.add_card(
        slide13, Inches(0.8), Inches(4.4), Inches(5.66), Inches(2.5),
        title="Official 40-Scenario Benchmark (benchmark_40_results.csv)",
        items=[
            ("Multi-Service Sequencing", "Handles complex inter-state migration across Aadhaar, Voter, DL, Ration."),
            ("Negative Testing", "Refuses buying private land, missile fabrication, and home baking."),
            ("Bribery & Fraud Refusal", "Zero tolerance for corruption; directs to CPGRAMS anti-corruption vigilance."),
            ("Average Execution Latency", "Evaluates full intent match and civic advisory in <0.05 seconds.")
        ]
    )

    builder.add_card(
        slide13, Inches(6.86), Inches(4.4), Inches(5.66), Inches(2.5),
        title="IEEE 829 Standard Compliance & Test Methodology",
        items=[
            ("Framework Used", "Python standard unittest test runner combined with Flask TestClient."),
            ("Deterministic Assertions", "Status code assertions (200, 400, 404) and boolean grounded flags."),
            ("Regression Discipline", "Master test suite executed before every Git push and cloud deployment."),
            ("Zero Failure Policy", "100% pass rate achieved across all 136 automated test cases.")
        ]
    )

    # -------------------------------------------------------------------------
    # SLIDE 14: Laboratory Milestones & Peer Defect Remediation
    # -------------------------------------------------------------------------
    builder.slide_count += 1
    slide14 = prs.slides.add_slide(builder.blank_layout)
    builder.add_header(slide14, "13. Iterative Engineering", "Laboratory Milestone Audits & Peer Defect Remediation Log")

    headers_d = ["Milestone Defect Identified", "Root Cause Analysis", "Engineering Remediation Implemented", "Status"]
    rows_d = [
        ["1. Initial Form Overload", "Prototype presented 20+ questions simultaneously, causing citizen fatigue.", "Refactored eligibility.py with dynamic category schemas (4–5 questions only).", "PASS"],
        ["2. Over-Optimistic Expectation", "Citizens confused 'eligible' with guaranteed statutory government approval.", "Added prominent 'Potentially Eligible' badge and statutory non-guarantee notices.", "PASS"],
        ["3. Expired Document Blindspot", "Early OCR accepted old certificates without checking expiration validity.", "Integrated regex timestamp extractor comparing validity against datetime.now().", "PASS"],
        ["4. Cloud Port Scan Timeout", "Heavy PyTorch/SentenceTransformers imports took >90s on Render CPU.", "Implemented lazy-loading in utils/rag.py; boot latency dropped to 0.73s (17x boost).", "PASS"],
        ["5. Image Binary Decoding Bug", "Typo extract_text_from_file caused raw binary PNG bytes to decode as text.", "Re-wired to extract_uploaded_text with Gemini Vision OCR; verified on real Aadhaar.", "PASS"]
    ]
    builder.add_table_data(slide14, Inches(0.8), Inches(1.6), Inches(11.733), Inches(4.2), headers_d, rows_d)

    builder.add_card(
        slide14, Inches(0.8), Inches(6.0), Inches(11.733), Inches(0.9),
        title="",
        items=[
            ("Iterative Software Quality Lesson", "Through continuous peer feedback and rigorous testing, all 5 architectural defects were successfully identified, remediated, and validated with regression tests.")
        ],
        bg_color=RGBColor(240, 248, 255),
        border_color=NAVY_LIGHT
    )

    # -------------------------------------------------------------------------
    # SLIDE 15: Quantitative Results & Key Performance Indicators
    # -------------------------------------------------------------------------
    builder.slide_count += 1
    slide15 = prs.slides.add_slide(builder.blank_layout)
    builder.add_header(slide15, "14. Evaluation & Impact", "Demonstrated Quantitative Performance & Key Metrics")

    # 4 KPI Stat Boxes across top
    builder.add_stat_box(slide15, Inches(0.8), Inches(1.6), Inches(2.7), Inches(1.6), "226+", "Government Services", "Central & State Catalog")
    builder.add_stat_box(slide15, Inches(3.8), Inches(1.6), Inches(2.7), Inches(1.6), "136 / 136", "Automated Tests", "100% Pass Rate (unittest)")
    builder.add_stat_box(slide15, Inches(6.8), Inches(1.6), Inches(2.7), Inches(1.6), "0.73 sec", "Cloud Boot Latency", "17x Startup Speedup")
    builder.add_stat_box(slide15, Inches(9.8), Inches(1.6), Inches(2.7), Inches(1.6), "100%", "PII Masking Precision", "Aadhaar, PAN & Mobile")

    # Lower comparison cards
    builder.add_card(
        slide15, Inches(0.8), Inches(3.4), Inches(5.66), Inches(3.5),
        title="Computational & Retrieval Performance",
        items=[
            ("Rule-Based Matching Speed", "Intent classification & deterministic matching executes in <0.02 seconds."),
            ("Vector Semantic Search", "ChromaDB LaBSE vector search completes in <0.5 seconds on CPU."),
            ("Multilingual Support", "10 major Indian languages (English, Hindi, Punjabi, Bengali, Marathi, Tamil, Telugu, Gujarati, Kannada, Odia)."),
            ("Document OCR Processing", "Accurate Hindi & English text extraction from Aadhaar/PAN cards in <2.0 seconds.")
        ]
    )

    builder.add_card(
        slide15, Inches(6.86), Inches(3.4), Inches(5.66), Inches(3.5),
        title="Social Impact & Governance Value",
        items=[
            ("Eradicating Middlemen", "Directly saves rural and low-income citizens ₹500–₹2,000 per application."),
            ("Reducing Office Queues", "Pre-submission readiness checks reduce counter rejections by an estimated 40%+."),
            ("Democratic Civic Access", "Enables marginalized and non-English literate citizens to claim entitlements."),
            ("Open Source & Scalable", "Modular Python Flask architecture capable of running on low-cost cloud infrastructure.")
        ]
    )

    # -------------------------------------------------------------------------
    # SLIDE 16: Future Enhancements & Conclusion
    # -------------------------------------------------------------------------
    builder.slide_count += 1
    slide16 = prs.slides.add_slide(builder.blank_layout)
    builder.add_header(slide16, "15. Roadmap & Defense Conclusion", "Future Technical Roadmap & Conclusion")

    builder.add_card(
        slide16, Inches(0.8), Inches(1.6), Inches(3.64), Inches(3.2),
        title="🎙️ Voice-First IVR Gateway",
        items=[
            ("Rural Telephony", "Interactive Voice Response (IVR) integration over standard GSM phone calls."),
            ("Zero Smartphone Needed", "Allows citizens without internet or smartphones to query schemes via simple phone call."),
            ("Local Dialect Speech", "Integration with Bhashini models for regional dialects.")
        ]
    )

    builder.add_card(
        slide16, Inches(4.84), Inches(1.6), Inches(3.64), Inches(3.2),
        title="📱 WhatsApp & Telegram Bot",
        items=[
            ("Conversational Channels", "Deployment as a verified WhatsApp Business conversational bot."),
            ("Photo Verification in Chat", "Citizen snaps photo of document in WhatsApp $\rightarrow$ receives instant OCR checklist audit."),
            ("Zero App Install", "Eliminates barrier of opening browser or installing new mobile apps.")
        ]
    )

    builder.add_card(
        slide16, Inches(8.88), Inches(1.6), Inches(3.64), Inches(3.2),
        title="📂 DigiLocker Automated Pull",
        items=[
            ("Statutory Integration", "Direct API integration with National DigiLocker gateway."),
            ("One-Click Fetching", "Citizen authenticates via OTP to auto-fetch verified digital driving license and marksheets."),
            ("Tamper-Proof Verification", "Verifies digital signatures on issued documents automatically.")
        ]
    )

    # Final Academic Conclusion Card
    builder.add_card(
        slide16, Inches(0.8), Inches(5.0), Inches(11.733), Inches(1.9),
        title="Project Defense Conclusion",
        items=[
            ("Academic Sign-Off", "BharatAssist successfully demonstrates how hybrid AI—combining deterministic rule validation, semantic vector retrieval, multimodal OCR diagnostics, and strict privacy safeguards—can transform Indian digital governance into an accessible, corruption-free reality."),
            ("Candidate Acknowledgments", "Candidate: Lehar Arora (Roll: 1024030419)  •  Thapar Institute of Engineering & Technology"),
            ("Oral Defense Invitation", "Thank you to the evaluation committee. We welcome your questions, critique, and discussion.")
        ],
        bg_color=RGBColor(245, 248, 255),
        border_color=NAVY_DARK,
        title_color=NAVY_DARK
    )

    # Save presentation
    builder.prs.save(builder.output_path)
    print(f"SUCCESS: Generated 16 professional slides saved to {builder.output_path}")

if __name__ == '__main__':
    build_all_slides()
