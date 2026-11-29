"""
Generate 12 professional, realistic software engineering diagrams for BharatAssist
in PNG format using Pillow (Draw.io / StarUML quality, crisp vector-like rendering).
"""

import os
from PIL import Image, ImageDraw, ImageFont

DIAG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "diagrams")
os.makedirs(DIAG_DIR, exist_ok=True)

# Fonts
FONT_REGULAR = "C:/Windows/Fonts/segoeui.ttf"
FONT_BOLD = "C:/Windows/Fonts/segoeuib.ttf"
FONT_MONO = "C:/Windows/Fonts/consola.ttf"

def get_font(size=14, bold=False, mono=False):
    try:
        if mono:
            return ImageFont.truetype(FONT_MONO, size)
        if bold:
            return ImageFont.truetype(FONT_BOLD, size)
        return ImageFont.truetype(FONT_REGULAR, size)
    except:
        return ImageFont.load_default()

def draw_arrow(draw, start, end, color="#2B547E", width=2, arrow_size=8, dashed=False):
    x1, y1 = start
    x2, y2 = end
    if dashed:
        # draw dashed line
        import math
        dist = math.hypot(x2 - x1, y2 - y1)
        if dist == 0: return
        dx = (x2 - x1) / dist
        dy = (y2 - y1) / dist
        curr = 0
        dash_len = 6
        while curr < dist:
            sx = x1 + dx * curr
            sy = y1 + dy * curr
            ex = x1 + dx * min(curr + dash_len, dist)
            ey = y1 + dy * min(curr + dash_len, dist)
            draw.line([(sx, sy), (ex, ey)], fill=color, width=width)
            curr += dash_len * 2
    else:
        draw.line([start, end], fill=color, width=width)
    
    # Arrow head at end
    import math
    angle = math.atan2(y2 - y1, x2 - x1)
    ax1 = x2 - arrow_size * math.cos(angle - math.pi / 6)
    ay1 = y2 - arrow_size * math.sin(angle - math.pi / 6)
    ax2 = x2 - arrow_size * math.cos(angle + math.pi / 6)
    ay2 = y2 - arrow_size * math.sin(angle + math.pi / 6)
    draw.polygon([(x2, y2), (ax1, ay1), (ax2, ay2)], fill=color)

def draw_card(draw, box, title, lines=None, fill="#EBF2FA", outline="#2B547E", header_fill="#1B365D", text_color="#111111", radius=8):
    x1, y1, x2, y2 = box
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=2)
    if header_fill:
        # Header banner
        header_h = 32
        draw.rounded_rectangle([x1, y1, x2, y1 + header_h], radius=radius, fill=header_fill)
        draw.rectangle([x1, y1 + header_h - radius, x2, y1 + header_h], fill=header_fill)
        font_h = get_font(13, bold=True)
        draw.text((x1 + 12, y1 + 7), title, fill="#FFFFFF", font=font_h)
        cur_y = y1 + header_h + 8
    else:
        font_h = get_font(13, bold=True)
        draw.text((x1 + 12, y1 + 8), title, fill=outline, font=font_h)
        cur_y = y1 + 30

    if lines:
        font_body = get_font(11, bold=False)
        for l in lines:
            draw.text((x1 + 12, cur_y), l, fill=text_color, font=font_body)
            cur_y += 18

def draw_oval(draw, box, text, fill="#FFFFFF", outline="#1B365D", width=2):
    draw.ellipse(box, fill=fill, outline=outline, width=width)
    font = get_font(12, bold=True)
    # text center
    x1, y1, x2, y2 = box
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    # multiline
    lines = text.split("\n")
    tot_h = len(lines) * 16
    sy = cy - tot_h / 2
    for line in lines:
        w = len(line) * 6.5
        draw.text((cx - w / 2, sy), line, fill=outline, font=font)
        sy += 16

def draw_actor(draw, pos, label):
    x, y = pos
    outline = "#1B365D"
    # head
    draw.ellipse([x - 12, y - 24, x + 12, y], fill="#EBF2FA", outline=outline, width=2)
    # body
    draw.line([(x, y), (x, y + 28)], fill=outline, width=2)
    # arms
    draw.line([(x - 20, y + 10), (x + 20, y + 10)], fill=outline, width=2)
    # legs
    draw.line([(x, y + 28), (x - 16, y + 54)], fill=outline, width=2)
    draw.line([(x, y + 28), (x + 16, y + 54)], fill=outline, width=2)
    # label
    font = get_font(12, bold=True)
    w = len(label) * 6.5
    draw.text((x - w / 2, y + 60), label, fill=outline, font=font)

# ====================================================================
# 1. USE CASE DIAGRAM
# ====================================================================
def generate_use_case_diagram():
    img = Image.new("RGB", (1200, 750), "#FFFFFF")
    draw = ImageDraw.Draw(img)

    # Title Banner
    draw.rectangle([0, 0, 1200, 50], fill="#1B365D")
    draw.text((30, 12), "Figure 2.1: Unified UML Use Case Diagram - BharatAssist Platform", fill="#FFFFFF", font=get_font(18, bold=True))

    # Boundary Box (System)
    draw.rounded_rectangle([250, 70, 950, 710], radius=12, fill="#F9FBFC", outline="#1B365D", width=2)
    draw.text((270, 85), "System Boundary: BharatAssist Welfare & Civic Portal", fill="#1B365D", font=get_font(14, bold=True))

    # Actors
    draw_actor(draw, (120, 240), "Citizen / Beneficiary")
    draw_actor(draw, (120, 500), "CSC Operator / VLE")
    draw_actor(draw, (1080, 360), "Google Gemini AI\n& OCR Service")

    # Use Cases (Ovals)
    use_cases = [
        ((350, 120, 580, 180), "UC-01: Citizen Login &\nProfile Management"),
        ((620, 120, 850, 180), "UC-02: Grounded Civic\nRAG AI Search"),
        ((350, 210, 580, 270), "UC-03: Dynamic Scheme\nEligibility Check"),
        ((620, 210, 850, 270), "UC-04: Compare Multiple\nEligible Schemes"),
        ((350, 310, 580, 370), "UC-05: Document Readiness\n& Status Checklist"),
        ((620, 310, 850, 370), "UC-06: Document OCR &\nQuality Verification"),
        ((480, 410, 720, 470), "UC-07: Automated Citizen\nPII Masking Shield"),
        ((350, 510, 580, 570), "UC-08: Download / Print\nPaper Checklist"),
        ((620, 510, 850, 570), "UC-09: Voice Query &\nAudio Guidance"),
        ((480, 610, 720, 670), "UC-10: Statutory Disclaimer\n& Verification Notice")
    ]

    for box, text in use_cases:
        draw_oval(draw, box, text, fill="#FFFFFF", outline="#2B547E", width=2)

    # Actor Connections
    # Citizen to Use Cases
    for end_pt in [(350, 150), (620, 150), (350, 240), (350, 340), (350, 540), (620, 540)]:
        draw_arrow(draw, (180, 260), end_pt, color="#2B547E", width=1, arrow_size=6)

    # CSC Operator to Use Cases
    for end_pt in [(350, 150), (350, 240), (620, 240), (350, 340), (620, 340), (350, 540)]:
        draw_arrow(draw, (180, 520), end_pt, color="#2B547E", width=1, arrow_size=6)

    # External AI to UC-02, UC-06, UC-09
    for end_pt in [(850, 150), (850, 340), (850, 540)]:
        draw_arrow(draw, (1020, 370), end_pt, color="#C0392B", width=1, arrow_size=6)

    # Include/Extend Relations (Dashed)
    draw_arrow(draw, (580, 240), (620, 240), color="#117A65", width=1, dashed=True)
    draw.text((585, 222), "<<extend>>", fill="#117A65", font=get_font(9, bold=True))

    draw_arrow(draw, (735, 370), (600, 410), color="#1B365D", width=1, dashed=True)
    draw.text((670, 395), "<<include>>", fill="#1B365D", font=get_font(9, bold=True))

    draw_arrow(draw, (465, 270), (550, 610), color="#1B365D", width=1, dashed=True)
    draw.text((515, 580), "<<include>>", fill="#1B365D", font=get_font(9, bold=True))

    img.save(os.path.join(DIAG_DIR, "use_case_diagram.png"))
    print("Generated: use_case_diagram.png")

# ====================================================================
# 2. ACTIVITY & SWIMLANE DIAGRAM
# ====================================================================
def generate_activity_swimlane():
    img = Image.new("RGB", (1200, 750), "#FFFFFF")
    draw = ImageDraw.Draw(img)

    # Title Banner
    draw.rectangle([0, 0, 1200, 50], fill="#1B365D")
    draw.text((30, 12), "Figure 2.2: Activity Diagram with 4 Architectural Swimlanes", fill="#FFFFFF", font=get_font(18, bold=True))

    # 4 Swimlanes
    col_w = 285
    start_x = 30
    lanes = [
        ("Citizen (Web Client)", "#EBF2FA"),
        ("Flask Controller (Backend)", "#F0F4F8"),
        ("RAG Engine & Gemini AI", "#E8F8F5"),
        ("SQLite & ChromaDB (Store)", "#FEF9E7")
    ]

    for idx, (title, bg) in enumerate(lanes):
        lx = start_x + idx * col_w
        draw.rectangle([lx, 70, lx + col_w, 710], fill=bg, outline="#BDC3C7", width=1)
        draw.rectangle([lx, 70, lx + col_w, 105], fill="#1B365D")
        draw.text((lx + 20, 80), title, fill="#FFFFFF", font=get_font(13, bold=True))

    # Activity Nodes
    # 1. Start Node in Lane 0
    draw.ellipse([140, 125, 170, 155], fill="#1B365D")
    draw.text((120, 160), "Start / Login", fill="#1B365D", font=get_font(11, bold=True))

    # Node: Submit Inquiry / Select Category
    draw_card(draw, [65, 200, 245, 255], "1. Submit Query / Profile", ["Input Age, Income, State", "or Ask Civic Question"], fill="#FFFFFF", outline="#2B547E", header_fill=None)
    draw_arrow(draw, (155, 155), (155, 200), color="#1B365D", width=2)

    # Arrow from Lane 0 to Lane 1
    draw_arrow(draw, (245, 227), (355, 227), color="#1B365D", width=2)

    # Node: Lane 1 (PII Sanitization)
    draw_card(draw, [355, 200, 565, 255], "2. PII Redaction Filter", ["Mask Aadhaar (12 digits)", "Mask PAN (10 chars)"], fill="#FFFFFF", outline="#C0392B", header_fill=None)

    # Decision Diamond in Lane 1: Scheme Discovery vs General Query
    draw.polygon([(460, 290), (510, 325), (460, 360), (410, 325)], fill="#FDEDEC", outline="#C0392B", width=2)
    draw.text((435, 318), "Action?", fill="#C0392B", font=get_font(10, bold=True))
    draw_arrow(draw, (460, 255), (460, 290), color="#1B365D", width=2)

    # Branch A: Eligibility Check -> to Lane 3 (SQLite)
    draw.text((515, 310), "[Eligibility]", fill="#1B365D", font=get_font(10, bold=True))
    draw_arrow(draw, (510, 325), (925, 325), color="#1B365D", width=2)
    draw_card(draw, [925, 300, 1135, 355], "3a. SQLite Matcher", ["Query 226 Schemes", "Filter Age, Income, Land"], fill="#FFFFFF", outline="#2980B9", header_fill=None)

    # Branch B: RAG Search -> to Lane 2 (ChromaDB + Gemini)
    draw.text((425, 365), "[Civic Q&A]", fill="#117A65", font=get_font(10, bold=True))
    draw_arrow(draw, (460, 360), (460, 420), color="#117A65", width=2)
    draw_arrow(draw, (460, 420), (635, 420), color="#117A65", width=2)
    draw_card(draw, [635, 395, 845, 450], "3b. ChromaDB & Gemini", ["Top-k Vector Embedding", "Grounded LLM Synthesis"], fill="#FFFFFF", outline="#117A65", header_fill=None)

    # Merge in Lane 1
    draw_card(draw, [355, 480, 565, 535], "4. Format Response", ["Potentially Eligible Badge", "Attach Legal Disclaimer"], fill="#FFFFFF", outline="#2B547E", header_fill=None)
    draw_arrow(draw, (925, 355), (565, 495), color="#1B365D", width=2)
    draw_arrow(draw, (740, 450), (565, 510), color="#117A65", width=2)

    # Send to Citizen Lane 0
    draw_arrow(draw, (355, 510), (245, 510), color="#1B365D", width=2)
    draw_card(draw, [65, 480, 245, 545], "5. Review Schemes & Docs", ["Compare Side-by-Side", "Select Scheme Checklist"], fill="#FFFFFF", outline="#2B547E", header_fill=None)

    # Document Verification flow
    draw_arrow(draw, (155, 545), (155, 590), color="#1B365D", width=2)
    draw_card(draw, [65, 590, 245, 650], "6. Upload & Readiness", ["Scan Expiry & Blurry Check", "Print Checklist Slip"], fill="#FFFFFF", outline="#117A65", header_fill=None)

    # Final End Node in Lane 0
    draw.ellipse([135, 675, 175, 715], fill="#FFFFFF", outline="#1B365D", width=3)
    draw.ellipse([142, 682, 168, 708], fill="#1B365D")
    draw_arrow(draw, (155, 650), (155, 675), color="#1B365D", width=2)

    img.save(os.path.join(DIAG_DIR, "activity_swimlane_diagram.png"))
    print("Generated: activity_swimlane_diagram.png")

# ====================================================================
# 3. DFD LEVEL 0 (CONTEXT DIAGRAM)
# ====================================================================
def generate_dfd_level_0():
    img = Image.new("RGB", (1100, 600), "#FFFFFF")
    draw = ImageDraw.Draw(img)

    draw.rectangle([0, 0, 1100, 50], fill="#1B365D")
    draw.text((30, 12), "Figure 2.3: DFD Level 0 - Context Diagram (BharatAssist)", fill="#FFFFFF", font=get_font(18, bold=True))

    # External Entity: Citizen / Beneficiary
    draw_card(draw, [60, 220, 260, 360], "Citizen / Beneficiary", 
              ["- Demographic Profile", "- Scheme Search Queries", "- Document Uploads", "- Comparison Requests"], 
              fill="#EBF2FA", outline="#1B365D", header_fill="#1B365D")

    # Central Process: 0.0 BharatAssist Platform
    cx, cy = 550, 290
    draw.ellipse([cx - 150, cy - 120, cx + 150, cy + 120], fill="#F4F6F9", outline="#1B365D", width=3)
    draw.text((cx - 85, cy - 40), "PROCESS 0.0", fill="#C0392B", font=get_font(15, bold=True))
    draw.text((cx - 95, cy - 15), "BHARATASSIST", fill="#1B365D", font=get_font(20, bold=True))
    draw.text((cx - 125, cy + 15), "AI Civic Welfare Platform", fill="#555555", font=get_font(14, bold=True))

    # External Entity: Google Gemini AI Cloud
    draw_card(draw, [840, 120, 1040, 250], "External AI Services", 
              ["- Google Gemini 1.5/2.0", "- Gemini Vision OCR", "- Neural TTS Voices"], 
              fill="#FDEDEC", outline="#C0392B", header_fill="#C0392B")

    # External Entity: State / Central Portals
    draw_card(draw, [840, 330, 1040, 460], "Government Portals", 
              ["- PM-KISAN, PMAY, NSP", "- National Scholarship", "- Digital Seva Kendra"], 
              fill="#E8F8F5", outline="#117A65", header_fill="#117A65")

    # Data Flows (Arrows & Labels)
    # Citizen -> Process 0.0
    draw_arrow(draw, (260, 260), (400, 260), color="#1B365D", width=2)
    draw.text((275, 240), "Demographics, Queries, Scans", fill="#1B365D", font=get_font(11, bold=True))

    # Process 0.0 -> Citizen
    draw_arrow(draw, (400, 320), (260, 320), color="#117A65", width=2)
    draw.text((270, 328), "Eligible Schemes, Checklist, Answers", fill="#117A65", font=get_font(11, bold=True))

    # Process 0.0 -> AI
    draw_arrow(draw, (670, 230), (840, 180), color="#C0392B", width=2)
    draw.text((680, 185), "Sanitized Prompts & Scans", fill="#C0392B", font=get_font(10, bold=True))

    # AI -> Process 0.0
    draw_arrow(draw, (840, 210), (670, 260), color="#C0392B", width=2)
    draw.text((690, 255), "Synthesized AI Context & OCR", fill="#C0392B", font=get_font(10, bold=True))

    # Process 0.0 -> Govt Portals
    draw_arrow(draw, (680, 330), (840, 380), color="#117A65", width=2)
    draw.text((690, 375), "Direct Official Redirection", fill="#117A65", font=get_font(10, bold=True))

    img.save(os.path.join(DIAG_DIR, "dfd_level_0.png"))
    print("Generated: dfd_level_0.png")

# ====================================================================
# 4. DFD LEVEL 1 (SYSTEM DECOMPOSITION)
# ====================================================================
def generate_dfd_level_1():
    img = Image.new("RGB", (1200, 750), "#FFFFFF")
    draw = ImageDraw.Draw(img)

    draw.rectangle([0, 0, 1200, 50], fill="#1B365D")
    draw.text((30, 12), "Figure 2.4: DFD Level 1 - System Decomposition Diagram", fill="#FFFFFF", font=get_font(18, bold=True))

    # Processes (6 Rounded Process Circles / Rectangles)
    procs = [
        ("1.0 Citizen Auth\n& Profile Mgr", (350, 80, 520, 150)),
        ("2.0 Grounded RAG\nCivic Query", (700, 80, 870, 150)),
        ("3.0 Dynamic Scheme\nEligibility Engine", (350, 260, 520, 330)),
        ("4.0 Document Readiness\n& Verification", (700, 260, 870, 330)),
        ("5.0 PII Masking &\nPrivacy Shield", (525, 440, 695, 510)),
        ("6.0 Printable Document\nChecklist Generator", (525, 600, 695, 670))
    ]

    for title, box in procs:
        draw.rounded_rectangle(box, radius=16, fill="#EBF2FA", outline="#1B365D", width=2)
        font = get_font(12, bold=True)
        lines = title.split("\n")
        x1, y1, x2, y2 = box
        draw.text((x1 + 15, y1 + 18), lines[0], fill="#1B365D", font=font)
        draw.text((x1 + 15, y1 + 38), lines[1], fill="#555555", font=get_font(11))

    # Data Stores (Double Horizontal Lines)
    stores = [
        ("D1: Citizen Profiles DB", (50, 100, 240, 140)),
        ("D2: 226 Services Catalog DB", (50, 280, 240, 320)),
        ("D3: ChromaDB Vector Embeddings", (950, 100, 1140, 140)),
        ("D4: Document Cache & Checklists", (950, 280, 1140, 320))
    ]

    for name, (x1, y1, x2, y2) in stores:
        draw.line([(x1, y1), (x2, y1)], fill="#2980B9", width=2)
        draw.line([(x1, y2), (x2, y2)], fill="#2980B9", width=2)
        draw.rectangle([x1, y1, x2, y2], fill="#EBF4F8")
        draw.text((x1 + 10, y1 + 10), name, fill="#1B365D", font=get_font(11, bold=True))

    # Interconnecting Data Flows
    draw_arrow(draw, (240, 120), (350, 120), color="#1B365D", width=2)
    draw.text((250, 102), "Read/Write User", fill="#1B365D", font=get_font(9))

    draw_arrow(draw, (240, 300), (350, 300), color="#1B365D", width=2)
    draw.text((250, 282), "Fetch Criteria", fill="#1B365D", font=get_font(9))

    draw_arrow(draw, (700, 120), (950, 120), color="#117A65", width=2)
    draw.text((880, 102), "Vector Match", fill="#117A65", font=get_font(9))

    draw_arrow(draw, (870, 300), (950, 300), color="#2980B9", width=2)
    draw.text((880, 282), "Save Checklist", fill="#2980B9", font=get_font(9))

    draw_arrow(draw, (435, 150), (435, 260), color="#1B365D", width=2)
    draw.text((440, 200), "Profile Demographics", fill="#1B365D", font=get_font(9))

    draw_arrow(draw, (435, 330), (530, 440), color="#1B365D", width=2)
    draw_arrow(draw, (785, 330), (690, 440), color="#1B365D", width=2)
    draw.text((580, 400), "Sanitize Sensitive Data", fill="#C0392B", font=get_font(9, bold=True))

    draw_arrow(draw, (610, 510), (610, 600), color="#117A65", width=2)
    draw.text((620, 550), "Generate Print Ready Payload", fill="#117A65", font=get_font(9))

    img.save(os.path.join(DIAG_DIR, "dfd_level_1.png"))
    print("Generated: dfd_level_1.png")

# ====================================================================
# 5. DFD LEVEL 2 (ELIGIBILITY & READINESS SUBPROCESSES)
# ====================================================================
def generate_dfd_level_2():
    img = Image.new("RGB", (1200, 750), "#FFFFFF")
    draw = ImageDraw.Draw(img)

    draw.rectangle([0, 0, 1200, 50], fill="#1B365D")
    draw.text((30, 12), "Figure 2.5: DFD Level 2 - Detailed Eligibility & Document Readiness Subprocesses", fill="#FFFFFF", font=get_font(18, bold=True))

    # Subsystem A: Process 3.0 Subprocesses
    draw.rounded_rectangle([30, 70, 580, 710], radius=10, fill="#F9FBFC", outline="#1B365D", width=2)
    draw.text((50, 85), "Subsystem 3.0: Smart Eligibility Decomposition", fill="#1B365D", font=get_font(14, bold=True))

    p3_nodes = [
        ("3.1 Dynamic Questionnaire Filter", (70, 130, 310, 190), "Loads Category-specific Schema"),
        ("3.2 Criteria & Constraint Matcher", (70, 230, 310, 290), "Evaluates Age, Income, Land Limits"),
        ("3.3 Disqualification Reasoner", (70, 330, 310, 390), "Generates Explicit Rejection Explanations"),
        ("3.4 Multi-Scheme Comparison Matrix", (70, 430, 310, 490), "Assembles Side-by-Side Scheme View"),
        ("3.5 Statutory Notice Appender", (70, 530, 310, 590), "Appends 'Potentially Eligible' Notice")
    ]
    for title, box, desc in p3_nodes:
        draw_card(draw, box, title, [desc], fill="#FFFFFF", outline="#2B547E", header_fill=None)

    for i in range(len(p3_nodes) - 1):
        draw_arrow(draw, (190, p3_nodes[i][1][3]), (190, p3_nodes[i+1][1][1]), color="#1B365D", width=2)

    # Subsystem B: Process 4.0 Subprocesses
    draw.rounded_rectangle([620, 70, 1170, 710], radius=10, fill="#F9FBFC", outline="#C0392B", width=2)
    draw.text((640, 85), "Subsystem 4.0: Document Readiness Decomposition", fill="#C0392B", font=get_font(14, bold=True))

    p4_nodes = [
        ("4.1 Payload Security & Size Validator", (660, 130, 900, 190), "Enforces 10MB Limit & MIME Check"),
        ("4.2 OCR Text & Token Extraction", (660, 230, 900, 290), "Gemini Vision & PyPDF Text Parsing"),
        ("4.3 Temporal Date & Expiry Parser", (660, 330, 900, 390), "Compares Validity with datetime.now()"),
        ("4.4 Name Consistency Matcher", (660, 430, 900, 490), "Validates Citizen Name vs Certificate"),
        ("4.5 Readiness Score Calculator", (660, 530, 900, 590), "Computes Ready/Partial/Not Ready %")
    ]
    for title, box, desc in p4_nodes:
        draw_card(draw, box, title, [desc], fill="#FFFFFF", outline="#C0392B", header_fill=None)

    for i in range(len(p4_nodes) - 1):
        draw_arrow(draw, (780, p4_nodes[i][1][3]), (780, p4_nodes[i+1][1][1]), color="#C0392B", width=2)

    img.save(os.path.join(DIAG_DIR, "dfd_level_2_eligibility_readiness.png"))
    print("Generated: dfd_level_2_eligibility_readiness.png")

# ====================================================================
# 6. UML CLASS DIAGRAM
# ====================================================================
def generate_class_diagram():
    img = Image.new("RGB", (1200, 780), "#FFFFFF")
    draw = ImageDraw.Draw(img)

    draw.rectangle([0, 0, 1200, 50], fill="#1B365D")
    draw.text((30, 12), "Figure 3.1: Complete UML Class Diagram (Domain & Controller Entities)", fill="#FFFFFF", font=get_font(18, bold=True))

    # Class 1: GovernmentService
    c1_lines = [
        "- id: int",
        "- name: string",
        "- category: string",
        "- state: string",
        "- criteria_json: string",
        "- benefits: string",
        "- required_docs: string",
        "- portal_url: string",
        "- last_verified: date",
        "-----------------------------",
        "+ get_details(): dict",
        "+ get_doc_checklist(): list",
        "+ matches_category(cat): bool"
    ]
    draw_card(draw, [50, 80, 320, 370], "GovernmentService", c1_lines, fill="#FFFFFF", outline="#1B365D", header_fill="#1B365D")

    # Class 2: CitizenProfile
    c2_lines = [
        "- user_id: int",
        "- full_name: string",
        "- age: int",
        "- state: string",
        "- district: string",
        "- annual_income: float",
        "- occupation: string",
        "- land_holding_ha: float",
        "- is_student: bool",
        "- is_farmer: bool",
        "-----------------------------",
        "+ validate_profile(): bool",
        "+ to_dict(): dict",
        "+ get_age_group(): string"
    ]
    draw_card(draw, [440, 80, 720, 370], "CitizenProfile", c2_lines, fill="#FFFFFF", outline="#1B365D", header_fill="#1B365D")

    # Class 3: SmartEligibilityEvaluator
    c3_lines = [
        "- schema_dict: dict",
        "- disqualifiers: list",
        "- db_connection: SQLite",
        "-----------------------------",
        "+ get_questions(cat, id): list",
        "+ evaluate_profile(prof): dict",
        "+ check_condition(rule, val): bool",
        "+ compare_schemes(ids): list",
        "+ format_disclaimer(): string"
    ]
    draw_card(draw, [50, 440, 340, 710], "SmartEligibilityEvaluator", c3_lines, fill="#FFFFFF", outline="#117A65", header_fill="#117A65")

    # Class 4: DocumentReadinessChecker
    c4_lines = [
        "- ocr_client: GeminiVision",
        "- date_regex: RegexMatcher",
        "- name_comparator: FuzzyMatch",
        "-----------------------------",
        "+ get_service_docs(id): list",
        "+ evaluate_checklist(docs): dict",
        "+ verify_uploaded_file(file): dict",
        "+ check_date_expiry(text): bool",
        "+ check_name_match(p, d): bool"
    ]
    draw_card(draw, [440, 440, 740, 710], "DocumentReadinessChecker", c4_lines, fill="#FFFFFF", outline="#C0392B", header_fill="#C0392B")

    # Class 5: PIIShield
    c5_lines = [
        "- aadhaar_pattern: regex",
        "- pan_pattern: regex",
        "- phone_pattern: regex",
        "-----------------------------",
        "+ redact_aadhaar(text): string",
        "+ redact_pan(text): string",
        "+ redact_all(text): string",
        "+ has_pii(text): bool"
    ]
    draw_card(draw, [840, 440, 1140, 680], "PIIShield (Security)", c5_lines, fill="#FFFFFF", outline="#8E44AD", header_fill="#8E44AD")

    # Class 6: RAGPipeline
    c6_lines = [
        "- embedder: MiniLM-L6-v2",
        "- chroma_collection: ChromaDB",
        "- llm_client: GeminiFlash",
        "-----------------------------",
        "+ search_schemes(query): list",
        "+ generate_grounded_ans(): string"
    ]
    draw_card(draw, [840, 80, 1140, 310], "RAGPipeline", c6_lines, fill="#FFFFFF", outline="#2980B9", header_fill="#2980B9")

    # Associations
    draw_arrow(draw, (320, 220), (440, 220), color="#1B365D", width=2)
    draw.text((345, 200), "1         *", fill="#1B365D", font=get_font(11, bold=True))
    draw.text((340, 225), "qualifies", fill="#555555", font=get_font(9))

    draw_arrow(draw, (185, 370), (185, 440), color="#117A65", width=2)
    draw.text((195, 400), "evaluates", fill="#117A65", font=get_font(10))

    draw_arrow(draw, (580, 370), (580, 440), color="#C0392B", width=2)
    draw.text((590, 400), "verifies", fill="#C0392B", font=get_font(10))

    draw_arrow(draw, (740, 560), (840, 560), color="#8E44AD", width=2)
    draw.text((755, 540), "sanitizes", fill="#8E44AD", font=get_font(10))

    img.save(os.path.join(DIAG_DIR, "class_diagram.png"))
    print("Generated: class_diagram.png")

# ====================================================================
# 7. SEQUENCE DIAGRAMS (2 CASES)
# ====================================================================
def generate_sequence_diagrams():
    # Case 1: Eligibility
    img1 = Image.new("RGB", (1200, 750), "#FFFFFF")
    draw1 = ImageDraw.Draw(img1)
    draw1.rectangle([0, 0, 1200, 50], fill="#1B365D")
    draw1.text((30, 12), "Figure 3.2: Sequence Diagram - Smart Scheme Eligibility Evaluation (Case 1)", fill="#FFFFFF", font=get_font(18, bold=True))

    lifelines1 = [
        ("Citizen (User)", 150),
        ("Browser UI", 380),
        ("Flask Route (/api/evaluate)", 640),
        ("Eligibility Evaluator", 900),
        ("SQLite Database", 1100)
    ]

    for label, x in lifelines1:
        draw_card(draw1, [x - 70, 75, x + 70, 115], label, None, fill="#EBF2FA", outline="#1B365D", header_fill=None)
        draw_arrow(draw1, (x, 115), (x, 700), color="#BDC3C7", width=1, dashed=True)

    # Sequence Messages
    msgs1 = [
        (150, 380, 150, "1. Select Category ('Agriculture')", False),
        (380, 640, 190, "2. GET /api/eligibility/questions?cat=agriculture", False),
        (640, 900, 230, "3. get_dynamic_questions('agriculture')", False),
        (900, 640, 270, "4. Return [Age, Land, Income] schema", True),
        (640, 380, 310, "5. Render dynamic questionnaire form", True),
        (150, 380, 360, "6. Submit Profile (Age:35, Land:2ha, Income:1.5L)", False),
        (380, 640, 410, "7. POST /api/eligibility/evaluate (Profile)", False),
        (640, 900, 460, "8. evaluate_citizen_eligibility(Profile)", False),
        (900, 1100, 500, "9. SELECT * FROM services WHERE category=?", False),
        (1100, 900, 540, "10. Return 226 Service Records", True),
        (900, 640, 600, "11. Return Match Results & 'Potentially Eligible' Notice", True),
        (640, 380, 640, "12. JSON Response with Benefits & Official Links", True),
        (380, 150, 670, "13. Display Scheme Cards & Comparison Matrix", True)
    ]

    for x1, x2, y, text, dashed in msgs1:
        color = "#117A65" if dashed else "#1B365D"
        draw_arrow(draw1, (x1, y), (x2, y), color=color, width=2, dashed=dashed)
        tx = min(x1, x2) + 20
        draw1.text((tx, y - 16), text, fill=color, font=get_font(10, bold=True))

    img1.save(os.path.join(DIAG_DIR, "sequence_diagram_eligibility.png"))
    print("Generated: sequence_diagram_eligibility.png")

    # Case 2: Readiness & PII
    img2 = Image.new("RGB", (1200, 750), "#FFFFFF")
    draw2 = ImageDraw.Draw(img2)
    draw2.rectangle([0, 0, 1200, 50], fill="#1B365D")
    draw2.text((30, 12), "Figure 3.3: Sequence Diagram - Document Readiness Verification & PII Redaction (Case 2)", fill="#FFFFFF", font=get_font(18, bold=True))

    lifelines2 = [
        ("Citizen", 150),
        ("Browser UI", 360),
        ("Flask (/api/upload)", 580),
        ("Readiness Engine", 800),
        ("Gemini Vision OCR", 990),
        ("PII Shield", 1120)
    ]

    for label, x in lifelines2:
        draw_card(draw2, [x - 65, 75, x + 65, 115], label, None, fill="#FDEDEC", outline="#C0392B", header_fill=None)
        draw_arrow(draw2, (x, 115), (x, 700), color="#BDC3C7", width=1, dashed=True)

    msgs2 = [
        (150, 360, 150, "1. Select Document File (Aadhaar Card.jpg)", False),
        (360, 580, 200, "2. POST /api/readiness/upload (Multipart)", False),
        (580, 800, 250, "3. verify_uploaded_document(file, doc_type)", False),
        (800, 990, 300, "4. Extract Text & Key-Value Tokens", False),
        (990, 800, 360, "5. Return Raw OCR Extracted Text", True),
        (800, 1120, 420, "6. sanitize_pii(raw_text)", False),
        (1120, 800, 470, "7. Return Masked String (XXXX-XXXX-1234)", True),
        (800, 800, 520, "8. [Self] check_date_expiry() & check_name()", False),
        (800, 580, 580, "9. Return Document Analysis Summary", True),
        (580, 360, 630, "10. JSON Status (Ready/Partial, Warnings)", True),
        (360, 150, 670, "11. Update Readiness Bar (100% Ready) & Print Option", True)
    ]

    for x1, x2, y, text, dashed in msgs2:
        color = "#C0392B" if dashed else "#1B365D"
        draw_arrow(draw2, (x1, y), (x2, y), color=color, width=2, dashed=dashed)
        tx = min(x1, x2) + 20
        draw2.text((tx, y - 16), text, fill=color, font=get_font(10, bold=True))

    img2.save(os.path.join(DIAG_DIR, "sequence_diagram_readiness.png"))
    print("Generated: sequence_diagram_readiness.png")

# ====================================================================
# 8. COLLABORATION DIAGRAMS (2 CASES)
# ====================================================================
def generate_collaboration_diagrams():
    img1 = Image.new("RGB", (1100, 600), "#FFFFFF")
    draw1 = ImageDraw.Draw(img1)
    draw1.rectangle([0, 0, 1100, 50], fill="#1B365D")
    draw1.text((30, 12), "Figure 3.4: Collaboration Diagram - Dynamic Questioning & Eligibility (Case 1)", fill="#FFFFFF", font=get_font(18, bold=True))

    # Objects
    draw_card(draw1, [80, 220, 280, 340], ":CitizenUI", ["Frontend Client", "Interactive Form"], fill="#EBF2FA", outline="#1B365D", header_fill="#1B365D")
    draw_card(draw1, [440, 100, 680, 220], ":EligibilityController", ["Flask Routing", "/api/eligibility"], fill="#EBF2FA", outline="#1B365D", header_fill="#1B365D")
    draw_card(draw1, [440, 360, 680, 480], ":EligibilityEvaluator", ["Rule Engine", "Constraint Filter"], fill="#E8F8F5", outline="#117A65", header_fill="#117A65")
    draw_card(draw1, [840, 220, 1040, 340], ":DatabaseStore", ["SQLite Database", "226 Catalog Records"], fill="#FEF9E7", outline="#F39C12", header_fill="#F39C12")

    # Links & Numbered Messages
    draw_arrow(draw1, (280, 250), (440, 170), color="#1B365D", width=2)
    draw1.text((290, 190), "1: POST /api/evaluate", fill="#1B365D", font=get_font(10, bold=True))

    draw_arrow(draw1, (560, 220), (560, 360), color="#1B365D", width=2)
    draw1.text((570, 280), "2: evaluate_profile()", fill="#1B365D", font=get_font(10, bold=True))

    draw_arrow(draw1, (680, 410), (840, 300), color="#117A65", width=2)
    draw1.text((710, 340), "3: SELECT * FROM services", fill="#117A65", font=get_font(10, bold=True))

    draw_arrow(draw1, (840, 270), (680, 170), color="#F39C12", width=2)
    draw1.text((700, 220), "4: Return Service Rows", fill="#F39C12", font=get_font(10, bold=True))

    draw_arrow(draw1, (440, 190), (280, 280), color="#117A65", width=2)
    draw1.text((290, 240), "5: Render Matched Schemes", fill="#117A65", font=get_font(10, bold=True))

    img1.save(os.path.join(DIAG_DIR, "collaboration_diagram_eligibility.png"))
    print("Generated: collaboration_diagram_eligibility.png")

    img2 = Image.new("RGB", (1100, 600), "#FFFFFF")
    draw2 = ImageDraw.Draw(img2)
    draw2.rectangle([0, 0, 1100, 50], fill="#1B365D")
    draw2.text((30, 12), "Figure 3.5: Collaboration Diagram - Document OCR & Readiness Check (Case 2)", fill="#FFFFFF", font=get_font(18, bold=True))

    draw_card(draw2, [80, 220, 280, 340], ":CitizenUI", ["Upload Widget", "Readiness Bar"], fill="#FDEDEC", outline="#C0392B", header_fill="#C0392B")
    draw_card(draw2, [440, 100, 680, 220], ":ReadinessController", ["Flask /api/upload", "Payload Guard"], fill="#FDEDEC", outline="#C0392B", header_fill="#C0392B")
    draw_card(draw2, [440, 360, 680, 480], ":ReadinessEngine", ["Expiry & Name Matcher", "Score Calculator"], fill="#E8F8F5", outline="#117A65", header_fill="#117A65")
    draw_card(draw2, [840, 100, 1040, 220], ":GeminiVisionOCR", ["Image Text Parser", "External Cloud API"], fill="#EBF2FA", outline="#1B365D", header_fill="#1B365D")
    draw_card(draw2, [840, 360, 1040, 480], ":PIIShield", ["Regex Filter", "Mask Aadhaar & PAN"], fill="#F5EEF8", outline="#8E44AD", header_fill="#8E44AD")

    draw_arrow(draw2, (280, 250), (440, 170), color="#C0392B", width=2)
    draw2.text((290, 190), "1: POST /api/readiness/upload", fill="#C0392B", font=get_font(10, bold=True))

    draw_arrow(draw2, (560, 220), (560, 360), color="#1B365D", width=2)
    draw2.text((570, 280), "2: verify_document()", fill="#1B365D", font=get_font(10, bold=True))

    draw_arrow(draw2, (680, 380), (840, 190), color="#1B365D", width=2)
    draw2.text((720, 280), "3: extract_text()", fill="#1B365D", font=get_font(10, bold=True))

    draw_arrow(draw2, (680, 420), (840, 420), color="#8E44AD", width=2)
    draw2.text((710, 400), "4: redact_pii()", fill="#8E44AD", font=get_font(10, bold=True))

    draw_arrow(draw2, (440, 410), (280, 310), color="#117A65", width=2)
    draw2.text((290, 370), "5: Return Readiness Status %", fill="#117A65", font=get_font(10, bold=True))

    img2.save(os.path.join(DIAG_DIR, "collaboration_diagram_readiness.png"))
    print("Generated: collaboration_diagram_readiness.png")

# ====================================================================
# 9. STATE CHART DIAGRAMS (2 CASES)
# ====================================================================
def generate_statechart_diagrams():
    img = Image.new("RGB", (1200, 750), "#FFFFFF")
    draw = ImageDraw.Draw(img)

    draw.rectangle([0, 0, 1200, 50], fill="#1B365D")
    draw.text((30, 12), "Figure 3.6: UML State Chart Diagrams - Application & Document Lifecycles", fill="#FFFFFF", font=get_font(18, bold=True))

    # Left: Statechart 1 - Application Lifecycle
    draw.rounded_rectangle([30, 70, 580, 710], radius=10, fill="#F9FBFC", outline="#1B365D", width=2)
    draw.text((50, 85), "Case 1: Citizen Welfare Application State Machine", fill="#1B365D", font=get_font(14, bold=True))

    # Initial State
    draw.ellipse([270, 120, 290, 140], fill="#1B365D")
    draw_arrow(draw, (280, 140), (280, 170), color="#1B365D", width=2)

    s1_nodes = [
        ("Unstarted / Inquiring", (180, 170, 380, 215), "#EBF2FA", "#1B365D"),
        ("Evaluating Profile", (180, 255, 380, 300), "#EBF2FA", "#1B365D"),
        ("Potentially Eligible", (70, 350, 270, 395), "#E8F8F5", "#117A65"),
        ("Ineligible (Explained)", (310, 350, 510, 395), "#FDEDEC", "#C0392B"),
        ("Document Preparation", (180, 450, 380, 495), "#FEF9E7", "#F39C12"),
        ("Ready (100% Prepared)", (180, 545, 380, 590), "#E8F8F5", "#117A65"),
        ("Submitted to Authority", (180, 640, 380, 685), "#EBF2FA", "#1B365D")
    ]
    for label, box, fill, stroke in s1_nodes:
        draw.rounded_rectangle(box, radius=8, fill=fill, outline=stroke, width=2)
        draw.text((box[0] + 15, box[1] + 12), label, fill=stroke, font=get_font(11, bold=True))

    draw_arrow(draw, (280, 215), (280, 255), color="#1B365D", width=2)
    draw_arrow(draw, (240, 300), (170, 350), color="#117A65", width=2)
    draw_arrow(draw, (320, 300), (410, 350), color="#C0392B", width=2)
    draw_arrow(draw, (170, 395), (240, 450), color="#1B365D", width=2)
    draw_arrow(draw, (280, 495), (280, 545), color="#117A65", width=2)
    draw_arrow(draw, (280, 590), (280, 640), color="#1B365D", width=2)

    # Right: Statechart 2 - Uploaded Document Verification
    draw.rounded_rectangle([620, 70, 1170, 710], radius=10, fill="#F9FBFC", outline="#C0392B", width=2)
    draw.text((640, 85), "Case 2: Uploaded Document Verification State Machine", fill="#C0392B", font=get_font(14, bold=True))

    draw.ellipse([880, 120, 900, 140], fill="#C0392B")
    draw_arrow(draw, (890, 140), (890, 170), color="#C0392B", width=2)

    s2_nodes = [
        ("File Uploaded", (790, 170, 990, 215), "#FDEDEC", "#C0392B"),
        ("Payload Validating", (790, 255, 990, 300), "#FDEDEC", "#C0392B"),
        ("OCR Processing", (790, 350, 990, 395), "#EBF2FA", "#1B365D"),
        ("PII Masking & Sanitization", (790, 445, 990, 490), "#F5EEF8", "#8E44AD"),
        ("Temporal Expiry Check", (790, 540, 990, 585), "#FEF9E7", "#F39C12"),
        ("Verified & Ready", (790, 635, 990, 680), "#E8F8F5", "#117A65")
    ]
    for label, box, fill, stroke in s2_nodes:
        draw.rounded_rectangle(box, radius=8, fill=fill, outline=stroke, width=2)
        draw.text((box[0] + 15, box[1] + 12), label, fill=stroke, font=get_font(11, bold=True))

    for i in range(len(s2_nodes) - 1):
        draw_arrow(draw, (890, s2_nodes[i][1][3]), (890, s2_nodes[i+1][1][1]), color="#C0392B", width=2)

    # Bullseye final state
    draw.ellipse([878, 688, 902, 712], fill="#FFFFFF", outline="#117A65", width=2)
    draw.ellipse([883, 693, 897, 707], fill="#117A65")

    img.save(os.path.join(DIAG_DIR, "statechart_diagrams.png"))
    print("Generated: statechart_diagrams.png")

# ====================================================================
# 10. COMPONENT & DEPLOYMENT DIAGRAMS
# ====================================================================
def generate_component_and_deployment():
    img = Image.new("RGB", (1200, 750), "#FFFFFF")
    draw = ImageDraw.Draw(img)

    draw.rectangle([0, 0, 1200, 50], fill="#1B365D")
    draw.text((30, 12), "Figure 4.1 & 4.2: Component & Deployment Architectural Diagrams", fill="#FFFFFF", font=get_font(18, bold=True))

    # Left: Component Diagram
    draw.rounded_rectangle([30, 70, 580, 710], radius=10, fill="#F9FBFC", outline="#1B365D", width=2)
    draw.text((50, 85), "Figure 4.1: Component Diagram (UML 2.0)", fill="#1B365D", font=get_font(14, bold=True))

    comp_nodes = [
        ("<<component>>\nUI Presentation Layer", (70, 130, 310, 200), ["- eligibility.html", "- readiness.html", "- readiness_print.html"]),
        ("<<component>>\nFlask Application Core", (70, 240, 310, 310), ["- app.py (REST APIs)", "- session_auth_router"]),
        ("<<component>>\nSmart Eligibility Engine", (70, 350, 310, 420), ["- utils/eligibility.py", "- dynamic_question_rules"]),
        ("<<component>>\nReadiness & OCR Engine", (70, 460, 310, 530), ["- utils/readiness.py", "- pypdf / vision_ocr"]),
        ("<<component>>\nSecurity & PII Shield", (70, 570, 310, 640), ["- utils/redact.py", "- aadhaar_pan_regex"]),
        ("<<component>>\nChromaDB & RAG Engine", (350, 350, 550, 420), ["- utils/rag.py", "- sentence_transformers"])
    ]
    for title, box, lines in comp_nodes:
        draw_card(draw, box, title, lines, fill="#FFFFFF", outline="#1B365D", header_fill="#1B365D")

    draw_arrow(draw, (190, 200), (190, 240), color="#1B365D", width=2)
    draw_arrow(draw, (190, 310), (190, 350), color="#1B365D", width=2)
    draw_arrow(draw, (190, 420), (190, 460), color="#1B365D", width=2)
    draw_arrow(draw, (190, 530), (190, 570), color="#1B365D", width=2)
    draw_arrow(draw, (310, 275), (450, 350), color="#1B365D", width=2)

    # Right: Deployment Diagram
    draw.rounded_rectangle([620, 70, 1170, 710], radius=10, fill="#F9FBFC", outline="#117A65", width=2)
    draw.text((640, 85), "Figure 4.2: Deployment Diagram (Physical Topology)", fill="#117A65", font=get_font(14, bold=True))

    # Node 1: Client Node
    draw_card(draw, [660, 130, 1130, 230], "<<device>> Client Smartphone / Workstation", 
              ["[Web Browser: Chrome / Edge / Mobile Safari]", "Protocols: HTTP/2, TLS 1.3, Web Speech API"], 
              fill="#FFFFFF", outline="#117A65", header_fill="#117A65")

    # Node 2: Web / Application Server Node
    draw_card(draw, [660, 290, 1130, 470], "<<execution environment>> Cloud Host / Local Server", 
              ["[WSGI Server: Gunicorn (Workers: 1, Threads: 4)]",
               "[Runtime: Python 3.11 Virtual Environment]",
               "[Backend: Flask 3.0.3 Web Application Process]",
               "[Persistence 1: SQLite3 (bharatassist.db - 226 Schemes)]",
               "[Persistence 2: ChromaDB Vector Index Store]"], 
              fill="#FFFFFF", outline="#1B365D", header_fill="#1B365D")

    # Node 3: External Cloud AI Node
    draw_card(draw, [660, 530, 1130, 650], "<<cloud service>> Google AI Studio / Gemini Cloud", 
              ["[API: google-genai SDK 1.2.0]",
               "[Model 1: Gemini 1.5/2.0 Flash (Grounded Reasoning)]",
               "[Model 2: Gemini Vision API (Document OCR Extraction)]"], 
              fill="#FFFFFF", outline="#C0392B", header_fill="#C0392B")

    # Communication Links
    draw_arrow(draw, (895, 230), (895, 290), color="#117A65", width=2)
    draw.text((910, 255), "HTTPS (Port 443 / 5000)", fill="#117A65", font=get_font(10, bold=True))

    draw_arrow(draw, (895, 470), (895, 530), color="#C0392B", width=2)
    draw.text((910, 495), "Secure REST API (TLS)", fill="#C0392B", font=get_font(10, bold=True))

    img.save(os.path.join(DIAG_DIR, "component_and_deployment_diagrams.png"))
    print("Generated: component_and_deployment_diagrams.png")

if __name__ == '__main__':
    print("Generating all 12 realistic software engineering diagrams...")
    generate_use_case_diagram()
    generate_activity_swimlane()
    generate_dfd_level_0()
    generate_dfd_level_1()
    generate_dfd_level_2()
    generate_class_diagram()
    generate_sequence_diagrams()
    generate_collaboration_diagrams()
    generate_statechart_diagrams()
    generate_component_and_deployment()
    print("SUCCESS: All realistic software engineering diagrams generated in 'diagrams/' folder!")
