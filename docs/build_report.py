"""Build the publication-grade Leeds Beckett COMP637 Practical Experience Report (.docx)."""

import json
import pathlib
import re
import sys
from PIL import Image
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "docs"))

from report_sections_1_2_5 import (  # noqa: E402
    PROVIDER_COMPARISON_TABLE,
    REPORT_META,
    SECTION_1_INTRO,
    SECTION_2_1_DEFINITION,
    SECTION_2_2_SERVICE_MODELS,
    SECTION_2_3_DEPLOYMENT_MODELS,
    SECTION_2_4_PROVIDERS,
    SECTION_2_5_JUSTIFICATION,
    SERVICE_MODEL_TABLE,
)
from report_sections_3_4 import build_section_3_and_4  # noqa: E402


NAVY = RGBColor(0x0F, 0x1B, 0x2D)
BLUE = RGBColor(0x0F, 0x52, 0xBA)
MUTED = RGBColor(0x47, 0x55, 0x69)
DARK = RGBColor(0x1E, 0x29, 0x3B)

# Structured Harvard references: list of (prefix, italic_title, suffix) for strict Leeds Beckett formatting
STRUCTURED_REFERENCES = [
    ("Amazon Web Services (2026a) ", "Amazon Aurora User Guide: Working with Aurora PostgreSQL and Serverless v2", ". Available at: https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/Aurora.AuroraPostgreSQL.html (Accessed: 27 December 2026)."),
    ("Amazon Web Services (2026b) ", "Amazon Compute Service Level Agreement", ". Available at: https://aws.amazon.com/compute/sla/ (Accessed: 27 December 2026)."),
    ("Amazon Web Services (2026c) ", "Amazon RDS and Amazon Aurora Service Level Agreement", ". Available at: https://aws.amazon.com/rds/sla/ (Accessed: 27 December 2026)."),
    ("Amazon Web Services (2026d) ", "AWS Elastic Beanstalk Developer Guide: Deploying Python Applications", ". Available at: https://docs.aws.amazon.com/elasticbeanstalk/latest/dg/create-deploy-python-apps.html (Accessed: 27 December 2026)."),
    ("Amazon Web Services (2026e) ", "Amazon EC2 On-Demand Pricing and Amazon Aurora Pricing", ". Available at: https://aws.amazon.com/rds/aurora/pricing/ (Accessed: 27 December 2026)."),
    ("Amazon Web Services (2026f) ", "Shared Responsibility Model", ". Available at: https://aws.amazon.com/compliance/shared-responsibility-model/ (Accessed: 27 December 2026)."),
    ("Amazon Web Services (2026g) ", "IAM Database Authentication for MariaDB, MySQL, and PostgreSQL", ". Available at: https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/UsingWithRDS.IAMDBAuth.html (Accessed: 27 December 2026)."),
    ("Armbrust, M., Fox, A., Griffith, R., Joseph, A.D., Katz, R., Konwinski, A., Lee, G., Patterson, D., Rabkin, A., Stoica, I. and Zaharia, M. (2010) 'A view of cloud computing', ", "Communications of the ACM", ", 53(4), pp. 50–58. doi: 10.1145/1721654.1721672."),
    ("Baldini, I., Castro, P., Chang, K., Cheng, P., Fink, S., Ishakian, V., Mitchell, N., Muthusamy, V., Rabbah, R., Slominski, A. and Suter, P. (2017) 'Serverless computing: current trends and open problems', in Chaudhary, S., Somani, G. and Buyya, R. (eds.) ", "Research Advances in Cloud Computing", ". Singapore: Springer, pp. 1–20. doi: 10.1007/978-981-10-5026-8_1."),
    ("Buyya, R., Yeo, C.S., Venugopal, S., Broberg, J. and Brandic, I. (2009) 'Cloud computing and emerging IT platforms: Vision, hype, and reality for delivering computing as the 5th utility', ", "Future Generation Computer Systems", ", 25(6), pp. 599–616. doi: 10.1016/j.future.2008.12.001."),
    ("FastAPI (2026) ", "FastAPI Framework Documentation", ". Available at: https://fastapi.tiangolo.com/ (Accessed: 27 December 2026)."),
    ("Fielding, R.T. (2000) ", "Architectural Styles and the Design of Network-based Software Architectures", ". PhD thesis. University of California, Irvine."),
    ("Google Cloud (2026a) ", "Service Level Agreements: Compute Engine, App Engine, Cloud Run, and Cloud SQL", ". Available at: https://cloud.google.com/terms/sla (Accessed: 27 December 2026)."),
    ("Google Cloud (2026b) ", "Google Cloud Pricing: Compute Engine and Cloud SQL", ". Available at: https://cloud.google.com/sql/pricing (Accessed: 27 December 2026)."),
    ("Jonas, E., Schleier-Smith, J., Sreekanti, V., Tsai, C.C., Khandelwal, A., Pu, Q., Shankar, V., Carreira, J., Krauth, K., Yadwadkar, N., Gonzalez, J.E., Popa, R.A., Stoica, I. and Patterson, D.A. (2019) ", "Cloud Programming Simplified: A Berkeley View on Serverless Computing", ". Technical Report UCB/EECS-2019-3. University of California, Berkeley."),
    ("Marinescu, D.C. (2022) ", "Cloud Computing: Theory and Practice", ". 3rd edn. Cambridge, MA: Morgan Kaufmann."),
    ("Marston, S., Li, Z., Bandyopadhyay, S., Zhang, J. and Ghalsasi, A. (2011) 'Cloud computing — The business perspective', ", "Decision Support Systems", ", 51(1), pp. 176–189. doi: 10.1016/j.dss.2010.12.006."),
    ("Mell, P. and Grance, T. (2011) ", "The NIST Definition of Cloud Computing", ". NIST Special Publication 800-145. Gaithersburg, MD: National Institute of Standards and Technology. doi: 10.6028/NIST.SP.800-145."),
    ("Microsoft Azure (2026a) ", "Service Level Agreements (SLA) Summary for Online Services", ". Available at: https://www.microsoft.com/licensing/docs/view/Service-Level-Agreements-SLA-for-Online-Services (Accessed: 27 December 2026)."),
    ("Microsoft Azure (2026b) ", "App Service Pricing — Linux Plans", ". Available at: https://azure.microsoft.com/en-us/pricing/details/app-service/linux/ (Accessed: 27 December 2026)."),
    ("Opara-Martins, J., Sahandi, R. and Tian, F. (2016) 'Critical analysis of vendor lock-in and its impact on cloud computing migration: a business perspective', ", "Journal of Cloud Computing", ", 5(4), pp. 1–18. doi: 10.1186/s13677-016-0054-z."),
    ("Vaquero, L.M., Rodero-Merino, L., Caceres, J. and Lindner, M. (2009) 'A break in the clouds: towards a cloud definition', ", "ACM SIGCOMM Computer Communication Review", ", 39(1), pp. 50–55. doi: 10.1145/1496091.1496100."),
    ("Verbitski, A., Gupta, A., Saha, D., Brahmadesam, M., Gupta, K., Mittal, R., Krishnamurthy, S., Maurice, S., Kharatishvili, T. and Bao, X. (2017) 'Amazon Aurora: Design considerations for high throughput cloud-native relational databases', in ", "Proceedings of the 2017 ACM International Conference on Management of Data (SIGMOD '17)", ". Chicago, IL, 14–19 May. New York: ACM, pp. 1041–1052. doi: 10.1145/3035918.3056101."),
    ("Zhang, Q., Cheng, L. and Boutaba, R. (2010) 'Cloud computing: state-of-the-art and research challenges', ", "Journal of Internet Services and Applications", ", 1(1), pp. 7–18. doi: 10.1007/s13174-010-0007-6."),
]

BOLD_LEADIN_RE = re.compile(
    r"^(Step \d+ — [^:]+:|Monitoring, Health Checks, and Logging:|Updates, Rollbacks, and Underlying Server Access:|Scaling Architecture, Cost Control, and Honest Limitations:)\s*(.*)$"
)


def set_cell_shading(cell, fill_hex: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=65, bottom=65, left=100, right=100) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_row_cant_split(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))


def set_row_header(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))


def set_table_borders(tbl, color_hex="CBD5E1") -> None:
    tblPr = tbl._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{color_hex}"/>'
        f'<w:bottom w:val="single" w:sz="8" w:space="0" w:color="0F1B2D"/>'
        f'<w:left w:val="none"/>'
        f'<w:right w:val="none"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{color_hex}"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="E2E8F0"/>'
        f"</w:tblBorders>"
    )
    tblPr.append(borders)


def add_page_number_footer(section) -> None:
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r1 = p.add_run(f"COMP637 Practical Experience Report  |  {REPORT_META['student_name']} ({REPORT_META['student_id']})  |  Page ")
    r1.font.name = "Calibri"
    r1.font.size = Pt(9)
    r1.font.color.rgb = MUTED

    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    p._p.append(fld)


def add_heading_styled(doc: Document, text: str, level: int) -> None:
    p = doc.add_heading(text, level=level)
    for run in p.runs:
        run.font.name = "Calibri"
        run.font.color.rgb = NAVY if level == 1 else BLUE
        if level == 1:
            run.font.size = Pt(14.5)
        elif level == 2:
            run.font.size = Pt(12)
        else:
            run.font.size = Pt(11)
    p.paragraph_format.space_before = Pt(11 if level == 1 else 7)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True


def add_body_paragraphs(doc: Document, paragraphs: list[str]) -> None:
    for text in paragraphs:
        p = doc.add_paragraph()
        # Left-aligned eliminates awkward stretched rivers around URLs and technical tokens
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_after = Pt(5.5)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.widow_control = True

        m = BOLD_LEADIN_RE.match(text)
        if m:
            r_lead = p.add_run(m.group(1) + " ")
            r_lead.bold = True
            r_lead.font.name = "Calibri"
            r_lead.font.size = Pt(10.5)
            r_lead.font.color.rgb = NAVY
            r_rest = p.add_run(m.group(2))
            r_rest.font.name = "Calibri"
            r_rest.font.size = Pt(10.5)
            r_rest.font.color.rgb = DARK
        else:
            run = p.add_run(text)
            run.font.name = "Calibri"
            run.font.size = Pt(10.5)
            run.font.color.rgb = DARK


def add_code_block(doc: Document, caption: str, code: str) -> None:
    cap = doc.add_paragraph()
    cap.paragraph_format.space_before = Pt(6)
    cap.paragraph_format.space_after = Pt(2)
    cap.paragraph_format.keep_with_next = True
    r = cap.add_run(caption)
    r.bold = True
    r.italic = True
    r.font.name = "Calibri"
    r.font.size = Pt(9.5)
    r.font.color.rgb = MUTED

    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_row_cant_split(tbl.rows[0])
    cell = tbl.cell(0, 0)
    cell.width = Inches(6.5)
    set_cell_shading(cell, "F1F5F9")
    set_cell_margins(cell, top=90, bottom=90, left=130, right=130)
    set_table_borders(tbl, color_hex="CBD5E1")
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.05
    run = p.add_run(code)
    run.font.name = "Menlo"
    run.font.size = Pt(8.2)
    run.font.color.rgb = NAVY
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(3)


def add_styled_table(doc: Document, caption: str, rows: list[list[str]], col_widths_in: list[float]) -> None:
    cap = doc.add_paragraph()
    cap.paragraph_format.space_before = Pt(7)
    cap.paragraph_format.space_after = Pt(3)
    cap.paragraph_format.keep_with_next = True
    r = cap.add_run(caption)
    r.bold = True
    r.font.name = "Calibri"
    r.font.size = Pt(10)
    r.font.color.rgb = NAVY

    tbl = doc.add_table(rows=len(rows), cols=len(rows[0]))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_table_borders(tbl)

    for r_idx, row_vals in enumerate(rows):
        row = tbl.rows[r_idx]
        set_row_cant_split(row)
        if r_idx == 0:
            set_row_header(row)
        for c_idx, val in enumerate(row_vals):
            cell = row.cells[c_idx]
            cell.width = Inches(col_widths_in[c_idx])
            set_cell_margins(cell, top=55, bottom=55, left=85, right=85)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.08
            run = p.add_run(val)
            run.font.name = "Calibri"
            run.font.size = Pt(9.2)
            if r_idx == 0:
                set_cell_shading(cell, "0F1B2D")
                run.bold = True
                run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            else:
                if r_idx % 2 == 0:
                    set_cell_shading(cell, "F8FAFC")
                if c_idx == 0:
                    run.bold = True
                run.font.color.rgb = DARK
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(3)


def add_figure(doc: Document, img_path: pathlib.Path, caption: str, max_width_in: float = 6.0, max_height_in: float = 5.4) -> None:
    if not img_path.exists():
        print(f"WARNING: missing figure {img_path}")
        return
    with Image.open(img_path) as im:
        w_px, h_px = im.size
    aspect = h_px / w_px
    width_in = max_width_in
    if width_in * aspect > max_height_in:
        width_in = max_height_in / aspect

    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(5)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(img_path), width=Inches(width_in))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_after = Pt(7)
    r = p_cap.add_run(caption)
    r.italic = True
    r.font.name = "Calibri"
    r.font.size = Pt(9.2)
    r.font.color.rgb = MUTED


def add_toc_field(doc: Document) -> None:
    """Insert a clean, readable static TOC table alongside Word heading structure."""
    toc_rows = [
        ["Section", "Title"],
        ["1", "Introduction"],
        ["2", "Overview of Cloud Computing Technologies"],
        ["  2.1", "Definition of Cloud Computing and its characteristics"],
        ["  2.2", "Cloud computing service models"],
        ["  2.3", "Cloud computing deployment models"],
        ["  2.4", "Cloud computing providers"],
        ["  2.5", "Selection and justification of the cloud provider, the service model and implementation technology"],
        ["3", "Development and Deployment of the Cloud Service"],
        ["  3.1", "Service and Client Development"],
        ["    3.1.1", "Service specification"],
        ["    3.1.2", "Service development and implementation"],
        ["    3.1.3", "Client development and implementation"],
        ["    3.1.4", "Local service testing"],
        ["  3.2", "Service Deployment with the Cloud Provider"],
        ["  3.3", "Service management"],
        ["4", "Conclusion"],
        ["5", "References"],
    ]
    tbl = doc.add_table(rows=len(toc_rows), cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_table_borders(tbl, color_hex="E2E8F0")
    for r_idx, (sec_num, title) in enumerate(toc_rows):
        row = tbl.rows[r_idx]
        set_row_cant_split(row)
        c0, c1 = row.cells[0], row.cells[1]
        c0.width = Inches(0.85)
        c1.width = Inches(5.65)
        for c_idx, (cell, val) in enumerate([(c0, sec_num), (c1, title)]):
            set_cell_margins(cell, top=48, bottom=48, left=80, right=80)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            run = p.add_run(val)
            run.font.name = "Calibri"
            run.font.size = Pt(10 if r_idx > 0 else 9.5)
            if r_idx == 0:
                set_cell_shading(cell, "0F1B2D")
                run.bold = True
                run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            else:
                is_top = not sec_num.startswith(" ")
                if is_top:
                    set_cell_shading(cell, "F1F5F9")
                    run.bold = True
                    run.font.color.rgb = NAVY
                else:
                    run.font.color.rgb = DARK


def build_report(meta_json_path: pathlib.Path, out_path: pathlib.Path) -> None:
    live = json.loads(meta_json_path.read_text())
    s34 = build_section_3_and_4(
        live_url=live["live_url"],
        aurora_endpoint=live["aurora_endpoint"],
        eb_env_name=live["eb_env_name"],
        ec2_instance_id=live["ec2_instance_id"],
        health_json=live["health_json"],
        version_label=live["version_label"],
    )

    body_words_bucket: list[str] = []
    for chunk in [
        SECTION_1_INTRO,
        SECTION_2_1_DEFINITION,
        SECTION_2_2_SERVICE_MODELS,
        SECTION_2_3_DEPLOYMENT_MODELS,
        SECTION_2_4_PROVIDERS,
        SECTION_2_5_JUSTIFICATION,
        s34["3_1_intro"],
        s34["3_1_1_spec"],
        s34["3_1_2_service_impl"],
        s34["3_1_3_client_impl"],
        s34["3_1_4_local_testing"],
        s34["3_2_deployment"],
        s34["3_3_management"],
        s34["4_conclusion"],
    ]:
        body_words_bucket.extend(chunk)
    exact_body_words = sum(len(p.split()) for p in body_words_bucket)
    print(f"Body prose word count: {exact_body_words}")

    doc = Document()
    for section in doc.sections:
        section.top_margin = Inches(0.85)
        section.bottom_margin = Inches(0.85)
        section.left_margin = Inches(0.95)
        section.right_margin = Inches(0.95)
        add_page_number_footer(section)

    # === Cover Page ===
    p_uni = doc.add_paragraph()
    p_uni.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_uni.paragraph_format.space_before = Pt(34)
    r = p_uni.add_run("Leeds Beckett University")
    r.bold = True
    r.font.name = "Calibri"
    r.font.size = Pt(22)
    r.font.color.rgb = NAVY

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(28)
    r = p_sub.add_run("School of Built Environment, Engineering and Computing\nDelivered at The British College, Nepal")
    r.font.name = "Calibri"
    r.font.size = Pt(11.5)
    r.font.color.rgb = MUTED

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_after = Pt(30)
    r = p_title.add_run(REPORT_META["title"])
    r.bold = True
    r.font.name = "Calibri"
    r.font.size = Pt(16)
    r.font.color.rgb = BLUE

    meta_rows = [
        ["Field", "Details"],
        ["Module", REPORT_META["module"]],
        ["Assessment", "Coursework 1 — Practical Experience Report (50%)"],
        ["Student Name", REPORT_META["student_name"]],
        ["Student ID", REPORT_META["student_id"]],
        ["Academic Year", REPORT_META["year"]],
        ["Word Count (Body)", f"{exact_body_words:,} words (excluding front matter, tables, listings, captions & references)"],
        ["Live Cloud Service", live["live_url"]],
        ["GitHub Repository", REPORT_META["github_url"]],
    ]
    add_styled_table(doc, "Submission Details", meta_rows, [1.8, 4.7])
    doc.add_page_break()

    # === Table of Contents ===
    add_heading_styled(doc, "Contents", level=1)
    add_toc_field(doc)
    doc.add_page_break()

    # === 1. Introduction ===
    add_heading_styled(doc, "1. Introduction", level=1)
    add_body_paragraphs(doc, SECTION_1_INTRO)

    # === 2. Overview of Cloud Computing Technologies ===
    add_heading_styled(doc, "2. Overview of Cloud Computing Technologies", level=1)

    add_heading_styled(doc, "2.1 Definition of Cloud Computing and its characteristics", level=2)
    add_body_paragraphs(doc, SECTION_2_1_DEFINITION)

    add_heading_styled(doc, "2.2 Cloud computing service models", level=2)
    add_body_paragraphs(doc, SECTION_2_2_SERVICE_MODELS)
    add_styled_table(
        doc,
        "Table 1: Critical Comparison of Cloud Service Models for ServerPulse Cloud",
        SERVICE_MODEL_TABLE,
        [1.25, 1.15, 1.35, 1.35, 1.4],
    )

    add_heading_styled(doc, "2.3 Cloud computing deployment models", level=2)
    add_body_paragraphs(doc, SECTION_2_3_DEPLOYMENT_MODELS)

    add_heading_styled(doc, "2.4 Cloud computing providers", level=2)
    add_body_paragraphs(doc, SECTION_2_4_PROVIDERS)
    add_styled_table(
        doc,
        "Table 2: Comparative Analysis of AWS, Microsoft Azure, and Google Cloud Platform (Prices and SLAs Accessed 27 December 2026)",
        PROVIDER_COMPARISON_TABLE,
        [1.25, 1.8, 1.7, 1.75],
    )

    add_heading_styled(doc, "2.5 Selection and justification of the cloud provider, the service model and implementation technology", level=2)
    add_body_paragraphs(doc, SECTION_2_5_JUSTIFICATION)

    # === 3. Development and Deployment of the Cloud Service ===
    add_heading_styled(doc, "3. Development and Deployment of the Cloud Service", level=1)

    add_heading_styled(doc, "3.1 Service and Client Development", level=2)
    add_body_paragraphs(doc, s34["3_1_intro"])

    add_heading_styled(doc, "3.1.1 Service specification", level=3)
    add_body_paragraphs(doc, s34["3_1_1_spec"])
    add_styled_table(
        doc,
        "Table 3: Functional and Non-Functional Requirements Specification",
        s34["requirements_table"],
        [0.75, 1.15, 4.6],
    )
    add_styled_table(
        doc,
        "Table 4: ServerPulse Cloud REST API Endpoint Specification (/api/v1)",
        s34["api_table"],
        [2.05, 1.95, 2.5],
    )
    add_figure(doc, ROOT / "docs/diagrams/01-use-case.png", "Figure 1: UML Use-Case Diagram illustrating actors, telemetry evaluation, and automated incident workflows.", max_width_in=6.1, max_height_in=4.0)
    add_figure(doc, ROOT / "docs/diagrams/02-component-architecture.png", "Figure 2: Cloud Component and Deployment Architecture on AWS Elastic Beanstalk and Amazon Aurora PostgreSQL.", max_width_in=6.2, max_height_in=4.0)

    add_heading_styled(doc, "3.1.2 Service development and implementation", level=3)
    add_body_paragraphs(doc, s34["3_1_2_service_impl"])
    add_figure(doc, ROOT / "docs/diagrams/03-sequence-telemetry.png", "Figure 3: UML Sequence Diagram showing telemetry validation, ACID Aurora persistence, and SLA calculation.", max_width_in=6.1, max_height_in=4.0)
    add_code_block(doc, "Listing 1: Dynamic AWS IAM Database Authentication Token Injection (app/database.py)", s34["code_listing_1"])
    add_code_block(doc, "Listing 2: Weighted Health Score and 30-Day SLA Error Budget Calculation (app/engine.py)", s34["code_listing_2"])

    add_heading_styled(doc, "3.1.3 Client development and implementation", level=3)
    add_body_paragraphs(doc, s34["3_1_3_client_impl"])
    add_code_block(doc, "Listing 3: Browser Fetch REST Client and Live JSON API Inspector (static/app.js)", s34["code_listing_3"])

    add_heading_styled(doc, "3.1.4 Local service testing", level=3)
    add_body_paragraphs(doc, s34["3_1_4_local_testing"])
    add_styled_table(
        doc,
        "Table 5: Automated Local Unit and Integration Test Matrix (14/14 Passed)",
        s34["test_table"],
        [0.62, 1.88, 1.6, 1.82, 0.58],
    )
    add_figure(doc, ROOT / "docs/evidence/03-local-pytest.png", "Figure 4: Local pytest suite execution (14/14 passing) and incremental GitHub milestone commit log.", max_width_in=5.9, max_height_in=4.2)
    add_figure(doc, ROOT / "docs/evidence/01-local-dashboard.png", "Figure 5: Local browser Operations Dashboard client verified against Uvicorn on localhost.", max_width_in=5.7, max_height_in=4.6)
    add_figure(doc, ROOT / "docs/evidence/02-local-swagger.png", "Figure 6: Auto-generated OpenAPI 3.1 Swagger interface (/docs) verified locally.", max_width_in=5.8, max_height_in=4.2)

    add_heading_styled(doc, "3.2 Service Deployment with the Cloud Provider", level=2)
    add_body_paragraphs(doc, s34["3_2_deployment"])
    add_figure(doc, ROOT / "docs/evidence/04-aws-live-dashboard.png", f"Figure 7: Live Browser Operations Dashboard deployed on AWS Elastic Beanstalk ({live['live_url']}) connected to Amazon Aurora PostgreSQL (IAM Auth).", max_width_in=5.6, max_height_in=5.4)
    add_figure(doc, ROOT / "docs/evidence/05-aws-live-incident-sla-clean.png", "Figure 8: Live critical HTTP 503 telemetry spike auto-opening a CRITICAL incident, breaching SLA compliance, and displaying raw REST JSON in the API Inspector.", max_width_in=5.6, max_height_in=5.1)
    add_figure(doc, ROOT / "docs/evidence/06-aws-live-resolved-clean.png", "Figure 9: Live incident resolution confirmed via the Operations Dashboard client with updated Aurora state.", max_width_in=5.6, max_height_in=5.0)
    add_figure(doc, ROOT / "docs/evidence/07-aws-live-swagger.png", f"Figure 10: Live OpenAPI 3.1 Swagger documentation served directly from {live['live_url']}/docs.", max_width_in=5.5, max_height_in=5.0)
    add_figure(doc, ROOT / "docs/evidence/08-aws-cli-eb-aurora.png", "Figure 11: Verified AWS CLI deployment evidence showing live Elastic Beanstalk Enhanced Health (OK), underlying EC2 instance, Amazon Aurora PostgreSQL 17.9 Serverless v2 cluster, and live cURL /api/v1/health response.", max_width_in=5.9, max_height_in=4.8)
    add_figure(doc, ROOT / "docs/evidence/09-aws-github-repo.png", "Figure 12: Live GitHub repository (Kusal069/serverpulse-cloud) demonstrating incremental source control commits.", max_width_in=5.8, max_height_in=4.5)

    add_heading_styled(doc, "3.3 Service management", level=2)
    add_body_paragraphs(doc, s34["3_3_management"])
    add_figure(doc, ROOT / "docs/evidence/10-aws-cloudwatch-logs.png", "Figure 13: Live Amazon CloudWatch Logs and Elastic Beanstalk Enhanced Health status from the deployed Sydney environment.", max_width_in=5.8, max_height_in=4.15)

    # === 4. Conclusion ===
    add_heading_styled(doc, "4. Conclusion", level=1)
    add_body_paragraphs(doc, s34["4_conclusion"])

    # === 5. References ===
    p_ref_h = doc.add_heading("5. References", level=1)
    for run in p_ref_h.runs:
        run.font.name = "Calibri"
        run.font.color.rgb = NAVY
        run.font.size = Pt(14.5)
    p_ref_h.paragraph_format.page_break_before = True
    p_ref_h.paragraph_format.space_before = Pt(0)
    p_ref_h.paragraph_format.space_after = Pt(6)
    p_ref_h.paragraph_format.keep_with_next = True
    for prefix, italic_title, suffix in STRUCTURED_REFERENCES:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.left_indent = Inches(0.35)
        p.paragraph_format.first_line_indent = Inches(-0.35)
        p.paragraph_format.space_after = Pt(4.5)
        p.paragraph_format.line_spacing = 1.12
        for txt, is_it in [(prefix, False), (italic_title, True), (suffix, False)]:
            r = p.add_run(txt)
            r.italic = is_it
            r.font.name = "Calibri"
            r.font.size = Pt(10)
            r.font.color.rgb = DARK

    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))
    print(f"Saved publication-grade report to {out_path}")


if __name__ == "__main__":
    build_report(
        ROOT / "docs/live_deployment_meta.json",
        pathlib.Path("/Users/kusal/Desktop/CCD/COMP637-ServerPulse-Cloud-Report-Kushal-Timalsena.docx"),
    )
