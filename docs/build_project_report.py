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
NAME = "<Your Name>"
REGNO = "<Register Number>"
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
    grey = TMP / f"{number.replace('.', '_')}_{src.stem}.png"
    im = Image.open(src).convert("L")
    im.save(grey, optimize=True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(str(grey), width=Inches(width))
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
    centre(doc, "CHANAKYA UNIVERSITY", 16, bold=True, space_after=2)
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
    set_font(p.add_run("Date: ______________________"), 12)
    p = doc.add_paragraph()
    set_font(p.add_run("Place: ______________________"), 12)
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
    heading(doc, "4.1 Overview of the Measured Record", 14)
    body(doc, "The pipeline processed 38 yearly maps into 136.8 million pixel-year records and produced "
              "usable series for 173 of the 181 outlines. Eight outlines never held enough water to be "
              "measured; 115 lakes met the testing rules of at least 20 usable years and at least five per "
              "cent peak water cover. The headline counts are summarised in Table 4.1.")
    table(doc, "4.1", "Headline results",
          ["Measure", "Value"],
          [["Lake outlines in the master list", summary["lake_outlines"]],
           ["Lakes with usable observations", summary["lakes_with_usable_data"]],
           ["Lakes that never held enough water", summary["lakes_never_held_water"]],
           ["Lakes tested for trend", summary["lakes_trend_tested"]],
           ["Significant decline (p < 0.05)", summary["significant_decline"]],
           ["Significant increase (p < 0.05)", summary["significant_increase"]],
           ["No clear trend", summary["no_clear_trend"]],
           ["Decline after false-discovery control", summary["significant_decline_fdr"]],
           ["Increase after false-discovery control", summary["significant_increase_fdr"]],
           ["Significant results expected by chance", summary["expected_false_positives_at_alpha"]],
           ["Persistent-loss lakes (all three windows)", summary["persistent_loss_lakes"]],
           ["Pixel-year records processed", f"{summary['pixel_year_rows']:,}"],
           ["Study period", f"{summary['study_years'][0]}–{summary['study_years'][1]} ({summary['n_study_years']} years)"]],
          widths=[4.0, 1.6], size=10)
    heading(doc, "4.1.1 A Single Snapshot Can Support Opposite Conclusions", 14)
    body(doc, "The most important result is not a count but a warning. Inside the same lake outlines, the "
              "net change in water area is positive in one comparison window and negative in another: "
              "+108 hectares when 1988–1997 is compared with 2012–2021, +10 hectares for 1988–2000 against "
              "2010–2021, and −116 hectares for 1992–2001 against 2015–2021. The sign is decided by the "
              "baseline, not by the city. Any claim of the form “Bengaluru lost X hectares” is therefore a "
              "statement about the chosen decades as much as about the lakes.")
    figure(doc, FIG / "17_region_water.png", "4.1", "Surface water in the study window, 1988–2021, with the "
                                                    "early and late comparison windows shaded.", width=5.8)
    body(doc, "Permanent water, which is less sensitive to the monsoon than seasonal water, falls from a "
              "mean of about 5.7 km² in 1988–1997 to about 4.1 km² in 2012–2021, a decline of roughly 28 per "
              "cent. Total water falls from 37.9 km² to 31.4 km² over the same comparison. The permanent "
              "series is the more defensible city-level statement because it is less affected by the "
              "rainfall of a particular year, and it is the number used in the abstract.")
    heading(doc, "4.1.2 Winners and Losers", 14)
    body(doc, "Not every lake is losing. Of the 115 tested lakes, 25 show a significant decline, 22 a "
              "significant increase and 68 no clear trend. After false-discovery control the counts are 18 "
              "declines and 16 increases, which is still far above the 5.8 significant results that chance "
              "would produce. The distribution is therefore not noise: a real group of lakes is losing water, "
              "a smaller but real group is recovering, and the majority is stable or too noisy to call.")
    figure(doc, FIG / "P1_winners_and_losers.png", "4.2", "Distribution of lake trends with confidence "
                                                           "intervals; decliners outnumber gainers.", width=5.6)
    top_dec = trends[trends.slope_pp_yr.notna()].nsmallest(7, "slope_pp_yr")
    top_inc = trends[trends.slope_pp_yr.notna()].nlargest(7, "slope_pp_yr")
    rows = []
    for r in pd.concat([top_dec, top_inc]).itertuples():
        rows.append([r.name, f"{r.area_ha:.1f}", f"{r.slope_pp_yr:+.2f}", f"{r.slope_lo:+.2f}",
                     f"{r.slope_hi:+.2f}", f"{r.p_mk:.3f}" if pd.notna(r.p_mk) else "–",
                     f"{r.change_ha:+.1f}" if pd.notna(r.change_ha) else "–"])
    table(doc, "4.2", "Strongest declining and increasing lakes (points of water cover per year)",
          ["Lake", "Area (ha)", "Slope", "CI low", "CI high", "p (MK)", "Change (ha)"],
          rows, widths=[1.7, 0.8, 0.7, 0.7, 0.8, 0.7, 0.9], size=9)
    body(doc, "The pattern is consistent with the case studies: Doddanekundi and Rampura sit at the bottom "
              "of the ranking, while Ulsoor, Lalbagh and Madivala recover. A recovery is as informative as a "
              "loss, because it demonstrates that the measurement is capable of detecting improvement and "
              "that the trajectory of a lake is not fixed.")
    figure(doc, FIG / "P2_year_by_year.png", "4.3", "Yearly water cover for six lakes, showing gradual "
                                                      "decline, collapse and recovery.", width=5.9)
    heading(doc, "4.1.3 Persistent Loss", 14)
    body(doc, "Thirteen lakes lose more than 20 percentage points of water cover in every one of the three "
              "comparison windows. This is the most conservative list the project produces, because a lake "
              "must decline under every slicing of the record to appear on it. These are the lakes where a "
              "boundary, a buffer or a restoration intervention would be most defensible.")
    persistent = trends[(trends.persistent_loss == True)].sort_values("change_ha")
    table(doc, "4.3", "Lakes with persistent loss across all three windows",
          ["Lake", "Area (ha)", "Slope (pp/yr)", "Change (ha)", "Change point"],
          [[r.name, f"{r.area_ha:.1f}", f"{r.slope_pp_yr:+.2f}",
            f"{r.change_ha:+.1f}" if pd.notna(r.change_ha) else "–",
            int(r.cp_year) if pd.notna(r.cp_year) else "–"] for r in persistent.itertuples()],
          widths=[2.0, 0.8, 1.0, 1.0, 1.0], size=9)
    figure(doc, FIG / "06_before_after_panels.png", "4.4", "Before-and-after water extent for representative "
                                                          "lakes, early window against late window.", width=6.1)
    heading(doc, "4.1.4 Step Changes", 14)
    body(doc, "Gradual decline is only half of the story. The change-point analysis locates 62 significant "
              "steps. Several fall in the middle of the record rather than at its ends, which matters for "
              "interpretation: a lake that lost most of its water in one year is a different management "
              "problem from a lake that has been eroding slowly. Steps that cluster around a Landsat sensor "
              "change or a major engineering intervention deserve a check against imagery before they are "
              "read as environmental change.")
    figure(doc, FIG / "10_changepoints.png", "4.5", "Distribution of detected change points by year, with "
                                                     "sensor-change years marked.", width=5.8)
    heading(doc, "4.1.5 Loss Is Concentrated", 14)
    body(doc, "Loss is not spread evenly across the lake network. In this run, the top ten per cent of lakes "
              "account for about 74 per cent of the lost water area. A small number of large, rapidly "
              "draining lakes therefore explain most of the city-level figure, which is again an argument for "
              "reporting the lake distribution rather than only the total.")
    figure(doc, FIG / "12_lorenz_loss.png", "4.6", "Lorenz curve of water-area loss: a small share of lakes "
                                                    "accounts for most of the lost area.", width=4.8)
    heading(doc, "4.1.6 Drivers and Their Evidence", 14)
    body(doc, "The published literature attributes lake loss in Bengaluru to three dominant pressures: "
              "encroachment on lake beds and storm-water drains (reported for 98 per cent of a sample of 105 "
              "lakes), sewage inflow (reported for about 90 per cent), and the loss of catchment and "
              "connecting channels (82 per cent). These are survey results from published studies; they are "
              "not measures of this dataset, and no individual lake's change is attributed to them here. "
              "What this project adds is the measurement of where and when water changed, which those studies "
              "take as given.")
    figure(doc, FIG / "13_driver_associations.png", "4.7", "Associations between candidate drivers and "
                                                           "observed water change; associations are not causes.", width=5.4)
    heading(doc, "4.1.7 Robustness and Sensitivity", 14)
    body(doc, "The conclusions are re-estimated under eight alternative specifications, including changes to "
              "the minimum lake size, the usable-year rule, the missing-data threshold and the window "
              "definition. The counts move, but the sign of the headline result does not: declines remain "
              "more numerous than increases in every variant, and the persistent-loss list remains a small, "
              "stable set. This is the result that gives the analysis its confidence.")
    rows = []
    for r in sensitivity.itertuples():
        rows.append([r.variant.replace("_", " "), r.lakes_tested, r.sig_decline, r.sig_increase,
                     r.persistent_loss, f"{r.net_change_ha_window1:+.1f}"])
    table(doc, "4.4", "Sensitivity of headline counts to the analysis variant",
          ["Variant", "Tested", "Decline", "Increase", "Persistent loss", "Net change (ha)"],
          rows, widths=[2.6, 0.7, 0.8, 0.8, 1.2, 1.3], size=9)
    figure(doc, FIG / "16_sensitivity_matrix.png", "4.8", "Sensitivity matrix across eight analysis variants "
                                                          "and three baseline windows.", width=5.6)
    heading(doc, "4.1.8 Delivering the Evidence: API and Dashboard", 14)
    body(doc, "The analysis is only useful if it can be inspected. The project therefore exposes the "
              "products through a read-only API with endpoints for the summary, the lake list and filters, "
              "per-lake detail and time series, the GeoJSON layer, the loss ledgers, change points, window "
              "changes, sensitivity results and the yearly water overlays. A Vue dashboard consumes the API "
              "and provides four views: a home page with the headline record and the map, an atlas with "
              "filters by valley, custodian and direction, a ledger view of loss by valley and ward, and an "
              "insights view that pairs each finding with its figure. Both services are containerised and "
              "deployed on Render, and the dashboard loads the API from its public URL.")
    figure(doc, FIG / "08_loss_ledger.png", "4.9", "Loss ledger by valley and custodian, as presented in the "
                                                   "dashboard.", width=5.9)
    heading(doc, "4.2 Discussion", 14)
    body(doc, "Three conclusions follow from the analysis. First, the city-level story is real but fragile: "
              "permanent water declined by roughly 28 per cent, yet the net area change flips sign between "
              "windows, so the correct claim is about the trend across 34 years, not about a single "
              "before-and-after pair. Second, the lake-level story is heterogeneous: a quarter of the tested "
              "lakes are declining, a fifth are recovering, and the rest are stable or unmeasurable at 30 m. "
              "Third, the persistent-loss list is small enough to act on, and it is stable enough that it "
              "does not depend on the analyst's choices.")
    body(doc, "The comparison with the published literature is consistent rather than contradictory. Studies "
              "based on land-use mapping report an 79 per cent decline in water bodies over four decades; "
              "this analysis, which measures water inside the surviving outlines rather than the number of "
              "water bodies, finds a smaller but still significant loss in permanent water. The difference "
              "is expected: lakes that disappeared entirely are outside the outline set, so the analysis "
              "measures deterioration, not disappearance.")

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
