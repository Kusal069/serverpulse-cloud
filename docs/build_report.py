"""Populate the official Leeds Beckett Report-Template.docx directly while preserving 100% of template styling."""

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
TEMPLATE_PATH = pathlib.Path("/Users/kusal/Desktop/CCD/Report-Template.docx")
OUTPUT_PATH = pathlib.Path("/Users/kusal/Desktop/CCD/COMP637-ServerPulse-Cloud-Report-Kushal-Timalsena.docx")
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

# Official Report-Template.docx Word Accent Blue (#2F5496)
TEMPLATE_BLUE_HEX = "2F5496"
TEMPLATE_BLUE = RGBColor(0x2F, 0x54, 0x96)
DARK_TEXT = RGBColor(0x1F, 0x29, 0x37)
MUTED = RGBColor(0x59, 0x59, 0x59)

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

# Exact page numbers for native TOC (updated via 2-pass verification)
DEFAULT_TOC_PAGES = {
    "1.": "3",
    "2.": "3",
    "2.1": "3",
    "2.2": "4",
    "2.3": "5",
    "2.4": "6",
    "2.5": "7",
    "3.": "8",
    "3.1": "8",
    "3.1.1": "8",
    "3.1.2": "11",
    "3.1.3": "12",
    "3.1.4": "13",
    "3.2": "16",
    "3.3": "22",
    "4.": "23",
    "5.": "24",
}


def set_cell_shading(cell, fill_hex: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=55, bottom=55, left=85, right=85) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_row_cant_split(row) -> None:
    row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))


def set_row_header(row) -> None:
    row._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))


def set_table_borders(tbl, color_hex="CBD5E1") -> None:
    tbl._tbl.tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{TEMPLATE_BLUE_HEX}"/>'
            f'<w:bottom w:val="single" w:sz="8" w:space="0" w:color="{TEMPLATE_BLUE_HEX}"/>'
            f'<w:left w:val="none"/>'
            f'<w:right w:val="none"/>'
            f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{color_hex}"/>'
            f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="E5E7EB"/>'
            f"</w:tblBorders>"
        )
    )


def remove_element(el) -> None:
    parent = el.getparent()
    if parent is not None:
        parent.remove(el)


def replace_paragraph_text_preserving_style(p, new_text: str, keep_leading_break: bool = False) -> None:
    """Replace text inside a template cover paragraph while keeping its exact template rPr formatting."""
    rPr_clone = None
    for r in p.runs:
        if r._r.rPr is not None:
            rPr_clone = parse_xml(r._r.rPr.xml)
            break
    # Clear existing runs
    for child in list(p._p):
        if child.tag.endswith("}r"):
            p._p.remove(child)
    if keep_leading_break:
        br_run = OxmlElement("w:r")
        if rPr_clone is not None:
            br_run.append(parse_xml(rPr_clone.xml))
        br_run.append(OxmlElement("w:br"))
        p._p.append(br_run)
    run = p.add_run(new_text)
    if rPr_clone is not None:
        run._r.insert(0, rPr_clone)


def insert_paragraph_before(anchor_p, text: str = "", style_name: str = "Normal"):
    """Insert a new paragraph immediately before anchor_p using the document's native style."""
    new_p = anchor_p.insert_paragraph_before(text)
    new_p.style = style_name
    return new_p


def insert_body_paragraphs_before(anchor_p, paragraphs: list[str]) -> None:
    for text in paragraphs:
        p = insert_paragraph_before(anchor_p, "", "Normal")
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.widow_control = True

        m = BOLD_LEADIN_RE.match(text)
        if m:
            r1 = p.add_run(m.group(1) + " ")
            r1.bold = True
            r1.font.name = "Calibri"
            r1.font.size = Pt(11)
            r2 = p.add_run(m.group(2))
            r2.font.name = "Calibri"
            r2.font.size = Pt(11)
        else:
            r = p.add_run(text)
            r.font.name = "Calibri"
            r.font.size = Pt(11)


def insert_table_before(doc: Document, anchor_p, caption: str, rows: list[list[str]], col_widths_in: list[float]) -> None:
    cap = insert_paragraph_before(anchor_p, "", "Normal")
    cap.paragraph_format.space_before = Pt(6)
    cap.paragraph_format.space_after = Pt(3)
    cap.paragraph_format.keep_with_next = True
    rc = cap.add_run(caption)
    rc.bold = True
    rc.font.name = "Calibri"
    rc.font.size = Pt(10)
    rc.font.color.rgb = TEMPLATE_BLUE

    tbl = doc.add_table(rows=len(rows), cols=len(rows[0]))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    tblPr = tbl._tbl.tblPr
    tblPr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="{int(sum(col_widths_in) * 1440)}" w:type="dxa"/>'))
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
    tblGrid = tbl._tbl.tblGrid
    if tblGrid is not None:
        for gridCol, w_in in zip(tblGrid.findall(qn("w:gridCol")), col_widths_in):
            gridCol.set(qn("w:w"), str(int(w_in * 1440)))
    set_table_borders(tbl)

    for r_idx, row_vals in enumerate(rows):
        row = tbl.rows[r_idx]
        set_row_cant_split(row)
        if r_idx == 0:
            set_row_header(row)
        for c_idx, val in enumerate(row_vals):
            cell = row.cells[c_idx]
            cell.width = Inches(col_widths_in[c_idx])
            set_cell_margins(cell, top=55, bottom=55, left=80, right=80)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.08
            run = p.add_run(val)
            run.font.name = "Calibri"
            run.font.size = Pt(9.2)
            if r_idx == 0:
                set_cell_shading(cell, TEMPLATE_BLUE_HEX)
                run.bold = True
                run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            else:
                if r_idx % 2 == 0:
                    set_cell_shading(cell, "F2F5FA")
                if c_idx == 0:
                    run.bold = True
                run.font.color.rgb = DARK_TEXT

    # Move newly created table XML immediately before anchor_p
    anchor_p._p.addprevious(tbl._tbl)
    spacer = insert_paragraph_before(anchor_p, "", "Normal")
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(4)


def insert_code_block_before(doc: Document, anchor_p, caption: str, code: str) -> None:
    cap = insert_paragraph_before(anchor_p, "", "Normal")
    cap.paragraph_format.space_before = Pt(6)
    cap.paragraph_format.space_after = Pt(2)
    cap.paragraph_format.keep_with_next = True
    rc = cap.add_run(caption)
    rc.bold = True
    rc.italic = True
    rc.font.name = "Calibri"
    rc.font.size = Pt(9.5)
    rc.font.color.rgb = MUTED

    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_row_cant_split(tbl.rows[0])
    cell = tbl.cell(0, 0)
    cell.width = Inches(6.27)
    set_cell_shading(cell, "F4F6FA")
    set_cell_margins(cell, top=85, bottom=85, left=120, right=120)
    set_table_borders(tbl, color_hex="CBD5E1")
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.05
    run = p.add_run(code)
    run.font.name = "Menlo"
    run.font.size = Pt(8.2)
    run.font.color.rgb = DARK_TEXT

    anchor_p._p.addprevious(tbl._tbl)
    spacer = insert_paragraph_before(anchor_p, "", "Normal")
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(4)


def insert_figure_before(anchor_p, img_path: pathlib.Path, caption: str, max_width_in: float = 5.9, max_height_in: float = 4.6) -> None:
    if not img_path.exists():
        print(f"WARNING: missing figure {img_path}")
        return
    with Image.open(img_path) as im:
        w_px, h_px = im.size
    aspect = h_px / w_px
    width_in = max_width_in
    if width_in * aspect > max_height_in:
        width_in = max_height_in / aspect

    p_img = insert_paragraph_before(anchor_p, "", "Normal")
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(5)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(img_path), width=Inches(width_in))

    p_cap = insert_paragraph_before(anchor_p, "", "Normal")
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after = Pt(7)
    r = p_cap.add_run(caption)
    r.italic = True
    r.font.name = "Calibri"
    r.font.size = Pt(9.5)
    r.font.color.rgb = MUTED


def update_native_toc(doc: Document, toc_pages: dict[str, str]) -> None:
    """Update cached page numbers inside the template's native <w:sdt> TOC and enable auto-update in Word."""
    for child in doc.element.body:
        if child.tag.endswith("}sdt"):
            for p in child.iter():
                if p.tag.endswith("}p"):
                    t_nodes = [t for t in p.iter() if t.tag.endswith("}t") and t.text]
                    if len(t_nodes) >= 2:
                        sec_num = t_nodes[0].text.strip()
                        if sec_num in toc_pages:
                            t_nodes[-1].text = toc_pages[sec_num]
    # Also mark settings.xml with w:updateFields so Microsoft Word auto-refreshes TOC on open
    settings_el = doc.settings.element
    if settings_el.find(qn("w:updateFields")) is None:
        uf = OxmlElement("w:updateFields")
        uf.set(qn("w:val"), "true")
        settings_el.append(uf)


def add_subtle_page_number_footer(doc: Document) -> None:
    """Add clean right-aligned page numbers to pages 2+ (different_first_page_header_footer keeps Cover Page identical to template)."""
    section = doc.sections[0]
    section.different_first_page_header_footer = True
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = p.add_run("Page ")
    r.font.name = "Calibri"
    r.font.size = Pt(9.5)
    r.font.color.rgb = MUTED
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    p._p.append(fld)


def build_report(meta_json_path: pathlib.Path, out_path: pathlib.Path, toc_pages: dict[str, str] | None = None) -> None:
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

    # Open the official template directly!
    doc = Document(str(TEMPLATE_PATH))
    add_subtle_page_number_footer(doc)

    # Snapshot original paragraph references before mutating DOM
    orig = list(doc.paragraphs)

    # === 1. Populate Cover Page in-place (exact template layout!) ===
    # P[00] = "Leeds Beckett University" (untouched)
    # P[02] = "Report Title "
    replace_paragraph_text_preserving_style(
        orig[2],
        "ServerPulse Cloud: Design, Development, and Deployment of a Cloud-Native Server Telemetry and SLA Monitoring Service on AWS",
    )
    # Adjust title font slightly so a realistic academic title fits cleanly on 2-3 lines on the cover
    for r in orig[2].runs:
        r.font.size = Pt(20)

    # P[04] = "Module: Cloud Computing Development" (untouched)
    replace_paragraph_text_preserving_style(orig[5], f"Student Name: {REPORT_META['student_name']}", keep_leading_break=True)
    replace_paragraph_text_preserving_style(orig[6], f"Student ID: {REPORT_META['student_id']}")
    replace_paragraph_text_preserving_style(orig[7], f"Word Count: {exact_body_words:,}", keep_leading_break=True)
    replace_paragraph_text_preserving_style(orig[10], f"Year: {REPORT_META['year']}")

    # Remove red instructional NOTES (P[11]..P[16]), keeping P[17] (page break before Contents)
    for idx in range(11, 17):
        remove_element(orig[idx]._p)

    # === 2. Keep all template headings intact & prevent orphaned headings ===
    heading_indices = [20, 22, 23, 25, 27, 29, 31, 33, 34, 36, 39, 41, 44, 46, 48, 50, 52]
    for h_idx in heading_indices:
        orig[h_idx].paragraph_format.keep_with_next = True
    # Clean stray leading space in template's P[25] (" Cloud computing service models")
    if orig[25].text.startswith(" "):
        replace_paragraph_text_preserving_style(orig[25], "Cloud computing service models")
    # Start 5. References cleanly on a fresh page without creating blank trailing pages
    orig[52].paragraph_format.page_break_before = True

    # === 3. Insert content directly before each instructional placeholder, then delete placeholders ===
    # Section 1: Introduction (anchor = orig[21])
    insert_body_paragraphs_before(orig[21], SECTION_1_INTRO)

    # Section 2.1 (anchor = orig[24])
    insert_body_paragraphs_before(orig[24], SECTION_2_1_DEFINITION)

    # Section 2.2 (anchor = orig[26])
    insert_body_paragraphs_before(orig[26], SECTION_2_2_SERVICE_MODELS)
    insert_table_before(
        doc,
        orig[26],
        "Table 1: Critical Comparison of Cloud Service Models for ServerPulse Cloud",
        SERVICE_MODEL_TABLE,
        [1.18, 1.12, 1.32, 1.30, 1.35],
    )

    # Section 2.3 (anchor = orig[28])
    insert_body_paragraphs_before(orig[28], SECTION_2_3_DEPLOYMENT_MODELS)

    # Section 2.4 (anchor = orig[30])
    insert_body_paragraphs_before(orig[30], SECTION_2_4_PROVIDERS)
    insert_table_before(
        doc,
        orig[30],
        "Table 2: Comparative Analysis of AWS, Microsoft Azure, and Google Cloud Platform (Prices and SLAs Accessed 27 December 2026)",
        PROVIDER_COMPARISON_TABLE,
        [1.18, 1.74, 1.65, 1.70],
    )

    # Section 2.5 (anchor = orig[32])
    insert_body_paragraphs_before(orig[32], SECTION_2_5_JUSTIFICATION)

    # Section 3.1 intro (anchor = orig[35])
    insert_body_paragraphs_before(orig[35], s34["3_1_intro"])

    # Section 3.1.1 (anchor = orig[37])
    insert_body_paragraphs_before(orig[37], s34["3_1_1_spec"])
    insert_table_before(
        doc,
        orig[37],
        "Table 3: Functional and Non-Functional Requirements Specification",
        s34["requirements_table"],
        [0.72, 1.10, 4.45],
    )
    insert_table_before(
        doc,
        orig[37],
        "Table 4: ServerPulse Cloud REST API Endpoint Specification (/api/v1)",
        s34["api_table"],
        [1.98, 1.87, 2.42],
    )
    insert_figure_before(
        orig[37],
        ROOT / "docs/diagrams/01-use-case.png",
        "Figure 1: UML Use-Case Diagram illustrating actors, telemetry evaluation, and automated incident workflows.",
        max_width_in=6.0,
        max_height_in=4.0,
    )
    insert_figure_before(
        orig[37],
        ROOT / "docs/diagrams/02-component-architecture.png",
        "Figure 2: Cloud Component and Deployment Architecture on AWS Elastic Beanstalk and Amazon Aurora PostgreSQL.",
        max_width_in=6.1,
        max_height_in=4.0,
    )

    # Section 3.1.2 (anchor = orig[40])
    insert_body_paragraphs_before(orig[40], s34["3_1_2_service_impl"])
    insert_figure_before(
        orig[40],
        ROOT / "docs/diagrams/03-sequence-telemetry.png",
        "Figure 3: UML Sequence Diagram showing telemetry validation, ACID Aurora persistence, and SLA calculation.",
        max_width_in=6.0,
        max_height_in=4.0,
    )
    insert_code_block_before(
        doc,
        orig[40],
        "Listing 1: Dynamic AWS IAM Database Authentication Token Injection (app/database.py)",
        s34["code_listing_1"],
    )
    insert_code_block_before(
        doc,
        orig[40],
        "Listing 2: Weighted Health Score and 30-Day SLA Error Budget Calculation (app/engine.py)",
        s34["code_listing_2"],
    )

    # Section 3.1.3 (anchor = orig[42])
    insert_body_paragraphs_before(orig[42], s34["3_1_3_client_impl"])
    insert_code_block_before(
        doc,
        orig[42],
        "Listing 3: Browser Fetch REST Client and Live JSON API Inspector (static/app.js)",
        s34["code_listing_3"],
    )

    # Section 3.1.4 (anchor = orig[45])
    insert_body_paragraphs_before(orig[45], s34["3_1_4_local_testing"])
    insert_table_before(
        doc,
        orig[45],
        "Table 5: Automated Local Unit and Integration Test Matrix (14/14 Passed)",
        s34["test_table"],
        [0.58, 2.08, 1.40, 1.66, 0.55],
    )
    insert_figure_before(
        orig[45],
        ROOT / "docs/evidence/03-local-pytest.png",
        "Figure 4: Local pytest suite execution (14/14 passing) and incremental GitHub milestone commit log.",
        max_width_in=5.8,
        max_height_in=4.2,
    )
    insert_figure_before(
        orig[45],
        ROOT / "docs/evidence/01-local-dashboard.png",
        "Figure 5: Local browser Operations Dashboard client verified against Uvicorn on localhost.",
        max_width_in=5.6,
        max_height_in=4.5,
    )
    insert_figure_before(
        orig[45],
        ROOT / "docs/evidence/02-local-swagger.png",
        "Figure 6: Auto-generated OpenAPI 3.1 Swagger interface (/docs) verified locally.",
        max_width_in=5.7,
        max_height_in=4.2,
    )

    # Section 3.2 (anchor = orig[47])
    insert_body_paragraphs_before(orig[47], s34["3_2_deployment"])
    insert_figure_before(
        orig[47],
        ROOT / "docs/evidence/04-aws-live-dashboard.png",
        f"Figure 7: Live Browser Operations Dashboard deployed on AWS Elastic Beanstalk ({live['live_url']}) connected to Amazon Aurora PostgreSQL (IAM Auth).",
        max_width_in=5.5,
        max_height_in=5.2,
    )
    insert_figure_before(
        orig[47],
        ROOT / "docs/evidence/05-aws-live-incident-sla-clean.png",
        "Figure 8: Live critical HTTP 503 telemetry spike auto-opening a CRITICAL incident, breaching SLA compliance, and displaying raw REST JSON in the API Inspector.",
        max_width_in=5.5,
        max_height_in=5.0,
    )
    insert_figure_before(
        orig[47],
        ROOT / "docs/evidence/06-aws-live-resolved-clean.png",
        "Figure 9: Live incident resolution confirmed via the Operations Dashboard client with updated Aurora state.",
        max_width_in=5.5,
        max_height_in=4.9,
    )
    insert_figure_before(
        orig[47],
        ROOT / "docs/evidence/07-aws-live-swagger.png",
        f"Figure 10: Live OpenAPI 3.1 Swagger documentation served directly from {live['live_url']}/docs.",
        max_width_in=5.4,
        max_height_in=4.9,
    )
    insert_figure_before(
        orig[47],
        ROOT / "docs/evidence/08-aws-cli-eb-aurora.png",
        "Figure 11: Verified AWS CLI deployment evidence showing live Elastic Beanstalk Enhanced Health (OK), underlying EC2 instance, Amazon Aurora PostgreSQL 17.9 Serverless v2 cluster, and live cURL /api/v1/health response.",
        max_width_in=5.8,
        max_height_in=4.6,
    )
    insert_figure_before(
        orig[47],
        ROOT / "docs/evidence/09-aws-github-repo.png",
        "Figure 12: Live GitHub repository (Kusal069/serverpulse-cloud) demonstrating incremental source control commits.",
        max_width_in=5.7,
        max_height_in=4.4,
    )

    # Section 3.3 (anchor = orig[49])
    insert_body_paragraphs_before(orig[49], s34["3_3_management"])
    insert_figure_before(
        orig[49],
        ROOT / "docs/evidence/10-aws-cloudwatch-logs.png",
        "Figure 13: Live Amazon CloudWatch Logs and Elastic Beanstalk Enhanced Health status from the deployed Sydney environment.",
        max_width_in=5.7,
        max_height_in=4.1,
    )

    # Section 4: Conclusion (anchor = orig[51])
    insert_body_paragraphs_before(orig[51], s34["4_conclusion"])

    # Section 5: References (anchor = orig[53])
    for prefix, italic_title, suffix in STRUCTURED_REFERENCES:
        p = insert_paragraph_before(orig[53], "", "Normal")
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.left_indent = Inches(0.35)
        p.paragraph_format.first_line_indent = Inches(-0.35)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(4.5)
        p.paragraph_format.line_spacing = 1.12
        for txt, is_it in [(prefix, False), (italic_title, True), (suffix, False)]:
            r = p.add_run(txt)
            r.italic = is_it
            r.font.name = "Calibri"
            r.font.size = Pt(10.5)
            r.font.color.rgb = DARK_TEXT

    # Delete all original instructional placeholder paragraphs
    placeholder_indices = [21, 24, 26, 28, 30, 32, 35, 37, 38, 40, 42, 43, 45, 47, 49, 51, 53, 54, 55, 56]
    for p_idx in placeholder_indices:
        if p_idx < len(orig):
            remove_element(orig[p_idx]._p)

    # Update native Word TOC page numbers
    update_native_toc(doc, toc_pages or DEFAULT_TOC_PAGES)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))
    print(f"Saved exact template-matched report to {out_path}")


if __name__ == "__main__":
    toc_override = None
    toc_json = ROOT / "docs/toc_pages.json"
    if toc_json.exists():
        toc_override = json.loads(toc_json.read_text())
    build_report(ROOT / "docs/live_deployment_meta.json", OUTPUT_PATH, toc_override)
