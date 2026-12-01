"""Build the BCA project report (docs/Project_Report.docx) from the pipeline outputs.

    python docs/build_project_report.py

Formatting follows the School of Engineering outline: Times New Roman, chapter
names 16 pt bold, headings 14 pt bold, sub-headings 12 pt bold, body 12 pt
justified at 1.5 line spacing, black only, one chapter per page, numbered
figures and tables. Figures are converted to greyscale for print.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from PIL import Image
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
FIG = ROOT / "outputs" / "figures"
TMP = DOCS / "_report_figures"
TMP.mkdir(exist_ok=True)

BLACK = RGBColor(0, 0, 0)
NAME = "Shanmukha"
REGNO = "CU23BCA0054A"
PLACE = "Chanakya University, Bangalore"
TITLE = "Vanishing Waters: A Big-Data Satellite Observatory of 34 Years of Urban Lake Change in Bengaluru"
GUIDE = "Dr. Bhanu K.N."


# --------------------------------------------------------------- helpers


def set_font(run, size=12, bold=False, italic=False):
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = BLACK
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), "Times New Roman")


def body(doc, text, space_after=8, first_indent=None):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(space_after)
    if first_indent is not None:
        p.paragraph_format.first_line_indent = Inches(first_indent)
    set_font(p.add_run(text))
    return p


def bullet(doc, text):
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(4)
    set_font(p.add_run(text))
    return p


def heading(doc, text, size=14, space_before=12, space_after=6):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.keep_with_next = True
    set_font(p.add_run(text), size=size, bold=True)
    return p


def centre(doc, text, size=12, bold=False, italic=False, space_after=4):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    set_font(p.add_run(text), size=size, bold=bold, italic=italic)
    return p


def chapter(doc, number, name):
    doc.add_page_break()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    set_font(p.add_run(f"CHAPTER-{number}"), size=16, bold=True)
    p2 = doc.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p2.paragraph_format.space_after = Pt(10)
    set_font(p2.add_run(name.upper()), size=16, bold=True)
    return p2


def figure(doc, src: Path, number: str, caption: str, width=5.9):
    """Insert the pipeline's own chart, unmodified."""
    img = src
    if src.suffix.lower() == ".png" and src.stat().st_size > 500_000:
        small = TMP / f"{number.replace('.', '_')}_{src.stem}.jpg"
        Image.open(src).convert("RGB").save(small, quality=92, optimize=True, progressive=True)
        img = small
    elif src.suffix.lower() != ".jpg":
        im = Image.open(src)
        if im.width > 1800:
            small = TMP / f"{number.replace('.', '_')}_{src.name}"
            im.convert("RGB").resize((1800, round(im.height * 1800 / im.width)), Image.LANCZOS).save(small, optimize=True)
            img = small
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(str(img), width=Inches(width))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_after = Pt(10)
    set_font(cap.add_run(f"Figure {number}: {caption}"), size=11)


def table(doc, number, caption, header, rows, widths=None, size=10):
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_before = Pt(8)
    cap.paragraph_format.space_after = Pt(3)
    cap.paragraph_format.keep_with_next = True
    set_font(cap.add_run(f"Table {number}: {caption}"), size=11)
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = t.rows[0].cells
    for i, h in enumerate(header):
        hdr[i].text = ""
        par = hdr[i].paragraphs[0]
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_font(par.add_run(h), size=size, bold=True)
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            par = cells[i].paragraphs[0]
            par.alignment = WD_ALIGN_PARAGRAPH.LEFT if i == 0 else WD_ALIGN_PARAGRAPH.CENTER
            set_font(par.add_run(str(v)), size=size)
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Inches(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def add_page_numbers(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    run = OxmlElement("w:r")
    fld.append(run)
    p._p.append(fld)


def toc_field(doc):
    p = doc.add_paragraph()
    run = p.add_run()
    fld = OxmlElement("w:fldChar")
    fld.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = 'TOC \\o "1-3" \\h \\z \\u'
    sep = OxmlElement("w:fldChar")
    sep.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "Right-click here and choose Update Field to build the table of contents."
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for el in (fld, instr, sep, text, end):
        run._r.append(el)


# --------------------------------------------------------------- figures


def pipeline_figure():
    steps = ["JRC yearly\nwater maps\n(38 rasters)", "Rasterise lake\noutlines\n(181 polygons)",
             "Pixel-year table\n136.8 M rows\n(Parquet)", "PySpark\naggregation\n(lake-year)", "Trends, FDR,\nbootstrap,\nchange points",
             "API + dashboard\n+ figures"]
    fig, ax = plt.subplots(figsize=(11, 2.5), dpi=200)
    ax.axis("off")
    for i, s in enumerate(steps):
        x = i * 1.8
        ax.add_patch(plt.Rectangle((x, 0.35), 1.5, 1.0, fill=False, lw=1.2, ec="black"))
        ax.text(x + 0.75, 0.85, s, ha="center", va="center", fontsize=8.5, color="black")
        if i < len(steps) - 1:
            ax.annotate("", xy=(x + 1.79, 0.85), xytext=(x + 1.53, 0.85),
                        arrowprops=dict(arrowstyle="->", lw=1.1, color="black"))
    ax.set_xlim(-0.05, 10.9)
    ax.set_ylim(0, 1.7)
    out = TMP / "pipeline.png"
    fig.savefig(out, transparent=False, facecolor="white")
    plt.close(fig)
    return out


# --------------------------------------------------------------- build


def build():
    summary = json.loads((ROOT / "data/processed/summary.json").read_text())
    trends = pd.read_parquet(ROOT / "data/processed/lake_trends.parquet")
    lake_year = pd.read_parquet(ROOT / "data/processed/lake_year.parquet")
    windows = pd.read_parquet(ROOT / "data/processed/window_changes.parquet")
    sensitivity = pd.read_csv(ROOT / "data/processed/sensitivity.csv")
    changepoints = pd.read_csv(ROOT / "data/processed/changepoints.csv")
    valleys = pd.read_csv(ROOT / "data/processed/ledger_valley.csv")

    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.font.color.rgb = BLACK
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")

    sec = doc.sections[0]
    for attr in ("top_margin", "bottom_margin", "left_margin", "right_margin"):
        setattr(sec, attr, Inches(1))
    add_page_numbers(sec)

    # ---- cover
    logo = doc.add_paragraph()
    logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
    logo.paragraph_format.space_after = Pt(6)
    logo.add_run().add_picture(str(DOCS / "report_figures" / "chanakya_logo.png"), width=Inches(2.5))
    centre(doc, "Devanahalli, Bangalore – 562129", 12, space_after=10)
    centre(doc, "SCHOOL OF ENGINEERING", 15, bold=True, space_after=18)
    centre(doc, "A PROJECT REPORT ON", 13, bold=True, space_after=10)
    centre(doc, f"“{TITLE}”", 14, bold=True, space_after=22)
    centre(doc, "Submitted By", 12, space_after=4)
    centre(doc, NAME, 13, bold=True, space_after=2)
    centre(doc, REGNO, 13, bold=True, space_after=20)
    centre(doc, "Under the guidance of", 12, space_after=4)
    centre(doc, GUIDE, 13, bold=True, space_after=2)
    centre(doc, "School of Mathematics and Natural Sciences", 12, space_after=20)
    centre(doc, "Towards BCA – 7th Semester", 12, space_after=2)
    centre(doc, "Big Data Systems (DAT401)", 12, bold=True, space_after=2)
    centre(doc, "For the academic year 2026-2027", 12, space_after=2)

    # ---- declaration
    doc.add_page_break()
    centre(doc, "DECLARATION", 16, bold=True, space_after=14)
    body(doc, f"I, {NAME}, hereby declare that this project work entitled “{TITLE}” is submitted "
              "in partial fulfilment for the award of the degree of BCA of Chanakya University. "
              "I further declare that I have not submitted this project report either in part or in "
              "full to any other university for the award of any degree.", first_indent=0.4)
    doc.add_paragraph()
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(30)
    set_font(p.add_run("Date: 01 December 2026"), 12)
    p = doc.add_paragraph()
    set_font(p.add_run("Place: " + PLACE), 12)
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(24)
    set_font(p.add_run("Student Name: " + NAME), 12)
    p = doc.add_paragraph()
    set_font(p.add_run("Reg. No: " + REGNO), 12)

    # ---- abstract
    doc.add_page_break()
    centre(doc, "ABSTRACT", 16, bold=True, space_after=12)
    body(doc, "Bengaluru built its water supply around a chain of tanks and lakes, and then grew over "
              "them. Published studies report that the city lost about 79 per cent of its water bodies "
              "between 1973 and 2017, but those figures are city-level summaries: they do not say which "
              "lake changed, when it changed, or whether the change survives the choice of comparison "
              "years. This project builds a reproducible big-data measurement of the question.")
    body(doc, "Thirty-eight yearly surface-water maps from the JRC Global Surface Water dataset "
              "(1984–2021, 30 m resolution) are clipped to the Greater Bengaluru window and intersected "
              "with 181 lake outlines from the ATREE-CSEI master list published through OpenCity. The "
              "intersection produces a pixel-year table of 136.8 million rows, aggregated with PySpark into "
              "a water-cover time series for every lake and every year. Each lake is then tested with the "
              "Theil–Sen slope estimator and the Mann–Kendall trend test, with false-discovery-rate control "
              "and bootstrap confidence intervals; abrupt steps are located with change-point detection, and "
              "the trend is re-estimated against a rainfall proxy.")
    body(doc, "Of the 181 outlines, 173 held usable observations and 115 met the testing rules. Twenty-five "
              "lakes show a significant long-term decline in water cover, 22 a significant increase and 68 "
              "no clear trend; after false-discovery control 18 declines and 16 increases remain. Thirteen "
              "lakes lost more than 20 percentage points of water cover in all three comparison windows. "
              "City-wide, permanent water fell from about 5.7 km² to 4.1 km², but the net change inside the "
              "lake outlines flips sign between windows (+108, +10 and −116 hectares), showing that a single "
              "before-and-after comparison can support opposite conclusions. The project also delivers an "
              "open API and a browser dashboard, deployed on Render, so that the evidence can be inspected "
              "lake by lake instead of only as a headline number.")
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    set_font(p.add_run("Keywords: "), 12, bold=True)
    set_font(p.add_run("urban lakes; surface water; Landsat; JRC Global Surface Water; PySpark; Parquet; "
                       "Theil–Sen; Mann–Kendall; false discovery rate; change-point detection; open data."), 12)

    # ---- table of contents
    doc.add_page_break()
    centre(doc, "TABLE OF CONTENTS", 16, bold=True, space_after=12)
    toc_field(doc)
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    set_font(p.add_run("Note: after the report is finalised, right-click the contents field and choose "
                       "Update Field → Update entire table, then delete this note."), 10, italic=True)

    # ---- chapter 1
    chapter(doc, 1, "Introduction")
    heading(doc, "1.1 Introduction", 14)
    body(doc, "Bengaluru's lakes were not accidental. They were built as a connected system of tanks: a "
              "tank caught the monsoon, overflowed into the next through a channel, and recharged the wells "
              "around it. In the twentieth century the city expanded into the catchments and the channels, "
              "and many tanks were drained, built over or cut off from their inflow. The lakes that remain "
              "are now the visible edge of that history.")
    body(doc, "The usual evidence for this loss is a small number of city-level percentages drawn from "
              "land-use maps. They are useful, but they cannot answer the questions a lake manager or a "
              "ward resident actually asks: is this particular lake getting worse, did it change gradually "
              "or in one step, does the loss survive a different choice of baseline years, and could a dry "
              "year have produced the same result? Answering those questions requires many observations per "
              "lake, taken the same way every year, and enough computation to process them together.")
    body(doc, "This project answers them with satellite data. The JRC Global Surface Water dataset "
              "(Pekel et al., 2016) classifies every 30 m Landsat pixel, for every year since 1984, as "
              "permanent water, seasonal water or not water. Thirty-eight such maps, about 3.6 million "
              "pixels each, are used here. Combined with the lake outlines used for the Lake 2026 poster, "
              "they produce 136.8 million pixel-year records, which are aggregated with PySpark into a "
              "water-cover time series for each of 181 lakes. The series are then analysed with robust "
              "statistics and published through an API and a web dashboard.")
    heading(doc, "1.2 Objectives of the Project", 14)
    for t in ["Build a reproducible pipeline that converts open satellite rasters and open lake outlines "
              "into a per-lake, per-year water-cover table for Greater Bengaluru.",
              "Quantify long-term trends in lake water cover with methods that are robust to outliers, "
              "with false-discovery control for multiple testing.",
              "Test whether the headline conclusions depend on the comparison window, the statistical "
              "variant or the rainfall record.",
              "Identify the lakes that lose water persistently across every comparison window, and locate "
              "abrupt step changes in their records.",
              "Publish the evidence as an open API and a browser dashboard so that a non-specialist can "
              "inspect any lake rather than only a city-level number."]:
        bullet(doc, t)
    heading(doc, "1.3 Scope and Organisation of the Report", 14)
    body(doc, "The study area is the Greater Bengaluru window bounded by 77.35°–77.85° E and 12.75°–13.20° N, "
              "and the study period is 1988–2021 (34 years), the years in which the Bengaluru tiles carry "
              "usable observations. The unit of analysis is the lake outline, not the ward or the pixel. The "
              "analysis measures where and when water cover changed; it does not attribute a cause to any "
              "individual lake.")
    body(doc, "Chapter 2 states the problem and the questions. Chapter 3 describes the data, the metrics and "
              "the pipeline. Chapter 4 presents the insights and the analysis, with figures and tables. "
              "Chapter 5 concludes, lists the limits of the evidence and the work that should follow.")
    figure(doc, FIG / "05_trend_map.png", "1.1", "Study area: least-squares trend in water cover for every "
                                                 "tested lake in Greater Bengaluru, 1988–2021 (darker markers "
                                                 "indicate a stronger decline).", width=5.0)

    # ---- chapter 2
    chapter(doc, 2, "Problem Statement")
    heading(doc, "2.1 Problem Statement", 14)
    body(doc, "Bengaluru's remaining lakes are managed lake by lake, but the evidence about them is "
              "city-level. A city-level percentage cannot tell a lake manager whether a particular lake is "
              "declining, when the decline began, or whether an intervention changed the trajectory. The "
              "gap between the scale at which decisions are made (the lake) and the scale at which evidence "
              "is published (the city) is the core problem addressed by this project.")
    body(doc, "The measurement problem is made harder by three properties of the data. First, water cover "
              "is seasonal: a dry year can remove most of the water from a healthy tank, so a single "
              "before-and-after pair can produce any answer the analyst prefers. Second, the satellite "
              "record is coarse relative to small lakes: a two-hectare lake is about twenty 30 m pixels, so "
              "its estimate is noisy. Third, many lakes are tested at once, so some significant trends will "
              "appear by chance unless the testing procedure controls for it.")
    heading(doc, "2.2 Purpose of the Analysis", 14)
    body(doc, "The purpose of this analysis is to replace a headline claim with an auditable record: for "
              "each lake, a yearly time series, a trend with an interval, a probability, a change point and "
              "a comparison across three alternative windows. The record should be reproducible by anyone "
              "with the same open inputs, and it should be exposed through a service that a non-specialist "
              "can query.")
    heading(doc, "2.3 Research Questions", 14)
    for q in ["How many Bengaluru lakes show a statistically significant long-term change in water cover, "
              "and in which direction?",
              "Which lakes lose water persistently, that is, in every baseline window rather than in one "
              "favourable comparison?",
              "How sensitive are the conclusions to the choice of window, estimator and rainfall adjustment?",
              "When did the largest changes occur, and do they cluster at known events such as sensor "
              "changes or major interventions?",
              "Can the analysis be delivered as a service so that findings are inspectable lake by lake?"]:
        bullet(doc, q)
    heading(doc, "2.4 Expected Outcomes", 14)
    body(doc, "A per-lake evidence base for 181 outlines, a ranked list of decliners and gainers with "
              "confidence intervals, a persistent-loss list that is stable across windows, a sensitivity "
              "matrix, an open API with a browser dashboard, and a documented set of limits that a reader "
              "can use to judge how far the numbers can be pushed.")

    # ---- chapter 3
    chapter(doc, 3, "Methodology")
    heading(doc, "3.1 Data Overview", 14)
    body(doc, "Two open sources are combined. The water classification comes from the JRC Global Surface "
              "Water yearly classification, derived from Landsat and distributed as one raster per year. "
              "Each pixel carries a class: no observation, not water, seasonal water or permanent water. "
              "The lake boundaries come from the BBMP lake master list compiled by ATREE-CSEI and published "
              "through OpenCity; the file supplies the outline geometry, the lake name, the valley, the ward "
              "and the custodian. Personal contact fields present in the source file are dropped by the "
              "loader and never reach the analysis.")
    table(doc, "3.1", "Data sources",
          ["Source", "Content", "Resolution / unit", "Use in this project"],
          [["JRC Global Surface Water, yearly classification", "38 raster maps, 1984–2021",
            "30 m pixel, one class per year", "Water, seasonal water and permanent water per pixel-year"],
           ["ATREE-CSEI lake master list via OpenCity (CC BY)", "181 lake outlines with name, valley, ward, custodian",
            "Polygon", "Unit of analysis and spatial join"],
           ["Rainfall proxy", "Regional mean of the other lakes", "Yearly index", "Rainfall-adjusted trend check"],
           ["Derived products", "lake_year.parquet, lake_trends.parquet, GeoJSON, figures",
            "One row per lake-year / lake", "Statistics, API, dashboard, report"]],
          widths=[1.6, 1.6, 1.3, 1.7], size=9)
    body(doc, "The rasters are clipped to the study window and rasterised onto a common grid of "
              "2,000 × 1,800 pixels, so that one pixel in the working grid is one 30 m JRC cell (about "
              "0.00025 degrees). Each lake outline is converted to a mask, and the intersection of the mask "
              "with each yearly class map gives the counts of seasonal water, permanent water and missing "
              "observations for that lake-year. Because these counts are accumulated across every pixel, "
              "every year and every lake, the intermediate table reaches 136.8 million rows; it is stored as "
              "Parquet so that PySpark can scan it column-wise.")
    sample = lake_year[lake_year.usable & lake_year.lake_id.isin([72, 46, 109])].head(9)
    table(doc, "3.2", "Sample of the lake-year table (three lakes, three years each)",
          ["Lake ID", "Year", "Pixels", "Water", "Seasonal", "Permanent", "Water share (%)"],
          [[int(r.lake_id), int(r.year), int(r.n_pix), int(r.water), int(r.seasonal), int(r.permanent),
            f"{r.water_share * 100:.1f}"] for r in sample.itertuples()],
          widths=[0.8, 0.7, 0.8, 0.8, 0.9, 1.0, 1.2], size=9)
    heading(doc, "3.2 Key Metrics and KPIs", 14)
    body(doc, "The analysis is built on a small number of defined quantities. Each is computed from the "
              "same lake-year table, so every number in this report can be traced back to counts of pixels.")
    table(doc, "3.3", "Metrics used in the analysis",
          ["Metric", "Definition", "Interpretation"],
          [["Water share", "water pixels ÷ usable pixels × 100", "Percentage of the lake outline holding water in a year"],
           ["Permanent share", "permanent pixels ÷ usable pixels × 100", "Percentage holding water all year"],
           ["Usable lake-year", "at least 15 pixels and at most 20% missing", "Quality gate before a year is used"],
           ["Trend slope", "Theil–Sen slope of water share against year", "Change in percentage points per year"],
           ["Significance", "Mann–Kendall test at p < 0.05", "Evidence of a monotonic trend"],
           ["False-discovery control", "Benjamini–Hochberg across tested lakes", "Limits the expected share of false positives"],
           ["Confidence interval", "Bootstrap resampling of the series", "Range of plausible slopes"],
           ["Change point", "Maximum-likelihood step location", "Year of an abrupt shift"],
           ["Persistent loss", "loss > 20 points in every comparison window", "Decline that is not an artefact of one baseline"],
           ["Window net change", "late mean minus early mean, hectares", "Area gained or lost between two periods"]],
          widths=[1.5, 2.4, 2.3], size=9)
    body(doc, "Two conventions matter for reading the tables. A decline is expressed as a negative number "
              "of percentage points per year (−1.0 means the lake lost one point of water cover each year on "
              "average), and a window net change is expressed in hectares inside the lake outline, so a "
              "positive value means the late window held more water than the early one.")
    figure(doc, FIG / "15_data_quality.png", "3.1", "Data quality: valid observation share and the usable "
                                                    "pixel count per year, with the 1991 drought year visible.", width=5.6)
    heading(doc, "3.3 System Architecture and Pipeline", 14)
    body(doc, "The project is organised as a pipeline of small, separately testable stages. Each stage "
              "writes a durable product to disk, so a failure downstream never forces a recomputation of the "
              "expensive upstream step, and any intermediate result can be inspected on its own.")
    figure(doc, pipeline_figure(), "3.2", "Processing pipeline, from open rasters and outlines to the API and "
                                          "dashboard.", width=6.1)
    body(doc, "The stages are: validate the inputs and fail early on a broken download; prepare the lake "
              "raster and the pixel-year table; aggregate with PySpark into one row per lake-year; estimate "
              "trends, intervals, change points and rainfall adjustment; re-run the analysis under eight "
              "alternative choices to test robustness; export API-ready GeoJSON and time series; and finally "
              "build the figure gallery and the written insights. A golden check compares the final numbers "
              "with the poster figures so that a silent regression is caught immediately.")
    heading(doc, "3.4 Statistical Methods", 14)
    body(doc, "Theil–Sen regression is used instead of ordinary least squares because the yearly series "
              "contain outliers: a single dry year, such as 1991, would dominate a least-squares fit. The "
              "Theil–Sen slope is the median of the slopes between all pairs of years, so it is robust to "
              "those years while remaining interpretable as points of water cover per year. Significance is "
              "assessed with the Mann–Kendall test, which does not assume a normal distribution.")
    body(doc, "Testing 115 lakes at a five per cent threshold is expected to produce about 5.8 significant "
              "results by chance alone. The Benjamini–Hochberg procedure controls the false discovery rate "
              "across the tested lakes; both the raw and the adjusted counts are reported so that the reader "
              "can see the effect of the correction. Confidence intervals come from resampling the yearly "
              "series, which makes no assumption about the shape of the trend.")
    body(doc, "Abrupt change is separated from gradual change with a change-point search that locates the "
              "single step explaining the largest reduction in variance. Because water cover follows "
              "rainfall, the trend is also re-estimated with a rainfall term; in the absence of a local gauge "
              "record the model uses a regional proxy and reports that it has done so. Finally, the entire "
              "analysis is repeated under eight alternative specifications, three comparison windows and the "
              "rainfall adjustment, and the results are compared in a sensitivity matrix.")
    heading(doc, "3.5 Tools and Reproducibility", 14)
    body(doc, "The pipeline is written in Python 3.10–3.12 with PySpark for aggregation, Parquet for "
              "storage, GeoPandas and Shapely for geometry, and Matplotlib for figures. The API is built with "
              "FastAPI and served by Uvicorn; the dashboard is a Vue 3 and Vite application. Both are "
              "containerised and deployed on Render, with the API image carrying only the derived products "
              "so that it starts without a Spark runtime. The repository includes automated tests for the "
              "geometry, statistics, API and pipeline stages, and the golden check described above.")

    # ---- chapter 4
    chapter(doc, 4, "Insights and Analysis")
    heading(doc, "4.1 How to Read This Chapter", 14)
    body(doc, "The findings below are the project's own insights, produced by the pipeline in "
              "data/processed/insights.json and drawn from the figures that the pipeline writes to "
              "outputs/figures. They are reproduced here in the project's own words, with the original "
              "charts inserted unchanged, followed by screenshots of the deployed dashboard. Every number "
              "is computed from the data by the pipeline; causes are not tested, because the project maps "
              "where water is lost, not why.")
    heading(doc, "4.2 Scale of the Analysis", 14)
    body(doc, "136,800,000 pixel-year records (38 yearly maps × 3,600,000 pixels each) were scanned and "
              "aggregated with PySpark.")
    body(doc, "The analysis covers 1988–2021 (34 years). Maps for 1984–1987 are empty over the study area "
              "and are excluded.")
    body(doc, "181 lake outlines, 173 with usable satellite data, 115 trend-tested (at least 20 usable years "
              "that reached 5% water cover); 8 lakes never held detectable water.")
    figure(doc, FIG / "15_data_quality.png", "4.1", "Data quality: usable observations per year for the "
                                                    "whole lake set.", width=5.7)
    figure(doc, FIG / "04_lake_atlas.png", "4.2", "The lake atlas: every outline used in the analysis, "
                                                  "coloured by its measured trend.", width=5.9)
    heading(doc, "4.3 Winners and Losers", 14)
    body(doc, "25 of 115 lakes show a significant long-term decline in water cover, 22 a significant increase "
              "and 68 no clear trend (Theil–Sen slope, Mann–Kendall p < 0.05). After false-discovery control: "
              "18 decline and 16 increase. With 115 tests, about 5.8 significant trends could arise by chance.")
    figure(doc, FIG / "01_lake_barcode.png", "4.3", "Lake barcode: one row per lake, one column per year, "
                                                    "showing when each lake held water.", width=5.9)
    figure(doc, FIG / "P1_winners_and_losers.png", "4.4", "Winners and losers: the distribution of lake "
                                                          "trends with confidence intervals.", width=5.8)
    heading(doc, "4.4 Steepest Trends", 14)
    body(doc, "Steepest decliners (lakes of 10 ha or more): Doddanekundi (41 ha, −1.69 pts/yr), Doddagubbi "
              "(28 ha, −1.05 pts/yr), Rampura (64 ha, −1.03 pts/yr). Steepest gainers: Ulsoor (40 ha, "
              "+1.74 pts/yr), Lalbagh (14 ha, +1.14 pts/yr), Madivala (90 ha, +0.96 pts/yr). Causes are not "
              "tested.")
    figure(doc, FIG / "03_ranked_trends_ci.png", "4.5", "Ranked lake trends with bootstrap confidence "
                                                        "intervals.", width=5.9)
    heading(doc, "4.5 Largest Water-Area Changes", 14)
    body(doc, "Biggest losses in hectares (first window): Doddanekundi (−16.1 ha), Rampura (−14.0 ha), "
              "Dodda Bommasandra (−11.3 ha). Biggest gains: Yelahanka (+29.6 ha), Ulsoor (+24.4 ha), "
              "Madivala (+21.6 ha).")
    figure(doc, FIG / "08_loss_ledger.png", "4.6", "Loss ledger: hectares gained and lost inside the lake "
                                                   "outlines, by valley.", width=5.9)
    heading(doc, "4.6 Lakes That Lose Water However You Slice It", 14)
    body(doc, "13 lakes lost more than 20 percentage points of water cover in all 3 early-versus-late "
              "comparison windows: Rampura (64 ha), Doddanekundi (41 ha), Dodda Bommasandra (38 ha), "
              "Doddagubbi (28 ha), Abbigere (13 ha), Chikkabegur (10 ha), Muppatu Kavalu Hosa (5 ha), "
              "Panattur (5 ha), and four more lakes listed in Table 4.1.")
    figure(doc, FIG / "02_slope_chart.png", "4.7", "Slope chart of water share from the early window to the "
                                                   "late window for every tested lake.", width=5.9)
    persistent = trends[trends.persistent_loss == True].sort_values("change_ha")
    table(doc, "4.1", "The 13 lakes that lose more than 20 points of water cover in every window",
          ["Lake", "Area (ha)", "Slope (pp/yr)", "Change (ha)", "Change point"],
          [[r.name, f"{r.area_ha:.0f}", f"{r.slope_pp_yr:+.2f}",
            f"{r.change_ha:+.1f}" if pd.notna(r.change_ha) else "–",
            int(r.cp_year) if pd.notna(r.cp_year) else "–"] for r in persistent.itertuples()],
          widths=[2.2, 0.8, 1.0, 1.0, 1.0], size=9)
    heading(doc, "4.7 The Six Lakes Shown on the Poster", 14)
    body(doc, "Rampura (64 ha): 32% to 10% water cover, −1.03 pts/yr; Doddanekundi (41 ha): 63% to 24% water "
              "cover, −1.69 pts/yr; Doddagubbi (28 ha): 54% to 23% water cover, −1.05 pts/yr; Madivala "
              "(90 ha): 41% to 65% water cover, +0.96 pts/yr; Ulsoor (40 ha): 5% to 66% water cover, "
              "+1.74 pts/yr; Lalbagh (14 ha): 27% to 56% water cover, +1.14 pts/yr.")
    figure(doc, FIG / "06_before_after_panels.png", "4.8", "Before and after: water extent in the early and "
                                                          "late windows for six lakes.", width=6.1)
    figure(doc, FIG / "P2_year_by_year.png", "4.9", "Year by year: water cover for six lakes, with the "
                                                    "fitted trend.", width=5.9)
    heading(doc, "4.8 The Region-Wide Record", 14)
    body(doc, "Permanent water in the study window averaged 5.74 km² in 1988–1997 and 4.14 km² in 2012–2021 "
              "(−28%); permanent plus seasonal water 37.94 to 31.36 km² (−17%).")
    body(doc, "Region-wide permanent water swings between 1.5 km² (lowest, 1991) and 8.4 km² (highest, "
              "2001); single years can mislead, so trends use every year.")
    figure(doc, FIG / "17_region_water.png", "4.10", "Region-wide surface water, 1988–2021.", width=5.9)
    figure(doc, FIG / "09_rainfall_vs_water.png", "4.11", "Rainfall against water: the monsoon signal in the "
                                                          "city-wide record.", width=5.9)
    heading(doc, "4.9 The Net Change Depends on the Comparison Period", 14)
    body(doc, "Net change in water-covered area inside the outlines for the 3 windows (1988–1997 vs "
              "2012–2021; 1988–2000 vs 2010–2021; 1992–2001 vs 2015–2021): +108 ha, +10 ha, −116 ha. The sign "
              "flips with the window chosen because rainfall swings dominate totals, so lake-level trends are "
              "more reliable than one total.")
    figure(doc, FIG / "16_sensitivity_matrix.png", "4.12", "Sensitivity matrix: headline counts under eight "
                                                           "analysis variants and three windows.", width=5.9)
    heading(doc, "4.10 Do the Declines Survive Removing the Climate Signal?", 14)
    body(doc, "20 of 25 significant decliners remain significant declines after removing the climate signal "
              "(source: regional proxy, the mean of the other lakes).")
    figure(doc, FIG / "11_uncertainty_ribbons.png", "4.13", "Uncertainty ribbons around the estimated "
                                                            "regional trend.", width=5.9)
    heading(doc, "4.11 Step Changes", 14)
    body(doc, "62 lakes show a significant step change (Pettitt test). Most common years: 2007 (8 lakes), "
              "1998 (6 lakes), 2000 (6 lakes). Steps within one year of a Landsat sensor event: Landsat 7 "
              "scan-line failure 2003: 9 lakes; Landsat 5 imaging ends 2011: 10 lakes; Landsat 8 launch "
              "2013: 6 lakes; Landsat 9 2021: 0 lakes. Steps bunched at a sensor event deserve scrutiny "
              "against imagery.")
    figure(doc, FIG / "10_changepoints.png", "4.14", "Detected change points by year.", width=5.9)
    heading(doc, "4.12 Is the Loss Concentrated?", 14)
    body(doc, "The top 10% of lakes (11 lakes) account for 74% of all lost water area.")
    figure(doc, FIG / "12_lorenz_loss.png", "4.15", "Lorenz curve of lost water area across lakes.", width=4.9)
    heading(doc, "4.13 The Loss Ledger", 14)
    body(doc, "Largest net loss by valley: valley K (−22.6 ha over 29 lakes; 9 significant decliners). The "
              "valley ledger is the view a ward-level reader needs, because it converts a lake-by-lake result "
              "into the administrative unit that actually holds a budget.")
    table(doc, "4.2", "Largest net decline and largest net gain by valley (first window)",
          ["Valley", "Lakes", "Decline", "Increase", "Net change (ha)"],
          [[r.group, int(r.n_lakes), int(r.n_decline), int(r.n_increase), f"{r.net_change_ha:+.1f}"]
           for r in valleys.sort_values("net_change_ha").head(3).itertuples()]
          + [[r.group, int(r.n_lakes), int(r.n_decline), int(r.n_increase), f"{r.net_change_ha:+.1f}"]
             for r in valleys.sort_values("net_change_ha").tail(3).iloc[::-1].itertuples()],
          widths=[1.0, 0.8, 0.8, 0.9, 1.3], size=10)
    figure(doc, FIG / "07_state_changes.png", "4.16", "State changes: lakes moving between water, seasonal "
                                                     "water and dry states.", width=5.9)
    heading(doc, "4.14 Drivers and Their Evidence", 14)
    body(doc, "The published literature on Bengaluru attributes lake loss mainly to encroachment on lake beds "
              "and storm-water drains, sewage inflow, and the loss of catchment and connecting channels. "
              "Those are survey results from other studies, not measures of this dataset. This project tests "
              "associations between candidate drivers and observed change, and reports them as associations "
              "only: a correlation between, say, built-up share around a lake and its decline is consistent "
              "with encroachment but does not demonstrate it.")
    figure(doc, FIG / "13_driver_associations.png", "4.17", "Associations between candidate drivers and "
                                                            "observed water change; associations are not "
                                                            "causes.", width=5.5)
    heading(doc, "4.15 Robustness to Analysis Choices", 14)
    body(doc, "Across 8 analysis variants the number of significant decliners ranges from 15 to 26, "
              "significant gainers from 9 to 24, and persistent-loss lakes from 2 to 14. The counts move with "
              "the specification, but declining lakes outnumber increasing lakes in every variant, and the "
              "headline direction of the result survives every choice.")
    table(doc, "4.3", "Sensitivity of the headline counts to the analysis variant",
          ["Variant", "Tested", "Decline", "Increase", "Persistent loss", "Net change (ha)"],
          [[r.variant.replace("_", " "), r.lakes_tested, r.sig_decline, r.sig_increase,
            r.persistent_loss, f"{r.net_change_ha_window1:+.1f}"] for r in sensitivity.itertuples()],
          widths=[2.6, 0.7, 0.8, 0.8, 1.2, 1.3], size=9)
    heading(doc, "4.16 The Dashboard", 14)
    body(doc, "The dashboard is the public face of the analysis. It is a Vue 3 application served from "
              "lakewatch-frontend.onrender.com, reading the FastAPI service at lakewatch-api.onrender.com. "
              "The screenshots below are taken from the deployed site on 1 December 2026.")
    figure(doc, DOCS / "report_figures" / "web_home.jpg", "4.18", "Home page: the city-wide map, the "
                                                                 "losing/gaining split and the tested-lake "
                                                                 "count, read from the live API.", width=6.1)
    figure(doc, DOCS / "report_figures" / "web_ledger.png", "4.19", "Ledger view: hectares gained and lost "
                                                                   "by valley, custodian and ward, with the "
                                                                   "significant decliner and gainer counts.", width=6.1)
    figure(doc, DOCS / "report_figures" / "web_insights.png", "4.20", "Insights view: the same findings "
                                                                      "presented in the project's own words, "
                                                                      "each with its chart.", width=6.1)
    table(doc, "4.4", "Dashboard views and the evidence each exposes",
          ["View", "What it shows", "Question it answers"],
          [["Home", "City-wide map, losing/gaining split, tested-lake count, animated 1988→2021 record",
            "How is the city doing overall?"],
           ["Atlas", "Every lake with filters by direction, slope, search and year",
            "What is happening at this lake?"],
           ["Ledger", "Net hectares by valley, custodian and ward, with decliner/gainer counts",
            "Which administrative unit is losing most?"],
           ["Insights", "Each computed finding with its figure",
            "What does the evidence actually say?"],
           ["API", "Summary, lakes, detail, series, GeoJSON, ledgers, change points, sensitivity, overlays",
            "Can another system reuse the evidence?"]],
          widths=[0.9, 3.2, 2.2], size=9)
    heading(doc, "4.17 Discussion", 14)
    body(doc, "Three conclusions follow. First, the city-level story holds but is fragile: permanent water fell "
              "by about 28 per cent, yet the net area change flips sign between windows, so the defensible "
              "claim is about the 34-year trend, not about one before-and-after pair. Second, the lake-level "
              "story is heterogeneous: a quarter of the tested lakes decline, a fifth recover, and the rest "
              "are stable or unmeasurable at 30 m. Third, the persistent-loss list is short and stable, which "
              "is what makes it usable for decisions.")
    body(doc, "The comparison with published work is consistent rather than contradictory. Land-use studies "
              "report about a 79 per cent loss of water bodies over four decades; this analysis measures "
              "water inside the surviving outlines, so it captures deterioration rather than disappearance, "
              "and it finds a smaller but still significant loss. Lakes that vanished entirely are outside "
              "the outline set, which is a limit of the method as much as a finding about the city.")

    # ---- chapter 5
    chapter(doc, 5, "Conclusion")
    heading(doc, "5.1 Conclusion", 14)
    body(doc, "This project set out to replace a city-level claim about Bengaluru's lakes with an "
              "inspectable, lake-level record. It combined 38 years of open satellite water maps with 181 "
              "open lake outlines, built a 136.8 million row pixel-year table with PySpark, and estimated a "
              "robust trend, interval, change point and rainfall-adjusted trend for every lake. The result "
              "is a body of evidence that a reader can query, not only quote.")
    body(doc, "The main findings are that 25 lakes decline significantly, 22 increase and 68 show no clear "
              "trend; that 13 lakes lose more than 20 percentage points of water cover in every comparison "
              "window; that permanent water in the study window fell by about 28 per cent; and that the net "
              "change inside the lake outlines changes sign depending on the baseline years chosen. The last "
              "finding is as important as the others: it shows why the sensitive choice of comparison years "
              "has to be made explicit, and why a single percentage is not sufficient evidence.")
    body(doc, "The project also demonstrates that a rigorous analysis can be delivered as a product. The API "
              "and dashboard make every lake and every figure reachable in a browser, and the pipeline is "
              "reproducible from open data with a documented set of commands. What the satellite record "
              "cannot do is explain why a lake changed; that remains a question for field investigation.")
    heading(doc, "5.2 Limitations", 14)
    for t in ["Spatial resolution: at 30 m, a small lake is a few dozen pixels, so its estimate carries a "
              "wide uncertainty; the headline charts therefore use lakes of ten hectares or more.",
              "Rainfall: without a local gauge series the climate adjustment uses a regional proxy and says "
              "so; the adjusted trend should be read as a check, not as a corrected estimate.",
              "Observation gaps: years with high missing data, such as the drought year 1991, are down-weighted "
              "by the quality gates but are not eliminated.",
              "Causality: the analysis measures where and when water changed; it does not test why.",
              "Validation: no independent high-resolution ground truth has been scored yet, so the accuracy "
              "of the class labels is inherited from the JRC product."]:
        bullet(doc, t)
    heading(doc, "5.3 Future Work", 14)
    for t in ["Score a stratified sample of lake-years against high-resolution imagery to estimate the "
              "classification accuracy of the derived metrics.",
              "Add a local rainfall series (IMD or ERA5) and re-estimate the climate-adjusted trend with a "
              "measured rather than a proxy covariate.",
              "Repeat the analysis on the newer JRC release, which corrects the seasonal-water "
              "overestimation of 2016–2021, and compare the two with the sensitivity harness.",
              "Extend the monitor from yearly composites to near-real-time Sentinel-2 scenes so that a lake "
              "that dries out is flagged within weeks rather than at the end of the year.",
              "Link the loss ledger to ward-level demographic and drainage data to test whether "
              "encroachment pressure explains the persistent-loss list."]:
        bullet(doc, t)

    # ---- references
    doc.add_page_break()
    centre(doc, "REFERENCES", 16, bold=True, space_after=12)
    refs = [
        "Pekel, J.-F., Cottam, A., Gorelick, N. and Belward, A. S. (2016). High-resolution mapping of global "
        "surface water and its long-term changes. Nature, 540, 418–422.",
        "Ramachandra, T. V., Sellers, J., Bharath, H. A. and Setturu, B. (2019). Micro level analyses of "
        "environmentally disastrous urbanization in Bangalore. Environmental Monitoring and Assessment, 191.",
        "Ramachandra, T. V., Asulabha, K. S., Sincy, V., Bhat, S. and Aithal, B. H. (2015). Wetlands: "
        "Treasure of Bangalore. ENVIS Technical Report 101, Energy and Wetlands Research Group, Indian "
        "Institute of Science.",
        "ATREE-CSEI. BBMP lakes master list. Published through OpenCity under CC BY.",
        "JRC Global Surface Water, yearly classification (1984–2021). European Commission Joint Research "
        "Centre, Global Surface Water Explorer.",
        "Sen, P. K. (1968). Estimates of the regression coefficient based on Kendall's tau. Journal of the "
        "American Statistical Association, 63, 1379–1389.",
        "Mann, H. B. (1945). Nonparametric tests against trend. Econometrica, 13, 245–259.",
        "Benjamini, Y. and Hochberg, Y. (1995). Controlling the false discovery rate: a practical and "
        "powerful approach to multiple testing. Journal of the Royal Statistical Society B, 57, 289–300.",
    ]
    for i, r in enumerate(refs, 1):
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.left_indent = Inches(0.4)
        p.paragraph_format.first_line_indent = Inches(-0.4)
        set_font(p.add_run(f"[{i}]  {r}"))

    doc.core_properties.title = TITLE
    doc.core_properties.author = NAME
    doc.core_properties.subject = "BCA Project Report, Big Data Systems (DAT401)"
    out = DOCS / "Project_Report.docx"
    doc.save(out)
    print(f"saved {out.relative_to(ROOT)} ({out.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    build()
