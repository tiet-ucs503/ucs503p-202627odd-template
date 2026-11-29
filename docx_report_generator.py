"""
Enhanced DocxReportGenerator with image embedding support for drawingml pictures.
"""

import zipfile
import html
import os

class DocxReportGenerator:
    def __init__(self):
        self.body_elements = []
        self.images = [] # list of (rel_id, filename, image_bytes)
        self.img_counter = 1

    def _escape(self, text):
        return html.escape(str(text))

    def add_image(self, image_path, caption=None, width_inches=5.8, aspect_ratio=1.6):
        if not os.path.exists(image_path):
            print(f"Warning: Image {image_path} does not exist.")
            return

        with open(image_path, "rb") as f:
            img_bytes = f.read()

        rel_id = f"rIdImg{self.img_counter}"
        img_filename = f"image{self.img_counter}.png"
        doc_pr_id = 100 + self.img_counter
        self.images.append((rel_id, img_filename, img_bytes))
        self.img_counter += 1

        # EMUs: 1 inch = 914400
        cx = int(width_inches * 914400)
        cy = int(cx / aspect_ratio)

        drawing_xml = f'''<w:p>
          <w:pPr>
            <w:jc w:val="center"/>
            <w:spacing w:before="160" w:after="80"/>
          </w:pPr>
          <w:r>
            <w:drawing>
              <wp:inline distT="0" distB="0" distL="0" distR="0" xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing">
                <wp:extent cx="{cx}" cy="{cy}"/>
                <wp:docPr id="{doc_pr_id}" name="Figure {doc_pr_id}"/>
                <a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
                  <a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">
                    <pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">
                      <pic:nvPicPr>
                        <pic:cNvPr id="{doc_pr_id}" name="{img_filename}"/>
                        <pic:cNvPicPr/>
                      </pic:nvPicPr>
                      <pic:blipFill>
                        <a:blip r:embed="{rel_id}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"/>
                        <a:stretch><a:fillRect/></a:stretch>
                      </pic:blipFill>
                      <pic:spPr>
                        <a:xfrm>
                          <a:off x="0" y="0"/>
                          <a:ext cx="{cx}" cy="{cy}"/>
                        </a:xfrm>
                        <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
                      </pic:spPr>
                    </pic:pic>
                  </a:graphicData>
                </a:graphic>
              </wp:inline>
            </w:drawing>
          </w:r>
        </w:p>'''
        self.body_elements.append(drawing_xml)

        if caption:
            p_cap = f'''<w:p>
              <w:pPr>
                <w:jc w:val="center"/>
                <w:spacing w:before="40" w:after="160"/>
              </w:pPr>
              <w:r>
                <w:rPr>
                  <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
                  <w:b/>
                  <w:i/>
                  <w:sz w:val="20"/>
                  <w:szCs w:val="20"/>
                  <w:color w:val="1B365D"/>
                </w:rPr>
                <w:t xml:space="preserve">{self._escape(caption)}</w:t>
              </w:r>
            </w:p>'''
            self.body_elements.append(p_cap)

    def add_cover_page(self):
        p_hdr = '''<w:p>
          <w:pPr><w:jc w:val="right"/><w:spacing w:before="0" w:after="200"/></w:pPr>
          <w:r><w:rPr><w:b/><w:sz w:val="22"/><w:szCs w:val="22"/><w:color w:val="1B365D"/></w:rPr>
          <w:t>UCS503 - Software Engineering Lab</w:t></w:r>
        </w:p>'''
        self.body_elements.append(p_hdr)

        p_spec = '''<w:p>
          <w:pPr><w:jc w:val="center"/><w:spacing w:before="120" w:after="240"/></w:pPr>
          <w:r><w:rPr><w:i/><w:sz w:val="20"/><w:szCs w:val="20"/><w:color w:val="555555"/></w:rPr>
          <w:t>(A typical Specimen of Cover Page &amp; Title Page)</w:t></w:r>
        </w:p>'''
        self.body_elements.append(p_spec)

        p_title = '''<w:p>
          <w:pPr><w:jc w:val="center"/><w:spacing w:before="300" w:after="160"/></w:pPr>
          <w:r><w:rPr><w:b/><w:sz w:val="38"/><w:szCs w:val="38"/><w:color w:val="1B365D"/></w:rPr>
          <w:t>BHARATASSIST</w:t></w:r>
        </w:p>'''
        self.body_elements.append(p_title)

        p_sub = '''<w:p>
          <w:pPr><w:jc w:val="center"/><w:spacing w:before="80" w:after="300"/></w:pPr>
          <w:r><w:rPr><w:b/><w:sz w:val="24"/><w:szCs w:val="24"/><w:color w:val="2B547E"/></w:rPr>
          <w:t>AI-Powered Citizen Civic Assistance &amp; Welfare Scheme Platform</w:t></w:r>
        </w:p>'''
        self.body_elements.append(p_sub)

        p_eval = '''<w:p>
          <w:pPr><w:jc w:val="center"/><w:spacing w:before="200" w:after="100"/></w:pPr>
          <w:r><w:rPr><w:b/><w:sz w:val="26"/><w:szCs w:val="26"/><w:color w:val="111111"/></w:rPr>
          <w:t>UCS 503 Software Engineering Project Report</w:t></w:r>
        </w:p>
        <w:p>
          <w:pPr><w:jc w:val="center"/><w:spacing w:before="60" w:after="360"/></w:pPr>
          <w:r><w:rPr><w:b/><w:sz w:val="24"/><w:szCs w:val="24"/><w:color w:val="C0392B"/></w:rPr>
          <w:t>END-Semester Evaluation</w:t></w:r>
        </w:p>'''
        self.body_elements.append(p_eval)

        p_sub_by = '''<w:p>
          <w:pPr><w:jc w:val="center"/><w:spacing w:before="240" w:after="80"/></w:pPr>
          <w:r><w:rPr><w:b/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>
          <w:t>Submitted by:</w:t></w:r>
        </w:p>
        <w:p>
          <w:pPr><w:jc w:val="center"/><w:spacing w:before="40" w:after="40"/></w:pPr>
          <w:r><w:rPr><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>
          <w:t>(&lt;102203001&gt;) Lehar Arora</w:t></w:r>
        </w:p>
        <w:p>
          <w:pPr><w:jc w:val="center"/><w:spacing w:before="40" w:after="40"/></w:pPr>
          <w:r><w:rPr><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>
          <w:t>(&lt;Roll Number&gt;) Team Member 2</w:t></w:r>
        </w:p>
        <w:p>
          <w:pPr><w:jc w:val="center"/><w:spacing w:before="40" w:after="40"/></w:pPr>
          <w:r><w:rPr><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>
          <w:t>(&lt;Roll Number&gt;) Team Member 3</w:t></w:r>
        </w:p>
        <w:p>
          <w:pPr><w:jc w:val="center"/><w:spacing w:before="40" w:after="200"/></w:pPr>
          <w:r><w:rPr><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>
          <w:t>(&lt;Roll Number&gt;) Team Member 4</w:t></w:r>
        </w:p>'''
        self.body_elements.append(p_sub_by)

        p_class = '''<w:p>
          <w:pPr><w:jc w:val="center"/><w:spacing w:before="100" w:after="60"/></w:pPr>
          <w:r><w:rPr><w:b/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>
          <w:t>BE Second Year, Computer Science and Engineering</w:t></w:r>
        </w:p>
        <w:p>
          <w:pPr><w:jc w:val="center"/><w:spacing w:before="40" w:after="200"/></w:pPr>
          <w:r><w:rPr><w:b/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>
          <w:t>Group No: 12</w:t></w:r>
        </w:p>'''
        self.body_elements.append(p_class)

        p_sub_to = '''<w:p>
          <w:pPr><w:jc w:val="center"/><w:spacing w:before="120" w:after="60"/></w:pPr>
          <w:r><w:rPr><w:b/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>
          <w:t>Submitted to:</w:t></w:r>
        </w:p>
        <w:p>
          <w:pPr><w:jc w:val="center"/><w:spacing w:before="40" w:after="300"/></w:pPr>
          <w:r><w:rPr><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>
          <w:t>Faculty In-Charge / Course Coordinator</w:t></w:r>
        </w:p>'''
        self.body_elements.append(p_sub_to)

        p_inst = '''<w:p>
          <w:pPr><w:jc w:val="center"/><w:spacing w:before="300" w:after="60"/></w:pPr>
          <w:r><w:rPr><w:b/><w:sz w:val="26"/><w:szCs w:val="26"/><w:color w:val="8A1538"/></w:rPr>
          <w:t>THAPAR INSTITUTE OF ENGINEERING &amp; TECHNOLOGY</w:t></w:r>
        </w:p>
        <w:p>
          <w:pPr><w:jc w:val="center"/><w:spacing w:before="40" w:after="80"/></w:pPr>
          <w:r><w:rPr><w:i/><w:sz w:val="20"/><w:szCs w:val="20"/><w:color w:val="555555"/></w:rPr>
          <w:t>(Deemed to be University)</w:t></w:r>
        </w:p>
        <w:p>
          <w:pPr><w:jc w:val="center"/><w:spacing w:before="80" w:after="40"/></w:pPr>
          <w:r><w:rPr><w:b/><w:sz w:val="22"/><w:szCs w:val="22"/></w:rPr>
          <w:t>Computer Science and Engineering Department</w:t></w:r>
        </w:p>
        <w:p>
          <w:pPr><w:jc w:val="center"/><w:spacing w:before="40" w:after="80"/></w:pPr>
          <w:r><w:rPr><w:b/><w:sz w:val="22"/><w:szCs w:val="22"/></w:rPr>
          <w:t>TIET, Patiala</w:t></w:r>
        </w:p>
        <w:p>
          <w:pPr><w:jc w:val="center"/><w:spacing w:before="80" w:after="100"/></w:pPr>
          <w:r><w:rPr><w:b/><w:sz w:val="24"/><w:szCs w:val="24"/><w:color w:val="C0392B"/></w:rPr>
          <w:t>November 2026</w:t></w:r>
        </w:p>'''
        self.body_elements.append(p_inst)
        self.add_page_break()

    def add_table_of_contents(self):
        self.add_heading_1("TABLE OF CONTENTS")
        headers = ["S.No.", "Assignment / Section Name", "Page No."]
        rows = [
            ["1.", "Project Selection Phase", "3"],
            ["1.1", "Software Bid", "3"],
            ["1.2", "Project Overview", "4"],
            ["2.", "Analysis Phase", "6"],
            ["2.1", "Use Cases", "6"],
            ["2.1.1", "Use-Case Diagrams", "6"],
            ["2.1.2", "Use Case Templates", "8"],
            ["2.2", "Activity Diagram and Swimlane Diagrams", "10"],
            ["2.3", "Data Flow Diagrams (DFDs)", "12"],
            ["2.3.1", "DFD Level 0 (Context Diagram)", "12"],
            ["2.3.2", "DFD Level 1 (System Decomposition)", "13"],
            ["2.3.3", "DFD Level 2 (Sub-Module Data Flows)", "14"],
            ["2.4", "Software Requirement Specification in IEEE Format (IEEE 830)", "15"],
            ["2.5", "User Stories and Story Cards", "19"],
            ["3.", "Design Phase (At least two significant cases of each diagram)", "21"],
            ["3.1", "Class Diagram", "21"],
            ["3.2", "Sequence Diagram (Case 1: Eligibility & Case 2: Readiness)", "23"],
            ["3.3", "Collaboration Diagram (Communication Diagrams)", "26"],
            ["3.4", "State Chart Diagrams (Application & Document Lifecycle)", "28"],
            ["4.", "Implementation", "30"],
            ["4.1", "Component Diagrams", "30"],
            ["4.2", "Deployment Diagrams", "31"],
            ["4.3", "Screenshots & Feature Walkthroughs", "32"],
            ["5.", "Testing", "35"],
            ["5.1", "Test Plan", "35"],
            ["5.2", "Test Cases (38 Comprehensive Automation Cases)", "36"],
            ["5.3", "Test Reports by Peers & Remediation Summary", "40"]
        ]
        self.add_table(headers, rows)
        self.add_page_break()

    def add_heading_1(self, text):
        p = f'''<w:p>
          <w:pPr>
            <w:pStyle w:val="Heading1"/>
            <w:spacing w:before="360" w:after="140"/>
            <w:jc w:val="left"/>
          </w:pPr>
          <w:r>
            <w:rPr>
              <w:b/>
              <w:sz w:val="32"/>
              <w:szCs w:val="32"/>
              <w:color w:val="1B365D"/>
            </w:rPr>
            <w:t>{self._escape(text)}</w:t>
          </w:r>
        </w:p>'''
        self.body_elements.append(p)

    def add_heading_2(self, text):
        p = f'''<w:p>
          <w:pPr>
            <w:pStyle w:val="Heading2"/>
            <w:spacing w:before="260" w:after="100"/>
            <w:jc w:val="left"/>
          </w:pPr>
          <w:r>
            <w:rPr>
              <w:b/>
              <w:sz w:val="28"/>
              <w:szCs w:val="28"/>
              <w:color w:val="2B547E"/>
            </w:rPr>
            <w:t>{self._escape(text)}</w:t>
          </w:r>
        </w:p>'''
        self.body_elements.append(p)

    def add_heading_3(self, text):
        p = f'''<w:p>
          <w:pPr>
            <w:pStyle w:val="Heading3"/>
            <w:spacing w:before="180" w:after="80"/>
            <w:jc w:val="left"/>
          </w:pPr>
          <w:r>
            <w:rPr>
              <w:b/>
              <w:sz w:val="24"/>
              <w:szCs w:val="24"/>
              <w:color w:val="333333"/>
            </w:rPr>
            <w:t>{self._escape(text)}</w:t>
          </w:r>
        </w:p>'''
        self.body_elements.append(p)

    def add_paragraph(self, text, bold=False, italic=False, align="both"):
        b_tag = "<w:b/>" if bold else ""
        i_tag = "<w:i/>" if italic else ""
        p = f'''<w:p>
          <w:pPr>
            <w:jc w:val="{align}"/>
            <w:spacing w:line="276" w:lineRule="auto" w:after="120"/>
          </w:pPr>
          <w:r>
            <w:rPr>
              <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
              <w:sz w:val="24"/>
              <w:szCs w:val="24"/>
              {b_tag}
              {i_tag}
            </w:rPr>
            <w:t xml:space="preserve">{self._escape(text)}</w:t>
          </w:r>
        </w:p>'''
        self.body_elements.append(p)

    def add_bullet(self, bold_prefix, text):
        p = f'''<w:p>
          <w:pPr>
            <w:jc w:val="both"/>
            <w:spacing w:line="276" w:lineRule="auto" w:after="80"/>
            <w:ind w:left="400" w:hanging="240"/>
          </w:pPr>
          <w:r>
            <w:rPr>
              <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
              <w:sz w:val="24"/>
              <w:szCs w:val="24"/>
              <w:b/>
              <w:color w:val="1B365D"/>
            </w:rPr>
            <w:t xml:space="preserve">&#8226;  {self._escape(bold_prefix)} </w:t>
          </w:r>
          <w:r>
            <w:rPr>
              <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
              <w:sz w:val="24"/>
              <w:szCs w:val="24"/>
            </w:rPr>
            <w:t xml:space="preserve">{self._escape(text)}</w:t>
          </w:r>
        </w:p>'''
        self.body_elements.append(p)

    def add_page_break(self):
        p = '''<w:p><w:r><w:br w:type="page"/></w:r></w:p>'''
        self.body_elements.append(p)

    def add_table(self, headers, rows):
        col_count = len(headers)
        total_width = 9000
        col_width = int(total_width / col_count)
        
        tbl_xml = ['''<w:tbl>
          <w:tblPr>
            <w:tblW w:w="9000" w:type="dxa"/>
            <w:jc w:val="center"/>
            <w:tblBorders>
              <w:top w:val="single" w:sz="6" w:space="0" w:color="CCCCCC"/>
              <w:left w:val="none"/>
              <w:bottom w:val="single" w:sz="8" w:space="0" w:color="1B365D"/>
              <w:right w:val="none"/>
              <w:insideH w:val="single" w:sz="4" w:space="0" w:color="E5E5E5"/>
              <w:insideV w:val="none"/>
            </w:tblBorders>
          </w:tblPr>''']
        
        tbl_xml.append('<w:tr><w:trPr><w:tblHeader/></w:trPr>')
        for h in headers:
            tbl_xml.append(f'''<w:tc>
              <w:tcPr>
                <w:tcW w:w="{col_width}" w:type="dxa"/>
                <w:shd w:val="clear" w:color="auto" w:fill="EBF2FA"/>
                <w:tcMar><w:top w:w="120" w:type="dxa"/><w:bottom w:w="120" w:type="dxa"/><w:left w:w="120" w:type="dxa"/><w:right w:w="120" w:type="dxa"/></w:tcMar>
              </w:tcPr>
              <w:p>
                <w:pPr><w:jc w:val="left"/><w:spacing w:before="40" w:after="40"/></w:pPr>
                <w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:b/><w:sz w:val="22"/><w:szCs w:val="22"/><w:color w:val="1B365D"/></w:rPr><w:t>{self._escape(h)}</w:t></w:r>
              </w:p>
            </w:tc>''')
        tbl_xml.append('</w:tr>')
        
        for r_idx, row in enumerate(rows):
            fill_color = "F9FBFC" if r_idx % 2 == 1 else "FFFFFF"
            tbl_xml.append('<w:tr>')
            for cell in row:
                tbl_xml.append(f'''<w:tc>
                  <w:tcPr>
                    <w:tcW w:w="{col_width}" w:type="dxa"/>
                    <w:shd w:val="clear" w:color="auto" w:fill="{fill_color}"/>
                    <w:tcMar><w:top w:w="100" w:type="dxa"/><w:bottom w:w="100" w:type="dxa"/><w:left w:w="120" w:type="dxa"/><w:right w:w="120" w:type="dxa"/></w:tcMar>
                  </w:tcPr>
                  <w:p>
                    <w:pPr><w:jc w:val="both"/><w:spacing w:line="240" w:lineRule="auto" w:before="30" w:after="30"/></w:pPr>
                    <w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:sz w:val="21"/><w:szCs w:val="21"/></w:rPr><w:t>{self._escape(cell)}</w:t></w:r>
                  </w:p>
                </w:tc>''')
            tbl_xml.append('</w:tr>')
        
        tbl_xml.append('</w:tbl>')
        tbl_xml.append('<w:p><w:pPr><w:spacing w:before="60" w:after="120"/></w:pPr></w:p>')
        self.body_elements.append(''.join(tbl_xml))

    def save(self, filepath):
        content_types = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Default Extension="png" ContentType="image/png"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
  <Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>
</Types>'''

        pkg_rels = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>'''

        # Document relationships including all images
        doc_rel_entries = [
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>',
            '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/>'
        ]
        for rel_id, img_filename, _ in self.images:
            doc_rel_entries.append(
                f'<Relationship Id="{rel_id}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{img_filename}"/>'
            )

        doc_rels = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  {''.join(doc_rel_entries)}
</Relationships>'''

        settings = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:defaultTabStop w:val="720"/>
  <w:characterSpacingControl w:val="doNotCompress"/>
</w:settings>'''

        styles = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:docDefaults>
    <w:rPrDefault>
      <w:rPr>
        <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
        <w:sz w:val="24"/>
        <w:szCs w:val="24"/>
        <w:lang w:val="en-US"/>
      </w:rPr>
    </w:rPrDefault>
    <w:pPrDefault>
      <w:pPr>
        <w:jc w:val="both"/>
        <w:spacing w:line="276" w:lineRule="auto" w:after="120"/>
      </w:pPr>
    </w:pPrDefault>
  </w:docDefaults>
  
  <w:style w:type="paragraph" w:styleId="Normal" w:default="1">
    <w:name w:val="Normal"/>
    <w:pPr>
      <w:jc w:val="both"/>
      <w:spacing w:line="276" w:lineRule="auto" w:after="120"/>
    </w:pPr>
    <w:rPr>
      <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
      <w:sz w:val="24"/>
      <w:szCs w:val="24"/>
    </w:rPr>
  </w:style>

  <w:style w:type="paragraph" w:styleId="Heading1">
    <w:name w:val="heading 1"/>
    <w:pPr>
      <w:spacing w:before="360" w:after="140"/>
      <w:jc w:val="left"/>
      <w:outlineLvl w:val="0"/>
    </w:pPr>
    <w:rPr>
      <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
      <w:b/>
      <w:color w:val="1B365D"/>
      <w:sz w:val="32"/>
      <w:szCs w:val="32"/>
    </w:rPr>
  </w:style>

  <w:style w:type="paragraph" w:styleId="Heading2">
    <w:name w:val="heading 2"/>
    <w:pPr>
      <w:spacing w:before="260" w:after="100"/>
      <w:jc w:val="left"/>
      <w:outlineLvl w:val="1"/>
    </w:pPr>
    <w:rPr>
      <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
      <w:b/>
      <w:color w:val="2B547E"/>
      <w:sz w:val="28"/>
      <w:szCs w:val="28"/>
    </w:rPr>
  </w:style>

  <w:style w:type="paragraph" w:styleId="Heading3">
    <w:name w:val="heading 3"/>
    <w:pPr>
      <w:spacing w:before="180" w:after="80"/>
      <w:jc w:val="left"/>
      <w:outlineLvl w:val="2"/>
    </w:pPr>
    <w:rPr>
      <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
      <w:b/>
      <w:color w:val="333333"/>
      <w:sz w:val="24"/>
      <w:szCs w:val="24"/>
    </w:rPr>
  </w:style>
</w:styles>'''

        sectPr = '''<w:sectPr>
          <w:pgSz w:w="11906" w:h="16838"/>
          <w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="720" w:footer="720" w:gutter="0"/>
        </w:sectPr>'''

        document_xml = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
            xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
            xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"
            xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing">
  <w:body>
    {''.join(self.body_elements)}
    {sectPr}
  </w:body>
</w:document>'''

        with zipfile.ZipFile(filepath, 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr('[Content_Types].xml', content_types)
            z.writestr('_rels/.rels', pkg_rels)
            z.writestr('word/_rels/document.xml.rels', doc_rels)
            z.writestr('word/settings.xml', settings)
            z.writestr('word/styles.xml', styles)
            z.writestr('word/document.xml', document_xml)
            for _, img_filename, img_bytes in self.images:
                z.writestr(f"word/media/{img_filename}", img_bytes)
