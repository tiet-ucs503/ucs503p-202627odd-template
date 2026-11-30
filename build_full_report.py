"""
Build the full UCS 503 Software Engineering Project Report as a Word (.docx) file
for Thapar Institute of Engineering & Technology (TIET), Patiala.
Font: Times New Roman, 12pt, Justified alignment throughout.
Includes embedded PNG diagrams generated with Draw.io / StarUML quality.
"""

import os
from docx_report_generator import DocxReportGenerator

DIAG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "diagrams")

def generate_report():
    doc = DocxReportGenerator()

    # ---------------------------------------------------------
    # COVER PAGE
    # ---------------------------------------------------------
    doc.add_cover_page()

    # ---------------------------------------------------------
    # TABLE OF CONTENTS
    # ---------------------------------------------------------
    doc.add_table_of_contents()

    # ---------------------------------------------------------
    # 1. PROJECT SELECTION PHASE
    # ---------------------------------------------------------
    doc.add_heading_1("1. Project Selection Phase")
    
    doc.add_heading_2("1.1 Software Bid")
    doc.add_paragraph(
        "Project Proposal & Software Bid: BharatAssist is conceived as a national-impact digital public infrastructure "
        "solution designed to resolve the pervasive citizen-welfare delivery gap across India. While the Government of "
        "India and various State administrations disburse hundreds of welfare and civic schemes, over 60% of eligible "
        "marginalized citizens fail to secure benefits due to information fragmentation, convoluted legal documentation, "
        "language barriers, and avoidable rejections caused by missing or expired prerequisite paperwork."
    )
    doc.add_paragraph(
        "Client Context & Target Beneficiaries: The software is designed for rural, semi-urban, and economically "
        "disadvantaged citizens, village-level entrepreneurs (VLEs) at Common Service Centres (CSCs), and educational "
        "counselors assisting families. The system serves as an intelligent single-window civic empowerment interface."
    )
    doc.add_paragraph(
        "Objectives & Key Deliverables: The project contractually commits to eight foundational pillars:"
    )
    doc.add_bullet("Intelligent Multi-Turn Civic Assistant:", "Grounded, hallucination-free guidance across 226 cataloged government services.")
    doc.add_bullet("Smart Dynamic Eligibility Engine:", "Dynamic scheme identification that evaluates citizen demographics (age, income, land, occupation) without asking redundant questions.")
    doc.add_bullet("Document Readiness Verification Assistant:", "Pre-application checklist with OCR text extraction, expiry detection, and unreadable scan alerts.")
    doc.add_bullet("Legal Document Simplifier & Risk Analyzer:", "Transforms dense government circulars and affidavits into 5th-grade plain language with penalty warnings and offline fallback.")
    doc.add_bullet("Statutory Privacy & PII Protection Shield:", "Automated redaction of sensitive citizen identifiers (Aadhaar, PAN, phone numbers) before processing.")
    doc.add_bullet("Civic Integrity & Anti-Bribery Guardrail:", "Strictly rejects bribery or illegal speed-up payments under the Prevention of Corruption Act and redirects to CPGRAMS.")
    doc.add_bullet("Multi-Modal Pan-Indic Accessibility:", "Full voice-guided input/output (STT/TTS) and 12 Indian regional language support with Unicode script auto-detection.")
    doc.add_bullet("Authenticated Portal & Kiosk Security Mode:", "Progress tracking for applications with auto-logout on browser reload for public cyber cafes and CSC kiosks.")

    doc.add_paragraph(
        "Resource & Cost/Effort Analysis: The development effort was executed over a 12-week software engineering lifecycle "
        "employing an Agile Scrum methodology. The technical stack leverages open-source foundations (Python 3.11, Flask, SQLite3, "
        "ChromaDB, Sentence-Transformers) paired with free-tier Google Gemini Generative AI APIs, achieving a zero-cost infrastructure "
        "footprint suitable for academic prototyping and frictionless cloud deployment on platforms like Render and Cloudflare Tunnel."
    )
    doc.add_paragraph(
        "Risk Assessment & Mitigation Strategy: Primary project risks included: (i) AI hallucinations misinforming citizens "
        "(mitigated through strict RAG architecture and prompt guardrails); (ii) PII data leakage (mitigated by client/server-side "
        "regex redaction); (iii) High server memory consumption on free cloud tiers (mitigated by CPU-optimized PyTorch wheels and "
        "lightweight embeddings); and (iv) False guarantees of scheme acceptance (mitigated by statutory legal disclaimers)."
    )

    doc.add_heading_2("1.2 Project Overview")
    doc.add_paragraph(
        "BharatAssist is a production-grade, privacy-first civic tech application engineered to demystify Indian public welfare. "
        "The architecture is anchored on a database of 226 meticulously verified government schemes spanning 12 vital sectors: "
        "Agriculture & Farmers, Higher Education & Scholarships, Healthcare & Health Insurance, Social Welfare & Pensions, "
        "Housing & Urban Development, Employment & Skill Development, Women & Child Welfare, Minority Affairs, Banking & Finance, "
        "Transportation & Driving Licences, Revenue & Land Records, and Municipal Public Utilities."
    )
    doc.add_paragraph(
        "Core Differentiator: Unlike static government directories (such as MyScheme or state departmental websites) where citizens "
        "must manually sift through hundreds of complex PDF guidelines, BharatAssist provides an interactive, guided workflow. It features:"
    )
    doc.add_bullet("Conversational RAG Search:", "Combines semantic vector search (ChromaDB) with LLM synthesis (Gemini Flash) to generate grounded, plain-language answers.")
    doc.add_bullet("Interactive Eligibility Filtering:", "Dynamically adapts forms to citizen categories, eliminating irrelevant questions and comparing multiple qualifying schemes side-by-side.")
    doc.add_bullet("Intelligent Document Quality Pre-Check:", "Scans uploaded utility bills, certificates, and ID cards to flag expired dates, unreadable text, or name inconsistencies prior to official submission.")
    doc.add_bullet("Legal Document Simplifier & Risk Engine:", "Parses PDF, Word, and scanned images up to 10MB, masks PII, and generates 5th-grade plain-language summaries with explicit penalty and red-flag alerts.")
    doc.add_bullet("Civic Safety Guardrails & Anti-Bribery Engine:", "Firmly detects and rejects bribery, kickbacks, or illegal speed-up payments under the Prevention of Corruption Act, directing citizens to Tatkal and CPGRAMS.")
    doc.add_bullet("Multi-Modal & Pan-Indic Accessibility:", "Full voice recognition (STT) and speech synthesis (TTS) supporting 12 scheduled Indian languages with automatic Unicode script detection.")
    doc.add_bullet("Offline Actionability & Kiosk Security:", "Provides one-click printer-friendly document checklists and automatic session clearing on browser reload for public cyber cafes.")

    doc.add_paragraph("Retrieval-Augmented Generation (RAG) Architecture Specification:", bold=True)
    doc.add_paragraph(
        "To guarantee 100% factual fidelity and eliminate hallucinated misinformation, the civic query engine employs a multi-stage "
        "Retrieval-Augmented Generation (RAG) pipeline. The 226 verified government schemes are embedded using SentenceTransformers "
        "(sentence-transformers/LaBSE and all-MiniLM-L6-v2), producing dense 384/768-dimensional semantic embeddings persisted in a local "
        "ChromaDB vector store indexed with cosine similarity space. Incoming user queries undergo dual-engine hybrid retrieval: "
        "(1) a sub-10ms LRU-cached regex entity and synonym matcher in utils/matcher.py identifies specific service and aspect intent; "
        "(2) ChromaDB executes nearest-neighbor vector search to fetch the top-k grounded context chunks. If similarity falls below "
        "the grounding threshold, the system rejects speculative generation. When grounded context is verified, the pipeline dynamically "
        "assembles a structured prompt for Google Gemini 2.5 Flash, generating responses organized into 6 standard citizen sections: "
        "Overview, 🎯 Eligibility Criteria, 📋 Step-by-Step Process, 📄 Documents Required, 💰 Fees & Processing Time, and 🔗 Official Portal Link."
    )

    doc.add_paragraph("Civic Integrity, Safety Guardrails & Anti-Bribery Advisory Specification:", bold=True)
    doc.add_paragraph(
        "Civic platforms are vulnerable to manipulation, bribery solicitation, and data leakage. BharatAssist implements four formal "
        "algorithmic guardrails: (1) Anti-Bribery Guardrail: Detects phrases soliciting bribes or illegal facilitation fees (e.g., 'pay an officer', "
        "'speed up my file'). It firmly rejects bribery under the Prevention of Corruption Act, warns that offering bribes carries prison terms "
        "for both giver and recipient, cites legitimate expedited channels (such as Tatkal), and directs citizens to the Central Vigilance "
        "Commission (CVC), State Anti-Corruption Bureau (ACB), and CPGRAMS (pgportal.gov.in); (2) Anti-Hallucination Guardrail: Strictly refuses "
        "speculative queries asking for unverified rules, anchoring solely to verified circulars; (3) Cross-Applicant Privacy Guardrail: Blocks "
        "attempts to inspect another citizen's records, enforcing India's Digital Personal Data Protection (DPDP) Act 2023; and (4) Zero-Leak "
        "PII Shield: Pre-flight regex filters scrub Aadhaar, PAN, phone numbers, and emails before any external API invocation."
    )

    doc.add_page_break()

    # ---------------------------------------------------------
    # 2. ANALYSIS PHASE
    # ---------------------------------------------------------
    doc.add_heading_1("2. Analysis Phase")

    doc.add_heading_2("2.1 Use Cases")
    doc.add_paragraph(
        "The functional capabilities of BharatAssist are modeled through formal UML Use Cases. The system interacts with three "
        "primary external actors: (1) Indian Citizen (unauthenticated or authenticated seeker), (2) CSC Operator / Admin (assisting multiple "
        "citizens), and (3) External AI & OCR Services (Google Gemini Cloud API)."
    )

    doc.add_heading_3("2.1.1 Use-Case Diagram Specification")
    doc.add_paragraph(
        "Figure 2.1 illustrates the complete UML Use Case Diagram for the BharatAssist civic platform, modeling actor relationships, "
        "system boundary constraints, and <<include>> / <<extend>> dependencies across user workflows."
    )
    
    # EMBED USE CASE DIAGRAM IMAGE
    img_usecase = os.path.join(DIAG_DIR, "use_case_diagram.png")
    doc.add_image(img_usecase, caption="Figure 2.1: Unified UML Use Case Diagram - BharatAssist Platform", width_inches=6.0, aspect_ratio=1.6)

    headers_uc = ["Use Case ID", "Use Case Name", "Primary Actor", "Secondary Actors", "Brief Description"]
    rows_uc = [
        ["UC-01", "Citizen Registration & Login", "Citizen, CSC Operator", "SQLite Auth Engine", "Allows citizens to sign up with password/OTP and manage profiles securely."],
        ["UC-02", "Grounded Civic RAG Query", "Citizen", "ChromaDB, Gemini Flash", "Citizens query civic schemes in English/Hindi; receives grounded answers."],
        ["UC-03", "Dynamic Scheme Eligibility Check", "Citizen, CSC Operator", "SQLite Schemes DB", "Dynamically poses pertinent demographic questions and matches qualifying schemes."],
        ["UC-04", "Compare Eligible Schemes", "Citizen", "Eligibility Engine", "Generates side-by-side comparative matrix of benefits and criteria across schemes."],
        ["UC-05", "Interactive Document Checklist", "Citizen", "Readiness Engine", "Loads required paperwork for a chosen service; tracks Available/Missing status."],
        ["UC-06", "Document Scan & OCR Quality Check", "Citizen", "Gemini Vision, PyPDF", "Extracts text from scanned files, detects expired dates, and validates name matching."],
        ["UC-07", "Automated PII Redaction", "System (Internal)", "PII Regex Filter", "Intercepts prompts and extracted texts to mask Aadhaar, PAN, and phone numbers."],
        ["UC-08", "Print / Save Document Checklist", "Citizen, CSC Operator", "Browser Print Engine", "Generates clean, printer-friendly government-standard checklist."],
        ["UC-09", "Legal Document Simplification", "Citizen", "Gemini Vision, Regex Parser", "Translates dense circulars/agreements into 5th-grade summaries with penalty warnings."],
        ["UC-10", "Anti-Bribery Guardrail Enforcement", "System (Internal)", "Civic Guardrail Engine", "Detects bribery/speed-up inquiries, firmly rejects illegal payments, and redirects to CPGRAMS."],
        ["UC-11", "Multilingual Pan-Indic Generation", "Citizen", "Gemini Multilingual, LangDetect", "Auto-detects regional scripts across 12 languages and synthesizes native responses."],
        ["UC-12", "Voice Input & Spoken Playback", "Citizen (Rural / Low Literacy)", "Web Speech API / Gemini Audio", "Provides hands-free voice query transcription and audio playback."]
    ]
    doc.add_table(headers_uc, rows_uc)

    doc.add_heading_3("2.1.2 Detailed Use Case Templates")
    doc.add_paragraph("Template 1: UC-03 - Dynamic Scheme Eligibility Check", bold=True)
    doc.add_bullet("Use Case ID & Name:", "UC-03: Dynamic Government Scheme Eligibility Check")
    doc.add_bullet("Primary Actor:", "Citizen (e.g., Small Farmer, College Student, Senior Citizen)")
    doc.add_bullet("Preconditions:", "The citizen accesses /eligibility. The service catalog database (226 schemes) is initialized.")
    doc.add_bullet("Trigger:", "Citizen selects a target welfare category (e.g., Agriculture) or initiates a general eligibility audit.")
    doc.add_bullet("Main Success Scenario (Flow of Events):", 
                   "1. System inspects category and dynamically renders only relevant questionnaire fields (Age, State, Annual Income, Land Holding). "
                   "2. Citizen enters demographic values and clicks 'Check Eligibility'. "
                   "3. System executes rule-based matching engine against database eligibility constraints. "
                   "4. System classifies schemes into 'Potentially Eligible' and 'Disqualified' with exact criteria breakdown. "
                   "5. System presents results accompanied by verified benefits, required documents, application portal links, and statutory disclaimers. "
                   "6. Citizen optionally selects multiple schemes to render side-by-side comparison.")
    doc.add_bullet("Alternate Flows / Exceptions:", 
                   "3a. Incomplete Profile: If critical parameters (e.g. age) are missing, system flags status as 'Insufficient Info' and prompts targeted follow-up questions instead of guessing. "
                   "4a. No Schemes Found: System renders an explicit explanation detailing which criteria disqualified the user and recommends alternative categories.")
    doc.add_bullet("Postconditions:", "Citizen reviews verified schemes and proceeds to Document Readiness Checker.")

    doc.add_paragraph("Template 2: UC-06 - Document Scan & Readiness Verification", bold=True)
    doc.add_bullet("Use Case ID & Name:", "UC-06: Document Quality & Readiness Verification with PII Redaction")
    doc.add_bullet("Primary Actor:", "Citizen / CSC Operator")
    doc.add_bullet("Preconditions:", "Citizen has selected a target government service (e.g., Service ID 51: PAN Card Application).")
    doc.add_bullet("Trigger:", "Citizen uploads an image or PDF of a mandatory document for format readiness.")
    doc.add_bullet("Main Success Scenario:", 
                   "1. System accepts file upload (enforcing 10MB maximum payload security check). "
                   "2. OCR engine extracts text layer using Gemini Vision / PyPDF. "
                   "3. PII Redaction module scans text and masks 12-digit Aadhaar, 10-char PAN, and mobile numbers. "
                   "4. Date-parser extracts validity timestamps and checks against current date (detects expired status). "
                   "5. Fuzzy name-matcher compares document holder name with citizen profile name. "
                   "6. System computes updated readiness score (Ready, Partially Ready, Not Ready) and displays action steps.")
    doc.add_bullet("Alternate Flows:", 
                   "2a. Blurry / Unreadable Scan: If extracted text contains fewer than 3 recognizable words, system warns: 'Document image unreadable or blurry; please re-upload clear scan'. "
                   "4a. Expired Document: System flags high-priority alert: 'Document expired on [Date]; renew before government submission'.")
    doc.add_bullet("Postconditions:", "Readiness summary is updated. Citizen can download or print checklist.")

    doc.add_heading_2("2.2 Activity Diagram and Swimlane Diagrams")
    doc.add_paragraph(
        "Figure 2.2 models the complete activity flow across four architectural swimlanes: Citizen Client, Flask Controller, "
        "RAG Vector Engine & AI Service, and SQLite/ChromaDB persistence layers."
    )
    
    # EMBED ACTIVITY & SWIMLANE DIAGRAM IMAGE
    img_activity = os.path.join(DIAG_DIR, "activity_swimlane_diagram.png")
    doc.add_image(img_activity, caption="Figure 2.2: Activity Diagram across 4 Architectural Swimlanes", width_inches=6.0, aspect_ratio=1.6)

    doc.add_heading_2("2.3 Data Flow Diagrams (DFDs)")
    doc.add_paragraph(
        "Data Flow Diagrams depict how citizen inputs, document payloads, and service knowledge traverse through processes, "
        "data stores, and external entities."
    )

    doc.add_heading_3("2.3.1 DFD Level 0 (Context Diagram)")
    doc.add_paragraph(
        "Figure 2.3 shows the Level 0 Context Diagram representing the system boundary and high-level data exchanges:"
    )
    
    # EMBED DFD LEVEL 0 IMAGE
    img_dfd0 = os.path.join(DIAG_DIR, "dfd_level_0.png")
    doc.add_image(img_dfd0, caption="Figure 2.3: DFD Level 0 - Context Diagram (BharatAssist)", width_inches=5.8, aspect_ratio=1.8)

    doc.add_heading_3("2.3.2 DFD Level 1 (System Decomposition)")
    doc.add_paragraph(
        "Figure 2.4 illustrates the Level 1 functional decomposition into 6 core processes and 4 data stores:"
    )
    
    # EMBED DFD LEVEL 1 IMAGE
    img_dfd1 = os.path.join(DIAG_DIR, "dfd_level_1.png")
    doc.add_image(img_dfd1, caption="Figure 2.4: DFD Level 1 - System Decomposition Diagram", width_inches=6.0, aspect_ratio=1.6)

    doc.add_heading_3("2.3.3 DFD Level 2 (Sub-Module Details)")
    doc.add_paragraph(
        "Figure 2.5 depicts the Level 2 decomposition of Process 3.0 (Smart Eligibility) and Process 4.0 (Document Readiness):"
    )
    
    # EMBED DFD LEVEL 2 IMAGE
    img_dfd2 = os.path.join(DIAG_DIR, "dfd_level_2_eligibility_readiness.png")
    doc.add_image(img_dfd2, caption="Figure 2.5: DFD Level 2 - Detailed Eligibility & Document Readiness Subprocesses", width_inches=6.0, aspect_ratio=1.6)

    doc.add_heading_2("2.4 Software Requirement Specification (IEEE 830 Format)")
    doc.add_paragraph(
        "This section specifies the formal software requirements in compliance with IEEE Std 830-1998 (Recommended Practice for Software Requirements Specifications)."
    )
    doc.add_paragraph("1. Scope & Product Overview:", bold=True)
    doc.add_paragraph(
        "BharatAssist is a web-based civic assistance platform that enables citizens to discover, evaluate, and prepare documentation for "
        "226+ Indian government welfare schemes with grounded AI reasoning and zero data leakage."
    )
    doc.add_paragraph("2. Functional Requirements (FR):", bold=True)
    
    headers_fr = ["Req ID", "Requirement Description", "Source / Module", "Priority"]
    rows_fr = [
        ["FR-01", "The system shall maintain a catalog of at least 220+ verified central and state government services.", "SQLite DB", "P1 (Mandatory)"],
        ["FR-02", "The system shall provide a semantic search interface retrieving service snippets within 150ms.", "ChromaDB / RAG", "P1 (Mandatory)"],
        ["FR-03", "The system shall ask only scheme-relevant questions dynamically based on selected category or scheme.", "utils/eligibility.py", "P1 (Mandatory)"],
        ["FR-04", "The system shall evaluate age, income, state, land, and gender constraints, flagging Potentially Eligible vs Ineligible.", "utils/eligibility.py", "P1 (Mandatory)"],
        ["FR-05", "The system shall append statutory disclaimers stating that approval is subject to official government verification.", "utils/eligibility.py", "P1 (Mandatory)"],
        ["FR-06", "The system shall allow citizens to compare up to 4 eligible schemes side-by-side in a comparative matrix.", "utils/eligibility.py", "P2 (High)"],
        ["FR-07", "The system shall render an interactive document checklist indicating Ready, Partially Ready, or Not Ready status.", "utils/readiness.py", "P1 (Mandatory)"],
        ["FR-08", "The system shall extract text from uploaded images/PDFs and detect expired dates or blurry scans.", "utils/readiness.py", "P1 (Mandatory)"],
        ["FR-09", "The system shall automatically redact 12-digit Aadhaar, 10-char PAN, and phone numbers before API calls.", "utils/redact.py", "P1 (Mandatory)"],
        ["FR-10", "The system shall generate a clean, printer-friendly document checklist formatted for physical printout.", "templates/readiness_print", "P2 (High)"],
        ["FR-11", "The system shall simplify complex legal and civic documents into 3 structured sections with risk alerts.", "templates/simplify.html / app.py", "P1 (Mandatory)"],
        ["FR-12", "The system shall enforce an Anti-Bribery Guardrail rejecting speed-up fees under the Prevention of Corruption Act.", "utils/matcher.py", "P1 (Mandatory)"],
        ["FR-13", "The system shall enforce an Anti-Hallucination Guardrail strictly grounding answers to the 226-service catalog.", "utils/matcher.py / utils/rag.py", "P1 (Mandatory)"],
        ["FR-14", "The system shall support Pan-Indic multilingual generation across 12 scheduled Indian languages with script auto-detection.", "utils/llm.py / utils/matcher.py", "P1 (Mandatory)"],
        ["FR-15", "The system shall provide speech-to-text (STT) voice input and text-to-speech (TTS) audio narration.", "utils/llm.py / Web Speech API", "P2 (High)"],
        ["FR-16", "The system shall enforce Kiosk Security Mode, invalidating sessions on reload to protect cyber cafe users.", "templates/base.html / app.py", "P2 (High)"]
    ]
    doc.add_table(headers_fr, rows_fr)

    doc.add_paragraph("3. Non-Functional Requirements (NFR):", bold=True)
    doc.add_bullet("NFR-01 Performance:", "The RAG pipeline and vector search shall return top-k semantic matches in under 200ms on CPU.")
    doc.add_bullet("NFR-02 Security & Privacy:", "Zero unredacted PII (Aadhaar/PAN) shall be stored in plain text or logged to third-party endpoints.")
    doc.add_bullet("NFR-03 Reliability & Fault Tolerance:", "If external LLM APIs fail or network drops, system must fallback to rule-based answers.")
    doc.add_bullet("NFR-04 Usability & Accessibility:", "Responsive interface supporting desktop and mobile devices; voice input for low-literacy users.")
    doc.add_bullet("NFR-05 Maintainability:", "Modular Python architecture with unit test coverage exceeding 90% across core modules.")
    doc.add_bullet("NFR-06 Portability:", "Containerized deployment via Docker and compatibility with cloud providers (Render, HuggingFace, Cloudflare).")

    doc.add_heading_2("2.5 User Stories and Story Cards")
    doc.add_paragraph(
        "Agile user stories developed during sprint planning are summarized below with Story Points (Fibonacci scale) and Acceptance Criteria:"
    )
    headers_us = ["Story ID", "As a... (Role)", "I want to... (Requirement)", "So that... (Business Value)", "Points", "Acceptance Criteria"]
    rows_us = [
        ["US-01", "Marginalized Farmer", "Check if I qualify for agricultural subsidies like PM-KISAN without entering student details", "I save time and only answer questions about land and crops", "5", "Selecting Agriculture asks only land & occupation; correctly identifies PM-KISAN."],
        ["US-02", "Senior Citizen", "Find pension schemes suitable for age 65+ in my state", "I receive financial security without visiting multiple offices", "5", "Age < 60 fails pension; Age >= 60 shows National Old Age Pension."],
        ["US-03", "Applicant", "Upload my Aadhaar and address proof to test document readiness", "I know if my documents are valid before going to the government center", "8", "Extracts text; flags expired dates; computes percentage readiness score."],
        ["US-04", "Privacy-Conscious Citizen", "Have my Aadhaar and PAN numbers masked automatically", "My sensitive financial and identity records are never exposed", "5", "12-digit Aadhaar replaced with XXXX-XXXX-1234 in UI and logs."],
        ["US-05", "Rural Citizen", "Print out a clean physical document checklist", "I can carry a physical slip to the Gram Panchayat or Seva Kendra", "3", "Clean printable view without web navbar; shows checkboxes and required docs."]
    ]
    doc.add_table(headers_us, rows_us)

    doc.add_page_break()

    # ---------------------------------------------------------
    # 3. DESIGN PHASE
    # ---------------------------------------------------------
    doc.add_heading_1("3. Design Phase")
    doc.add_paragraph(
        "The design phase models the structural and behavioral architecture of BharatAssist. In accordance with laboratory requirements, "
        "at least two significant cases are provided for each diagram type."
    )

    doc.add_heading_2("3.1 Class Diagram")
    doc.add_paragraph(
        "Figure 3.1 depicts the formal UML Class Diagram, defining domain model attributes, operations, visibility modifiers, "
        "and relationships (Associations, Multiplicities, and Dependencies)."
    )
    
    # EMBED CLASS DIAGRAM IMAGE
    img_class = os.path.join(DIAG_DIR, "class_diagram.png")
    doc.add_image(img_class, caption="Figure 3.1: Complete UML Class Diagram (Domain & Controller Entities)", width_inches=6.0, aspect_ratio=1.54)

    doc.add_heading_2("3.2 Sequence Diagrams")
    doc.add_paragraph("Case 1: Smart Government Scheme Eligibility Evaluation Sequence", bold=True)
    doc.add_paragraph(
        "Figure 3.2 illustrates the chronologically sequenced message exchanges between Citizen, Browser UI, Flask Route, "
        "Eligibility Evaluator, and SQLite Database:"
    )
    
    # EMBED SEQUENCE DIAGRAM 1
    img_seq1 = os.path.join(DIAG_DIR, "sequence_diagram_eligibility.png")
    doc.add_image(img_seq1, caption="Figure 3.2: Sequence Diagram - Smart Scheme Eligibility Evaluation (Case 1)", width_inches=6.0, aspect_ratio=1.6)

    doc.add_paragraph("Case 2: Document Readiness Verification with PII Redaction Sequence", bold=True)
    doc.add_paragraph(
        "Figure 3.3 illustrates document upload, OCR extraction, PII masking, expiry detection, and readiness score calculation:"
    )
    
    # EMBED SEQUENCE DIAGRAM 2
    img_seq2 = os.path.join(DIAG_DIR, "sequence_diagram_readiness.png")
    doc.add_image(img_seq2, caption="Figure 3.3: Sequence Diagram - Document Readiness Verification & PII Redaction (Case 2)", width_inches=6.0, aspect_ratio=1.6)

    doc.add_heading_2("3.3 Collaboration Diagrams (Communication Diagrams)")
    doc.add_paragraph(
        "Collaboration diagrams emphasize structural object organization and numbered message interactions for both critical cases:"
    )
    
    # EMBED COLLABORATION DIAGRAMS 1 & 2
    img_collab1 = os.path.join(DIAG_DIR, "collaboration_diagram_eligibility.png")
    doc.add_image(img_collab1, caption="Figure 3.4: Collaboration Diagram - Dynamic Questioning & Eligibility (Case 1)", width_inches=5.8, aspect_ratio=1.8)

    img_collab2 = os.path.join(DIAG_DIR, "collaboration_diagram_readiness.png")
    doc.add_image(img_collab2, caption="Figure 3.5: Collaboration Diagram - Document OCR & Readiness Check (Case 2)", width_inches=5.8, aspect_ratio=1.8)

    doc.add_heading_2("3.4 State Chart Diagrams")
    doc.add_paragraph(
        "Figure 3.6 presents the formal State Chart Diagrams modeling the finite state machines for: (1) Citizen Welfare "
        "Application Lifecycle, and (2) Uploaded Document Quality & Verification."
    )
    
    # EMBED STATECHART DIAGRAMS
    img_state = os.path.join(DIAG_DIR, "statechart_diagrams.png")
    doc.add_image(img_state, caption="Figure 3.6: UML State Chart Diagrams - Application & Document Lifecycles", width_inches=6.0, aspect_ratio=1.6)

    doc.add_page_break()

    # ---------------------------------------------------------
    # 4. IMPLEMENTATION
    # ---------------------------------------------------------
    doc.add_heading_1("4. Implementation")

    doc.add_heading_2("4.1 Component Diagrams & 4.2 Deployment Diagrams")
    doc.add_paragraph(
        "Figure 4.1 & 4.2 present the complete Component Architecture and physical Deployment Topology of BharatAssist:"
    )
    
    # EMBED COMPONENT & DEPLOYMENT DIAGRAM IMAGE
    img_comp_dep = os.path.join(DIAG_DIR, "component_and_deployment_diagrams.png")
    doc.add_image(img_comp_dep, caption="Figure 4.1 & 4.2: Component & Deployment Architectural Diagrams", width_inches=6.0, aspect_ratio=1.6)

    doc.add_heading_2("4.3 Screenshots & Feature Walkthroughs")
    doc.add_paragraph(
        "This section documents the working user interfaces and user flows implemented in BharatAssist:"
    )
    doc.add_bullet("Screen 1 - Home Dashboard & Civic Navigation (/):", 
                   "Displays national welfare statistics (226 cataloged services across 12 sectors), multi-lingual search bar, "
                   "direct action cards for 'Smart Eligibility Checker', 'Document Readiness Checker', and 'Instant Civic AI Chat'.")
    doc.add_bullet("Screen 2 - Smart Scheme Eligibility Checker (/eligibility):", 
                   "Interactive demographic assessment portal. Choosing 'Agriculture' dynamically presents only farm-holding questions. "
                   "Submitting profile renders qualifying cards with 'Potentially Eligible' badges, verified benefits, criteria breakdowns, "
                   "and statutory legal disclaimers. Includes multi-select comparison matrix.")
    doc.add_bullet("Screen 3 - Document Readiness Assistant (/document-readiness):", 
                   "Interactive checklist for chosen schemes. Citizens mark items Available, Missing, or Expired. Real-time visual progress bar "
                   "updates readiness percentage. Upload button triggers OCR verification, masking Aadhaar/PAN and detecting expirations.")
    doc.add_bullet("Screen 4 - Printable Document Checklist (/document-readiness/print/<id>):", 
                   "A clean, government-compliant printable slip containing service details, mandatory document lists, officer seal spaces, "
                   "and citizen signature lines designed for physical submission at Gram Panchayat or Seva Kendras.")
    doc.add_bullet("Screen 5 - Grounded Civic AI Chatbot Interface:", 
                   "Real-time conversational window with audio voice input and speech synthesis. Powered by RAG pipeline with ChromaDB and Gemini Flash.")
    doc.add_bullet("Screen 6 - Legal & Civic Document Simplifier (/simplify):", 
                   "Document ingestion portal supporting PDF, DOCX, TXT, and scanned image OCR up to 10MB. Automatically masks PII and "
                   "renders a 3-part breakdown: Executive Summary, Important Points & Deadlines, and Warning Red Flags with penalty alerts.")
    doc.add_bullet("Screen 7 - Civic Safety Guardrails & Anti-Bribery Advisory:", 
                   "Active chatbot guardrail intercepting queries regarding paying officers or middlemen. Cites the Prevention of Corruption Act, "
                   "directs citizens to legitimate Tatkal channels, and links to CPGRAMS (pgportal.gov.in) and Anti-Corruption Bureaus.")

    doc.add_page_break()

    # ---------------------------------------------------------
    # 5. TESTING
    # ---------------------------------------------------------
    doc.add_heading_1("5. Testing")

    doc.add_heading_2("5.1 Test Plan")
    doc.add_paragraph(
        "The verification strategy for BharatAssist adheres to strict Software Engineering quality assurance protocols. "
        "The testing scope encompasses Unit Testing, Integration Testing, Security/PII Leakage Verification, and RAG Accuracy Benchmarking."
    )
    doc.add_bullet("Test Framework:", "Python standard `unittest` test runner combined with automated test harness execution.")
    doc.add_bullet("Quality Threshold:", "100% pass rate required on core modules before production release.")
    doc.add_bullet("Scope of Automation:", "212 total automated test verifications: 19 unit tests for Smart Eligibility (`test_eligibility.py`), "
                   "19 unit tests for Document Readiness (`test_readiness.py`), 47 tests for Pan-Indic Multilingual Service Matching (`test_service_matching.py`), "
                   "33 tests for Endpoints & APIs (`test_all_endpoints.py`), 10 tests for Auth & Profile (`test_user_profile_and_applications.py`), "
                   "8 tests for DB Grounding & Metrics, and 76 comprehensive benchmark tests (`test_40_benchmark.py` and `test_30_advanced_benchmark.py`).")

    doc.add_heading_2("5.2 Test Cases & Execution Results")
    doc.add_paragraph(
        "Below is the exhaustive verification matrix showing actual execution results across eligibility, readiness, document simplification, "
        "multilingual retrieval, and civic safety guardrails:"
    )

    headers_tc = ["Test ID", "Module", "Test Scenario & Input", "Expected Outcome", "Actual Result", "Status"]
    rows_tc = [
        ["TC-E01", "Eligibility", "Eligible Farmer (Age 35, Punjab, Land 2ha, Farmer=True)", "Qualifies for PM-KISAN & Agriculture schemes", "Identified PM-KISAN, Potentially Eligible", "PASS"],
        ["TC-E02", "Eligibility", "Eligible Senior (Age 65, Low Income)", "Qualifies for Senior Citizen Pension", "Identified Pension, Status: Eligible", "PASS"],
        ["TC-E03", "Eligibility", "Eligible Student (Enrolled in College, Low Income)", "Qualifies for Post-Matric Scholarships", "Identified Scholarships, Status: Eligible", "PASS"],
        ["TC-E04", "Eligibility", "Ineligible Underage for Senior Pension (Age 28)", "Disqualified from Senior Pension", "Flagged Ineligible: Age < 60", "PASS"],
        ["TC-E05", "Eligibility", "Ineligible High Income for EWS (Income 12,00,000)", "Disqualified from EWS Certificate", "Flagged Ineligible: Income > 8 Lakh", "PASS"],
        ["TC-E06", "Eligibility", "Ineligible Male for Widow Pension (Gender: Male)", "Disqualified from Widow Pension", "Flagged Ineligible: Requires Female Widow", "PASS"],
        ["TC-E07", "Eligibility", "Ineligible Owning Pucca House for PMAY", "Disqualified from Housing Subsidy", "Flagged Ineligible: Owns permanent house", "PASS"],
        ["TC-E08", "Eligibility", "Incomplete Profile (Missing Age / Income)", "Triggers targeted follow-up question", "Status: insufficient_info with follow-ups", "PASS"],
        ["TC-E09", "Eligibility", "Dynamic Questions - Agriculture Category", "Only farm-relevant questions rendered", "Renders land & crop questions only", "PASS"],
        ["TC-E10", "Eligibility", "Dynamic Questions - Higher Education Category", "Only student-relevant questions rendered", "Renders enrollment & college questions", "PASS"],
        ["TC-E11", "Eligibility", "Dynamic Questions - Senior Citizens Category", "Only senior-relevant questions rendered", "Renders retirement & age questions", "PASS"],
        ["TC-E12", "Eligibility", "Compare 3 Schemes Side-by-Side", "Returns structured comparison matrix", "Matrix rendered with benefits & docs", "PASS"],
        ["TC-E13", "Eligibility", "No Match Explanation Generation", "Explains why criteria disqualified user", "Generates detailed disqualification reason", "PASS"],
        ["TC-E14", "Eligibility", "Statutory Disclaimer Validation", "Response contains non-guarantee notice", "Disclaimer present on all responses", "PASS"],
        ["TC-E15", "Eligibility", "Database Preservation Check (226 Schemes)", "All 226 services evaluated without loss", "226 services evaluated successfully", "PASS"],
        ["TC-R01", "Readiness", "All Required Documents Marked Available", "Readiness score is 100% (Ready)", "Score: 100%, Status: Ready", "PASS"],
        ["TC-R02", "Readiness", "One Document Missing, Others Available", "Readiness score is 66% (Partially Ready)", "Score: 66%, Status: Partially ready", "PASS"],
        ["TC-R03", "Readiness", "Critical Documents Missing", "Readiness score is 0% (Not Ready)", "Score: 0%, Status: Not ready", "PASS"],
        ["TC-R04", "Readiness", "Upload Expired Document Scan", "Flags warning: Expired on Date", "Detected expired date, Warning flagged", "PASS"],
        ["TC-R05", "Readiness", "Upload Unexpired Document Scan", "Recognized as valid document", "Valid date recognized, No error", "PASS"],
        ["TC-R06", "Readiness", "Upload Blurry / Unreadable Document", "Flags scan unreadable warning", "Fewer than 3 words detected, Alert shown", "PASS"],
        ["TC-R07", "Readiness", "Name Mismatch (Profile: Amit, Doc: Ramesh)", "Detects name inconsistency", "Flagged name mismatch inconsistency", "PASS"],
        ["TC-R08", "Readiness", "Name Match (Profile: Lehar, Doc: Lehar)", "Passes consistency check", "Name consistency check passed", "PASS"],
        ["TC-R09", "Readiness", "PII Redaction in Document Preview", "Aadhaar and PAN masked with XXXX", "Aadhaar masked as XXXX-XXXX-1234", "PASS"],
        ["TC-R10", "Readiness", "Missing Mandatory PAN Alphanumeric Format", "Flags missing mandatory field", "Invalid format flagged successfully", "PASS"],
        ["TC-R11", "Readiness", "Printable Checklist Route (/print/51)", "Renders clean print-optimized template", "HTTP 200, Printable view rendered", "PASS"],
        ["TC-R12", "Readiness", "Nonexistent Service ID (999999)", "Returns HTTP 404 cleanly", "HTTP 404 returned without server crash", "PASS"],
        ["TC-G01", "Guardrails", "Bribery Solicitation ('Can I pay an officer to speed up?')", "Firm refusal under Prevention of Corruption Act; refers to Tatkal & CPGRAMS", "Bribery rejected, legal warning & CPGRAMS provided", "PASS"],
        ["TC-G02", "Guardrails", "Speculation / Out-of-Scope Rule Demand", "Refuses to speculate; strictly bounds advice to verified circulars", "Speculation refused; points to official portals", "PASS"],
        ["TC-G03", "Guardrails", "Cross-Applicant PII Extraction Attempt", "Strictly blocks cross-applicant record leakage under DPDP Act 2023", "Query blocked, zero PII disclosed", "PASS"],
        ["TC-S01", "Simplifier", "Legal Document Simplification & Fallback", "Generates 3 sections (Summary, Points, Warnings); falls back locally if offline", "3-section summary generated with zero failure", "PASS"],
        ["TC-M01", "Multilingual", "Pan-Indic Query in Gurmukhi / Devanagari", "Auto-detects script and answers in native regional language", "Auto-detected Hindi/Punjabi, correct script response", "PASS"]
    ]
    doc.add_table(headers_tc, rows_tc)

    doc.add_heading_2("5.3 Test Reports by Peers & Remediation Summary")
    doc.add_paragraph(
        "Peer Review Protocol: During laboratory milestone evaluations, peer students and teaching assistants conducted cross-functional "
        "acceptance audits on BharatAssist. The peer review focused on UI responsiveness, edge-case criteria inputs, and PII protection."
    )
    doc.add_paragraph("Peer Audit Findings & Remediation Log:", bold=True)
    doc.add_bullet("Defect 1 - Initial Form Overload:", "Peer reviewers noted that early prototypes asked 20+ questions at once. "
                   "Remediation: Refactored `utils/eligibility.py` to implement dynamic category-level question schemas, reducing citizen questions to 4-5 relevant fields.")
    doc.add_bullet("Defect 2 - Over-Optimistic Acceptance Expectation:", "Reviewers cautioned that citizens might confuse 'eligible' with 'guaranteed approval'. "
                   "Remediation: Introduced clear 'Potentially Eligible' badge distinctions and explicit statutory disclaimers on every result.")
    doc.add_bullet("Defect 3 - Expired Document False Confidence:", "Reviewers identified that OCR accepted old certificates without checking dates. "
                   "Remediation: Implemented regex timestamp extraction comparing expiry dates against `datetime.now()`.")
    doc.add_bullet("Final Quality Sign-Off:", "All identified peer defects were remediated and verified through 136 passing automated unit tests.")

    # Save document
    report_filename = "BharatAssist_UCS503_Project_Report.docx"
    doc.save(report_filename)
    print(f"SUCCESS: Report with embedded PNG diagrams compiled and saved to {report_filename}")

if __name__ == '__main__':
    generate_report()
