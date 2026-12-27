"""Build the formatted Leeds Beckett COMP637 Practical Experience Report (.docx)."""

import json
import pathlib
import sys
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
    REFERENCES_HARVARD,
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


def set_cell_shading(cell, fill_hex: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=80, bottom=80, left=110, right=110) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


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
            run.font.size = Pt(15)
        elif level == 2:
            run.font.size = Pt(12.5)
        else:
            run.font.size = Pt(11.5)
    p.paragraph_format.space_before = Pt(12 if level == 1 else 8)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True


def add_body_paragraphs(doc: Document, paragraphs: list[str], word_bucket: list[str]) -> None:
    for text in paragraphs:
        p = doc.add_paragraph(text)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.15
        for run in p.runs:
            run.font.name = "Calibri"
            run.font.size = Pt(11)
            run.font.color.rgb = DARK
        word_bucket.append(text)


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
    cell = tbl.cell(0, 0)
    set_cell_shading(cell, "F1F5F9")
    set_cell_margins(cell, top=100, bottom=100, left=140, right=140)
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.05
    run = p.add_run(code)
    run.font.name = "Menlo"
    run.font.size = Pt(8.5)
    run.font.color.rgb = NAVY
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def add_styled_table(doc: Document, caption: str, rows: list[list[str]]) -> None:
    cap = doc.add_paragraph()
    cap.paragraph_format.space_before = Pt(8)
    cap.paragraph_format.space_after = Pt(3)
    cap.paragraph_format.keep_with_next = True
    r = cap.add_run(caption)
    r.bold = True
    r.font.name = "Calibri"
    r.font.size = Pt(10)
    r.font.color.rgb = NAVY

    tbl = doc.add_table(rows=len(rows), cols=len(rows[0]))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.style = "Table Grid"
    for r_idx, row_vals in enumerate(rows):
        row = tbl.rows[r_idx]
        for c_idx, val in enumerate(row_vals):
            cell = row.cells[c_idx]
            set_cell_margins(cell, top=70, bottom=70, left=95, right=95)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.08
            run = p.add_run(val)
            run.font.name = "Calibri"
            run.font.size = Pt(9.5)
            if r_idx == 0:
                set_cell_shading(cell, "0F1B2D")
                run.bold = True
                run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            else:
                if r_idx % 2 == 0:
                    set_cell_shading(cell, "F8FAFC")
                run.font.color.rgb = DARK
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def add_figure(doc: Document, img_path: pathlib.Path, caption: str, width_in: float = 6.1) -> None:
    if not img_path.exists():
        print(f"WARNING: missing figure {img_path}")
        return
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(img_path), width=Inches(width_in))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_after = Pt(8)
    r = p_cap.add_run(caption)
    r.italic = True
    r.font.name = "Calibri"
    r.font.size = Pt(9.5)
    r.font.color.rgb = MUTED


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

    # First pass to count body words accurately (excluding front matter, tables, code listings, captions, references)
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
    print(f"Body prose word count (excluding front matter, tables, captions, listings, references): {exact_body_words}")

    doc = Document()
    for section in doc.sections:
        section.top_margin = Inches(0.9)
        section.bottom_margin = Inches(0.9)
        section.left_margin = Inches(0.95)
        section.right_margin = Inches(0.95)
        add_page_number_footer(section)

    # === Cover Page ===
    p_uni = doc.add_paragraph()
    p_uni.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_uni.paragraph_format.space_before = Pt(36)
    r = p_uni.add_run("Leeds Beckett University")
    r.bold = True
    r.font.name = "Calibri"
    r.font.size = Pt(20)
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
    p_title.paragraph_format.space_after = Pt(28)
    r = p_title.add_run(REPORT_META["title"])
    r.bold = True
    r.font.name = "Calibri"
    r.font.size = Pt(16)
    r.font.color.rgb = BLUE

    meta_rows = [
        ["Module", REPORT_META["module"]],
        ["Assessment", "Coursework 1 — Practical Experience Report (50%)"],
        ["Student Name", REPORT_META["student_name"]],
        ["Student ID", REPORT_META["student_id"]],
        ["Academic Year", REPORT_META["year"]],
        ["Word Count (Body)", f"{exact_body_words:,} words (excluding front matter, tables, listings, captions & references)"],
        ["Live Cloud Service", live["live_url"]],
        ["GitHub Repository", REPORT_META["github_url"]],
    ]
    add_styled_table(doc, "Submission Details", meta_rows)
    doc.add_page_break()

    # === Table of Contents ===
    add_heading_styled(doc, "Contents", level=1)
    toc_entries = [
        "1. Introduction",
        "2. Overview of Cloud Computing Technologies",
        "    2.1 Definition of Cloud Computing and its characteristics",
        "    2.2 Cloud computing service models",
        "    2.3 Cloud computing deployment models",
        "    2.4 Cloud computing providers",
        "    2.5 Selection and justification of the cloud provider, the service model and implementation technology",
        "3. Development and Deployment of the Cloud Service",
        "    3.1 Service and Client Development",
        "        3.1.1 Service specification",
        "        3.1.2 Service development and implementation",
        "        3.1.3 Client development and implementation",
        "        3.1.4 Local service testing",
        "    3.2 Service Deployment with the Cloud Provider",
        "    3.3 Service management",
        "4. Conclusion",
        "5. References",
    ]
    for item in toc_entries:
        p = doc.add_paragraph(item)
        p.paragraph_format.space_after = Pt(3)
        for run in p.runs:
            run.font.name = "Calibri"
            run.font.size = Pt(10.5)
            run.bold = not item.startswith("    ")
            run.font.color.rgb = NAVY if not item.startswith("    ") else DARK
    doc.add_page_break()

    dummy_bucket: list[str] = []

    # === 1. Introduction ===
    add_heading_styled(doc, "1. Introduction", level=1)
    add_body_paragraphs(doc, SECTION_1_INTRO, dummy_bucket)

    # === 2. Overview of Cloud Computing Technologies ===
    add_heading_styled(doc, "2. Overview of Cloud Computing Technologies", level=1)

    add_heading_styled(doc, "2.1 Definition of Cloud Computing and its characteristics", level=2)
    add_body_paragraphs(doc, SECTION_2_1_DEFINITION, dummy_bucket)

    add_heading_styled(doc, "2.2 Cloud computing service models", level=2)
    add_body_paragraphs(doc, SECTION_2_2_SERVICE_MODELS, dummy_bucket)
    add_styled_table(doc, "Table 1: Critical Comparison of Cloud Service Models for ServerPulse Cloud", SERVICE_MODEL_TABLE)

    add_heading_styled(doc, "2.3 Cloud computing deployment models", level=2)
    add_body_paragraphs(doc, SECTION_2_3_DEPLOYMENT_MODELS, dummy_bucket)

    add_heading_styled(doc, "2.4 Cloud computing providers", level=2)
    add_body_paragraphs(doc, SECTION_2_4_PROVIDERS, dummy_bucket)
    add_styled_table(
        doc,
        "Table 2: Comparative Analysis of AWS, Microsoft Azure, and Google Cloud Platform (Prices and SLAs Accessed 27 December 2026)",
        PROVIDER_COMPARISON_TABLE,
    )

    add_heading_styled(doc, "2.5 Selection and justification of the cloud provider, the service model and implementation technology", level=2)
    add_body_paragraphs(doc, SECTION_2_5_JUSTIFICATION, dummy_bucket)

    # === 3. Development and Deployment of the Cloud Service ===
    add_heading_styled(doc, "3. Development and Deployment of the Cloud Service", level=1)

    add_heading_styled(doc, "3.1 Service and Client Development", level=2)
    add_body_paragraphs(doc, s34["3_1_intro"], dummy_bucket)

    add_heading_styled(doc, "3.1.1 Service specification", level=3)
    add_body_paragraphs(doc, s34["3_1_1_spec"], dummy_bucket)
    add_styled_table(doc, "Table 3: Functional and Non-Functional Requirements Specification", s34["requirements_table"])
    add_styled_table(doc, "Table 4: ServerPulse Cloud REST API Endpoint Specification (/api/v1)", s34["api_table"])
    add_figure(doc, ROOT / "docs/diagrams/01-use-case.png", "Figure 1: UML Use-Case Diagram illustrating actors, telemetry evaluation, and automated incident workflows.")
    add_figure(doc, ROOT / "docs/diagrams/02-component-architecture.png", "Figure 2: Cloud Component and Deployment Architecture on AWS Elastic Beanstalk and Amazon Aurora PostgreSQL.")

    add_heading_styled(doc, "3.1.2 Service development and implementation", level=3)
    add_body_paragraphs(doc, s34["3_1_2_service_impl"], dummy_bucket)
    add_figure(doc, ROOT / "docs/diagrams/03-sequence-telemetry.png", "Figure 3: UML Sequence Diagram showing telemetry validation, ACID Aurora persistence, and SLA calculation.")
    add_code_block(doc, "Listing 1: Dynamic AWS IAM Database Authentication Token Injection (app/database.py)", s34["code_listing_1"])
    add_code_block(doc, "Listing 2: Weighted Health Score and 30-Day SLA Error Budget Calculation (app/engine.py)", s34["code_listing_2"])

    add_heading_styled(doc, "3.1.3 Client development and implementation", level=3)
    add_body_paragraphs(doc, s34["3_1_3_client_impl"], dummy_bucket)
    add_code_block(doc, "Listing 3: Browser Fetch REST Client and Live JSON API Inspector (static/app.js)", s34["code_listing_3"])

    add_heading_styled(doc, "3.1.4 Local service testing", level=3)
    add_body_paragraphs(doc, s34["3_1_4_local_testing"], dummy_bucket)
    add_styled_table(doc, "Table 5: Automated Local Unit and Integration Test Matrix (14/14 Passed)", s34["test_table"])
    add_figure(doc, ROOT / "docs/evidence/03-local-pytest.png", "Figure 4: Local pytest suite execution (14/14 passing) and incremental GitHub milestone commit log.")
    add_figure(doc, ROOT / "docs/evidence/01-local-dashboard.png", "Figure 5: Local browser Operations Dashboard client verified against Uvicorn on localhost.")
    add_figure(doc, ROOT / "docs/evidence/02-local-swagger.png", "Figure 6: Auto-generated OpenAPI 3.1 Swagger interface (/docs) verified locally.")

    add_heading_styled(doc, "3.2 Service Deployment with the Cloud Provider", level=2)
    add_body_paragraphs(doc, s34["3_2_deployment"], dummy_bucket)
    add_figure(doc, ROOT / "docs/evidence/04-aws-live-dashboard.png", f"Figure 7: Live Browser Operations Dashboard deployed on AWS Elastic Beanstalk ({live['live_url']}) connected to Amazon Aurora PostgreSQL (IAM Auth).")
    add_figure(doc, ROOT / "docs/evidence/05-aws-live-incident-sla.png", "Figure 8: Live critical HTTP 503 telemetry spike auto-opening a CRITICAL incident, breaching SLA compliance, and displaying raw REST JSON in the API Inspector.")
    add_figure(doc, ROOT / "docs/evidence/06-aws-live-resolved.png", "Figure 9: Live incident resolution confirmed via the Operations Dashboard client with updated Aurora state.")
    add_figure(doc, ROOT / "docs/evidence/07-aws-live-swagger.png", f"Figure 10: Live OpenAPI 3.1 Swagger documentation served directly from {live['live_url']}/docs.")
    add_figure(doc, ROOT / "docs/evidence/08-aws-cli-eb-aurora.png", "Figure 11: Verified AWS CLI deployment evidence showing live Elastic Beanstalk Enhanced Health (OK), underlying EC2 instance, Amazon Aurora PostgreSQL 17.9 Serverless v2 cluster, and live cURL /api/v1/health response.")
    add_figure(doc, ROOT / "docs/evidence/09-aws-github-repo.png", "Figure 12: Live GitHub repository (Kusal069/serverpulse-cloud) demonstrating incremental source control commits.")

    add_heading_styled(doc, "3.3 Service management", level=2)
    add_body_paragraphs(doc, s34["3_3_management"], dummy_bucket)
    add_figure(doc, ROOT / "docs/evidence/10-aws-cloudwatch-logs.png", "Figure 13: Live Amazon CloudWatch Logs and Elastic Beanstalk application version/monitoring status from the deployed Sydney environment.")

    # === 4. Conclusion ===
    add_heading_styled(doc, "4. Conclusion", level=1)
    add_body_paragraphs(doc, s34["4_conclusion"], dummy_bucket)

    # === 5. References ===
    doc.add_page_break()
    add_heading_styled(doc, "5. References", level=1)
    for ref in REFERENCES_HARVARD:
        p = doc.add_paragraph(ref)
        p.paragraph_format.left_indent = Inches(0.35)
        p.paragraph_format.first_line_indent = Inches(-0.35)
        p.paragraph_format.space_after = Pt(5)
        p.paragraph_format.line_spacing = 1.12
        for run in p.runs:
            run.font.name = "Calibri"
            run.font.size = Pt(10.5)
            run.font.color.rgb = DARK

    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))
    print(f"Saved report to {out_path}")


if __name__ == "__main__":
    build_report(
        ROOT / "docs/live_deployment_meta.json",
        pathlib.Path("/Users/kusal/Desktop/CCD/COMP637-ServerPulse-Cloud-Report-Kushal-Timalsena.docx"),
    )
