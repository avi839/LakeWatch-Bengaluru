"""Build the animated, cinematic Vanishing Waters deck.

    python poster/build_vanishing_waters_deck.py

Reads the pipeline outputs (data/processed, data/interim/classes) plus the QR in
poster/assets, writes assets to poster/deck_assets and the deck to
poster/Vanishing_Waters_Cinematic.pptx with fade transitions and staggered
entrance animations on every slide.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFilter
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls, qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
POSTER = ROOT / "poster"
ASSETS = POSTER / "deck_assets"
ASSETS.mkdir(parents=True, exist_ok=True)

INK = (4, 16, 31)
TX, MU, AM, CO, SK = "F4FBFF", "A9C6D6", "FFC65C", "FF7B7B", "6FD0FF"


def c(h: str) -> str:
    """Hex colour with the leading hash matplotlib wants."""
    return h if h.startswith("#") else "#" + h
SERIF, SANS = "Georgia", "Segoe UI"
W, H = 13.333, 7.5          # inches, 16:9

API_URL = "https://lakewatch-frontend.onrender.com"
REPO_URL = "https://github.com/avi839/LakeWatch-Bengaluru"

# ----------------------------------------------------------------- assets


def _mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def make_background(name: str, top, bottom, glow, water_glow: bool = False, lines: int = 9):
    """A dark gradient with soft glows and faint contour lines."""
    w, h = 1920, 1080
    y = np.linspace(0, 1, h)[:, None]
    ramp = (top[0] + (bottom[0] - top[0]) * y, top[1] + (bottom[1] - top[1]) * y, top[2] + (bottom[2] - top[2]) * y)
    arr = np.stack([np.repeat(ramp[0], w, 1), np.repeat(ramp[1], w, 1), np.repeat(ramp[2], w, 1)], -1).astype(np.uint8)
    img = Image.fromarray(arr, "RGB").convert("RGBA")

    glows = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glows)
    for cx, cy, r, a in glow:
        gd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(*_mix(INK, (120, 200, 255), .55)[:3], a))
    glows = glows.filter(ImageFilter.GaussianBlur(190))
    img = Image.alpha_composite(img, glows)

    if water_glow:
        a = np.load(ROOT / "data/interim/classes/2021.npy")
        mask = (a >= 2).astype(np.uint8) * 255
        m = Image.fromarray(mask, "L").resize((w, int(w * a.shape[0] / a.shape[1])), Image.BILINEAR)
        m = m.crop((0, max(0, (m.height - h) // 2), w, max(0, (m.height - h) // 2) + h))
        tint = Image.new("RGBA", (w, h), (111, 208, 255, 0))
        tint.putalpha(m.filter(ImageFilter.GaussianBlur(26)).point(lambda v: int(v * .40)))
        img = Image.alpha_composite(img, tint)

    wave = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    wd = ImageDraw.Draw(wave)
    for j in range(lines):
        pts = []
        base = h * (0.30 + 0.075 * j)
        for x in range(0, w + 12, 12):
            pts.append((x, base + 8 * np.sin(x * 0.006 + j * 1.7)))
        wd.line(pts, fill=(210, 245, 255, 10 + j * 2), width=2)
    img = Image.alpha_composite(img, wave)
    img.convert("RGB").save(ASSETS / name, quality=94, optimize=True)
    return ASSETS / name


def pixel_panel(year: int, lon: float, lat: float, span: int, out: str, px: int = 640):
    """A real 30 m-class crop around one lake, coloured like the poster."""
    a = np.load(ROOT / f"data/interim/classes/{year}.npy")
    info = json.loads((ROOT / "data/processed/layers_info.json").read_text())
    west, north = info["bounds"]["west"], info["bounds"]["north"]
    step = 0.00025
    col, row = int((lon - west) / step), int((north - lat) / step)
    half = span // 2
    win = a[max(0, row - 70): row + 70, max(0, col - 70): col + 70]
    wet = np.argwhere(win >= 2)
    if len(wet):
        row, col = max(0, row - 70) + int(wet[:, 0].mean()), max(0, col - 70) + int(wet[:, 1].mean())
    crop = a[max(0, row - half): row + half, max(0, col - half): col + half]
    rgba = np.zeros(crop.shape + (4,), np.uint8)
    rgba[crop == 1] = (230, 223, 207, 235)
    rgba[crop == 2] = (111, 208, 255, 235)
    rgba[crop == 3] = (42, 111, 219, 255)
    im = Image.fromarray(rgba, "RGBA").resize((px, px), Image.NEAREST)
    base = Image.new("RGBA", (px, px), (*INK, 255))
    Image.alpha_composite(base, im).convert("RGB").save(ASSETS / out)
    return ASSETS / out



def lake_id_for(trends: pd.DataFrame, needle: str) -> int:
    """The largest lake whose name contains the needle (namesakes are common)."""
    d = trends[trends.name.str.contains(needle, case=False, na=False)]
    return int(d.sort_values("area_ha", ascending=False).lake_id.iloc[0])

def chart_style():
    plt.rcParams.update({
        "figure.facecolor": "none", "axes.facecolor": "none", "savefig.facecolor": "none",
        "text.color": "#DFF0FB", "axes.labelcolor": "#A9C6D6",
        "xtick.color": "#A9C6D6", "ytick.color": "#A9C6D6",
        "axes.edgecolor": "#FFFFFF33", "axes.linewidth": .8,
        "grid.color": "#FFFFFF14", "grid.linewidth": .8,
        "font.family": "Segoe UI", "font.size": 12,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.titlesize": 15, "axes.titleweight": "bold",
    })


def chart_fates(trends: pd.DataFrame, lake_year: pd.DataFrame):
    names = [("Doddanekundi", "Doddanekundi", CO), ("Rampura", "Rampura", CO), ("Ulsoor", "Ulsoor", SK)]
    fig, axes = plt.subplots(1, 3, figsize=(10.6, 3.5), dpi=200)
    for ax, (key, label, col) in zip(axes, names):
        lid = lake_id_for(trends, key)
        d = lake_year[(lake_year.lake_id == lid) & lake_year.usable]
        early = d[(d.year >= 1988) & (d.year <= 1997)].water_share.mean() * 100
        late = d[(d.year >= 2012) & (d.year <= 2021)].water_share.mean() * 100
        ax.plot(d.year, d.water_share * 100, color=c(col), lw=2.6, solid_capstyle="round")
        ax.plot(d.year, d.water_share * 100, color=c(col), lw=8, alpha=.12)
        ax.set_ylim(0, 100)
        ax.set_xlim(1988, 2021)
        ax.set_title(f"{label}   {early:.0f}% → {late:.0f}%", loc="left", pad=14, color="#FFFFFF")
        ax.grid(axis="y", alpha=.5)
        ax.set_yticks([0, 50, 100])
        ax.set_yticklabels(["0", "50", "100"])
        ax.set_xticks([1988, 2000, 2012, 2021])
    fig.tight_layout(pad=1.1)
    fig.savefig(ASSETS / "chart_fates.png", transparent=True)
    plt.close(fig)


def chart_ranked(trends: pd.DataFrame):
    d = trends[(trends.area_ha >= 10) & trends.slope_pp_yr.notna()].copy()
    d = pd.concat([d.nlargest(7, "slope_pp_yr"), d.nsmallest(7, "slope_pp_yr")]).drop_duplicates("lake_id")
    d = d.sort_values("slope_pp_yr")
    fig, ax = plt.subplots(figsize=(7.2, 5.6), dpi=200)
    cols = [c(CO) if v < 0 else c(SK) for v in d.slope_pp_yr]
    ax.barh(np.arange(len(d)), d.slope_pp_yr, color=cols, height=.62)
    ax.set_yticks(np.arange(len(d)))
    ax.set_yticklabels([f"{n}" for n in d.name.str.title()], fontsize=11)
    ax.axvline(0, color="#FFFFFF55", lw=1)
    ax.set_xlabel("trend in water cover (points per year)")
    ax.grid(axis="x", alpha=.4)
    ax.set_xlim(-2.1, 2.1)
    fig.tight_layout(pad=.8)
    fig.savefig(ASSETS / "chart_ranked.png", transparent=True)
    plt.close(fig)


def chart_years(lake_year: pd.DataFrame, trends: pd.DataFrame):
    picks = ["Rampura", "Doddanekundi", "Doddagubbi", "Madivala", "Ulsoor", "Lalbagh"]
    fig, axes = plt.subplots(2, 3, figsize=(11.4, 4.3), dpi=200, sharex=True, sharey=True)
    for ax, name in zip(axes.ravel(), picks):
        lid = lake_id_for(trends, name)
        d = lake_year[(lake_year.lake_id == lid) & lake_year.usable]
        slope = trends.loc[trends.lake_id == lid, "slope_pp_yr"].iloc[0]
        col = SK if slope and slope > 0 else CO
        ax.plot(d.year, d.water_share * 100, color=c(col), lw=2.2)
        ax.fill_between(d.year, d.water_share * 100, color=c(col), alpha=.13)
        ax.set_title(f"{name}  ({trends.loc[trends.lake_id == lid, 'area_ha'].iloc[0]:.0f} ha)",
                     loc="left", fontsize=13, pad=8, color="#FFFFFF")
        ax.set_ylim(0, 100)
        ax.set_xlim(1988, 2021)
        ax.grid(axis="y", alpha=.35)
        ax.set_xticks([1988, 2000, 2012, 2021])
    fig.tight_layout(pad=1.0)
    fig.savefig(ASSETS / "chart_years.png", transparent=True)
    plt.close(fig)


def chart_region(city: pd.DataFrame):
    d = city[(city.valid_pct > 1) & (city.year >= 1988) & (city.year <= 2021)]
    fig, ax = plt.subplots(figsize=(10.2, 4.1), dpi=200)
    ax.axvspan(1988, 1997, color="#FFFFFF", alpha=.05)
    ax.axvspan(2012, 2021, color="#FFFFFF", alpha=.05)
    ax.plot(d.year, d.tot_km2, color=c(AM), lw=2.6, label="permanent + seasonal")
    ax.plot(d.year, d.perm_km2, color="#DFF0FB", lw=2.2, label="permanent")
    e, l = d[d.year <= 1997], d[d.year >= 2012]
    ax.hlines(e.tot_km2.mean(), 1988, 1997, color=c(AM), ls="--", lw=1.4)
    ax.hlines(l.tot_km2.mean(), 2012, 2021, color=c(AM), ls="--", lw=1.4)
    ax.set_ylabel("surface water (km²)")
    ax.set_xlim(1988, 2021)
    ax.grid(axis="y", alpha=.35)
    ax.legend(frameon=False, loc="upper right", ncols=2, fontsize=11)
    ax.annotate("1991: very dry year", xy=(1991, 10), xytext=(1994.4, 16),
                color=c(CO), fontsize=11, arrowprops=dict(arrowstyle="-", color=c(CO), lw=1))
    fig.tight_layout(pad=.7)
    fig.savefig(ASSETS / "chart_region.png", transparent=True)
    plt.close(fig)


# ----------------------------------------------------------------- deck


def rgb(hexstr: str) -> RGBColor:
    """6-digit hex; an 8-digit value keeps its alpha through style()."""
    return RGBColor.from_string(hexstr[:6].upper())


def _set_alpha(srgb, alpha: float):
    srgb.append(parse_xml(f'<a:alpha {nsdecls("a")} val="{int(max(0.0, min(1.0, alpha)) * 100000)}"/>'))


def style(shape, fill: str, line: str, width: float = 0.75):
    """Solid fill + line, honouring #RRGGBBAA alpha in the hex strings."""
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.color.rgb = rgb(line)
    shape.line.width = Pt(width)
    srgb = list(shape._element.spPr.iter(qn("a:srgbClr")))
    if len(fill) == 8 and srgb:
        _set_alpha(srgb[0], int(fill[6:8], 16) / 255)
    if len(line) == 8 and len(srgb) > 1:
        _set_alpha(srgb[1], int(line[6:8], 16) / 255)
    return shape


def text(slide, x, y, w, h, content, size=18, color=TX, font=SANS, bold=False,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.16, tracking=None,
         caps=False, italic=False):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    lines = content.split("\n")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        r = p.add_run()
        r.text = line.upper() if caps else line
        f = r.font
        f.name, f.size, f.bold, f.italic = font, Pt(size), bold, italic
        f.color.rgb = rgb(color)
        if tracking:
            r._r.get_or_add_rPr().set("spc", str(int(tracking * 100)))
    return box


def kicker(slide, label, y=0.95, color=AM):
    return text(slide, 0.9, y, 10.5, 0.3, label, size=11.5, color=color, bold=True,
                caps=True, tracking=2.6)


def head(slide, label, y=1.3, size=44, w=10.6, h=1.9, color=TX):
    return text(slide, 0.86, y, w, h, label, size=size, color=color, font=SERIF, bold=True,
                spacing=1.02)


def stat(slide, x, y, value, label, color=AM, size=64, w=3.0):
    h = size * 0.0198
    v = text(slide, x, y, w, h, value, size=size, color=color, font=SERIF, bold=True, spacing=1.0)
    text(slide, x, y + h - 0.03, w, 0.6, label, size=11.5, color=MU, caps=True, tracking=1.6)
    return v


def chip(slide, x, y, label, color=MU, w=None):
    size = 11.5
    width = w or max(1.1, 0.115 * len(label) + 0.42)
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(width), Inches(0.36))
    s.adjustments[0] = 0.5
    style(s, "FFFFFF14", "FFFFFF3D", 0.75)
    tf = s.text_frame
    tf.word_wrap = False
    tf.margin_left = tf.margin_right = Inches(0.14)
    tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = label
    r.font.name, r.font.size, r.font.bold = SANS, Pt(size), True
    r.font.color.rgb = rgb(color)
    return s


def card(slide, x, y, w, h, fill="FFFFFF0F"):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.adjustments[0] = 0.08
    style(s, fill, "FFFFFF2B", 0.75)
    s.shadow.inherit = False
    return s


def button(slide, x, y, w, label, url, primary=True):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(0.5))
    s.adjustments[0] = 0.5
    style(s, AM if primary else "FFFFFF1A", AM if primary else "FFFFFF55", 1)
    tf = s.text_frame
    tf.margin_left = tf.margin_right = Inches(0.1)
    tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = label
    r.font.name, r.font.size, r.font.bold = SANS, Pt(12), True
    r.font.color.rgb = rgb("1B1200" if primary else TX)
    s.click_action.hyperlink.address = url
    return s


def furniture(slide, n):
    text(slide, 0.9, 0.42, 6.0, 0.25, "LAKEWATCH BENGALURU", size=10, color="B6CBD8", bold=True, tracking=2.4)
    text(slide, 11.9, 6.85, 1.0, 0.25, f"{n:02d} / 11", size=9.5, color="7E98A8", align=PP_ALIGN.RIGHT, tracking=1.4)


def animate(slide, shapes, delays=None, duration=650):
    """One click plays the slide: each shape fades in, staggered."""
    if not delays:
        delays = [int(i * 190) for i in range(len(shapes))]
    if len(delays) < len(shapes):
        delays = list(delays) + [delays[-1] + 190 * (i + 1) for i in range(len(shapes) - len(delays))]
    nodes, cid = [], 5
    for i, (shape, delay) in enumerate(zip(shapes, delays)):
        kind = "clickEffect" if i == 0 else "withEffect"
        sid = shape.shape_id
        nodes.append(f"""
        <p:par><p:cTn id="{cid}" presetID="10" presetClass="entr" presetSubtype="0" fill="hold" grpId="0" nodeType="{kind}">
          <p:stCondLst><p:cond delay="{delay}"/></p:stCondLst>
          <p:childTnLst>
            <p:set><p:cBhvr><p:cTn id="{cid + 1}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>
              <p:tgtEl><p:spTgt spid="{sid}"/></p:tgtEl>
              <p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr>
              <p:to><p:strVal val="visible"/></p:to></p:set>
            <p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="{cid + 2}" dur="{duration}"/>
              <p:tgtEl><p:spTgt spid="{sid}"/></p:tgtEl></p:cBhvr></p:animEffect>
          </p:childTnLst>
        </p:cTn></p:par>""")
        cid += 3
    xml = f"""<p:timing {nsdecls('p')}>
  <p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot">
    <p:childTnLst><p:seq concurrent="1" nextAc="seek">
      <p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>
        <p:par><p:cTn id="3" fill="hold"><p:stCondLst><p:cond delay="indefinite"/></p:stCondLst><p:childTnLst>
          <p:par><p:cTn id="4" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>
            {''.join(nodes)}
          </p:childTnLst></p:cTn></p:par>
        </p:childTnLst></p:cTn></p:par>
      </p:childTnLst></p:cTn>
      <p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>
      <p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst>
    </p:seq></p:childTnLst>
  </p:cTn></p:par></p:tnLst>
</p:timing>"""
    slide._element.append(parse_xml(xml))


def transition(slide, speed="slow"):
    el = parse_xml(f'<p:transition {nsdecls("p")} spd="{speed}"><p:fade/></p:transition>')
    timing = slide._element.find(qn("p:timing"))
    if timing is not None:
        timing.addprevious(el)
    else:
        slide._element.append(el)


# ----------------------------------------------------------------- build


def build():
    chart_style()
    trends = pd.read_parquet(ROOT / "data/processed/lake_trends.parquet")
    lake_year = pd.read_parquet(ROOT / "data/processed/lake_year.parquet")
    city = pd.read_parquet(ROOT / "data/processed/city_yearly.parquet")

    bg_main = make_background("bg_main.png", (5, 18, 34), (2, 9, 20), [(1500, 120, 700, 55), (200, 980, 620, 40)])
    bg_title = make_background("bg_title.png", (6, 22, 42), (2, 8, 18), [(1420, 260, 780, 70), (260, 900, 640, 45)], water_glow=True)
    bg_end = make_background("bg_end.png", (10, 24, 40), (3, 10, 20), [(1300, 820, 760, 60), (240, 200, 520, 40)], water_glow=True)

    chart_fates(trends, lake_year)
    chart_ranked(trends)
    chart_years(lake_year, trends)
    chart_region(city)

    ulsoor = trends.loc[trends.name.str.contains("Ulsoor", case=False, na=False)].iloc[0]
    pixel_panel(2021, ulsoor.lon, ulsoor.lat, 70, "px_far.png")
    pixel_panel(2021, ulsoor.lon, ulsoor.lat, 26, "px_mid.png")
    pixel_panel(2021, ulsoor.lon, ulsoor.lat, 10, "px_near.png")

    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(W), Inches(H)
    blank = prs.slide_layouts[6]

    def new_slide(bg):
        s = prs.slides.add_slide(blank)
        s.shapes.add_picture(str(bg), 0, 0, width=prs.slide_width, height=prs.slide_height)
        return s

    # 1 ------------------------------------------------------------------
    s = new_slide(bg_title)
    f = [kicker(s, "A story told from orbit", y=2.02),
         text(s, 0.82, 2.3, 9.6, 2.64, "VANISHING\nWATERS", size=80, color="FFFFFF", font=SERIF, bold=True, spacing=0.92),
         text(s, 0.9, 5.02, 7.8, 0.9, "What 34 years of satellite memory tell us about Bengaluru's lakes.",
              size=21, color=MU, spacing=1.3),
         text(s, 0.9, 6.0, 9.5, 0.3, "34 years   ·   181 lakes   ·   136.8 M pixel records   ·   PySpark",
              size=13, color="CFDEE9", bold=True, tracking=1.2),
         text(s, 0.9, 6.5, 9.5, 0.3, "Shanmukha  ·  School of Engineering, Chanakya University  ·  Lake 2026",
              size=11.5, color="9DB7C7", tracking=1.4)]
    s.notes_slide.notes_text_frame.text = (
        "Open slowly. Pause on the title. Bengaluru was once a city of lakes. "
        "Satellites remember what we forget.")
    animate(s, f, [0, 300, 1100, 1600, 1900])
    transition(s)

    # 2 ------------------------------------------------------------------
    s = new_slide(bg_main)
    furniture(s, 2)
    f = [kicker(s, "Chapter 1  ·  The city that grew over its water"),
         head(s, "Once, a city of lakes.\nThen the concrete came.", size=42, h=2.0),
         text(s, 0.9, 3.28, 8.0, 0.35, "Greater Bengaluru, 1973 to 2017", size=15, color=MU, tracking=1.2),
         stat(s, 0.86, 3.86, "+1,028%", "urban area", AM, 66),
         stat(s, 5.52, 3.86, "−88%", "vegetation", CO, 66),
         stat(s, 8.72, 3.86, "−79%", "water bodies", CO, 66),
         text(s, 0.9, 6.4, 10.0, 0.3, "Source: Ramachandra, Sellers, Bharath & Setturu (2019), Environ Monit Assess 191.",
              size=10.5, color="7E98A8")]
    s.notes_slide.notes_text_frame.text = (
        "Land on the number. 1,028 percent in 44 years. Source: Ramachandra et al. 2019.")
    animate(s, f, [0, 350, 1000, 1300, 1600, 1900, 2400])
    transition(s)

    # 3 ------------------------------------------------------------------
    s = new_slide(bg_main)
    furniture(s, 3)
    f = [kicker(s, "Chapter 2  ·  Through a satellite's eyes"),
         head(s, "Zoom in.\nEverything is squares.", size=38, w=6.2, h=1.8)]
    for i, (img, cap) in enumerate([("px_far.png", "zoomed out"), ("px_mid.png", "closer"), ("px_near.png", "30 m squares")]):
        x = 0.9 + i * 3.28
        text(s, x, 3.16, 3.0, 0.28, cap, size=10.5, color="9DB7C7", caps=True, tracking=2.0)
        pic = s.shapes.add_picture(str(ASSETS / img), Inches(x), Inches(3.5), Inches(3.0), Inches(3.0))
        f.append(pic)
    f.append(text(s, 11.05, 3.16, 1.75, 2.0,
                  "Each square is 30 m × 30 m.\n\nA lake is a few hundred of them; the smallest, a handful.",
                  size=10.5, color=MU, spacing=1.35))
    legend = s.shapes.add_textbox(Inches(11.05), Inches(5.42), Inches(1.9), Inches(1.1))
    ltf = legend.text_frame
    ltf.word_wrap = False
    for i, (label, col) in enumerate([("not water", "E6DFCF"), ("seasonal water", SK), ("permanent water", "2A6FDB")]):
        lp = ltf.paragraphs[0] if i == 0 else ltf.add_paragraph()
        lp.line_spacing = 1.5
        r1 = lp.add_run()
        r1.text = "■ "
        r1.font.name, r1.font.size = SANS, Pt(11)
        r1.font.color.rgb = rgb(col)
        r2 = lp.add_run()
        r2.text = label
        r2.font.name, r2.font.size = SANS, Pt(10.5)
        r2.font.color.rgb = rgb(MU)
    f.append(legend)
    f.append(text(s, 0.9, 6.72, 8.0, 0.3, "Landsat has photographed the same ground every 16 days since 1984.",
                  size=11, color="7E98A8"))
    s.notes_slide.notes_text_frame.text = (
        "Zoom in until the lake becomes squares. Each square is 30 metres. "
        "This is what the satellite really sees.")
    animate(s, f, [0, 300, 800, 1000, 1200, 1600, 2000])
    transition(s)

    # 4 ------------------------------------------------------------------
    s = new_slide(bg_main)
    furniture(s, 4)
    f = [kicker(s, "Chapter 3  ·  The big-data engine"),
         head(s, "38 maps. 3.6 million pixels each.", size=38, h=1.0)]
    steps = [("1", "Landsat", "1984–2021"), ("2", "JRC water", "maps"), ("3", "PySpark", "136.8 M rows"),
             ("4", "Lake time", "series"), ("5", "Trends", "+ API")]
    for i, (n, a, b) in enumerate(steps):
        x = 1.0 + i * 2.33
        ring = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(2.72), Inches(0.86), Inches(0.86))
        ring.fill.solid()
        ring.fill.fore_color.rgb = rgb(AM if i == 2 else "0B3B57")
        ring.line.color.rgb = rgb(SK)
        ring.line.width = Pt(1.2)
        tf = ring.text_frame
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = n
        r.font.name, r.font.size, r.font.bold = SANS, Pt(15), True
        r.font.color.rgb = rgb("1B1200" if i == 2 else SK)
        if i < 4:
            text(s, x + 1.02, 3.05, 1.2, 0.3, "→", size=15, color="FFFFFF55")
        f.append(ring)
        f.append(text(s, x - 0.15, 3.72, 1.9, 0.7, f"{a}\n{b}", size=12, color=TX, spacing=1.25, align=PP_ALIGN.CENTER))
    f.append(stat(s, 0.9, 4.62, "136.8 M", "pixel-year records scanned with PySpark", AM, 52, w=5.0))
    f.append(stat(s, 6.2, 4.62, "181", "lakes, each followed year by year", SK, 52, w=4.0))
    x = 0.9
    for label, width in [("Python", 1.12), ("PySpark", 1.2), ("Parquet", 1.2), ("GeoPandas", 1.42),
                         ("Theil–Sen + Mann–Kendall", 2.55), ("FastAPI", 1.18)]:
        f.append(chip(s, x, 6.12, label, MU, w=width))
        x += width + 0.16
    s.notes_slide.notes_text_frame.text = (
        "38 maps times 3.6 million pixels is 136.8 million rows. PySpark counted them all, "
        "then each lake got its own time series.")
    animate(s, f, [0, 300] + [700 + i * 130 for i in range(10)] + [2200, 2400] + [2600 + i * 90 for i in range(6)])
    transition(s)

    # 5 ------------------------------------------------------------------
    s = new_slide(bg_main)
    furniture(s, 5)
    f = [kicker(s, "Chapter 4  ·  Three lakes, three fates"),
         head(s, "Watch the water.", size=42, h=0.9),
         text(s, 0.9, 2.3, 8.4, 0.4, "Water cover = share of the lake outline holding water, 1988–97 vs 2012–21.",
              size=13, color=MU)]
    f.append(s.shapes.add_picture(str(ASSETS / "chart_fates.png"), Inches(0.9), Inches(2.85), Inches(10.9)))
    f.append(text(s, 0.9, 6.5, 10.5, 0.3, "Chosen to show the pattern, not drawn at random.",
                  size=10.5, color="7E98A8"))
    s.notes_slide.notes_text_frame.text = (
        "Three characters. Doddanekundi drained, Rampura faded, Ulsoor came back. "
        "Water cover is the share of the outline holding water.")
    animate(s, f, [0, 300, 700, 1100, 1900])
    transition(s)

    # 6 ------------------------------------------------------------------
    s = new_slide(bg_main)
    furniture(s, 6)
    f = [kicker(s, "Chapter 5  ·  Winners and losers"),
         head(s, "Not every lake is losing.", size=34, h=1.55, w=4.7)]
    f.append(stat(s, 0.86, 3.02, "25", "lakes decline significantly", CO, 54, w=4.4))
    f.append(stat(s, 0.86, 4.26, "22", "increase significantly", SK, 54, w=4.4))
    f.append(stat(s, 0.86, 5.5, "68", "no clear trend (of 115 tested)", "B8C6D2", 54, w=4.4))
    f.append(s.shapes.add_picture(str(ASSETS / "chart_ranked.png"), Inches(5.9), Inches(1.7), Inches(6.3)))
    f.append(text(s, 5.95, 6.62, 5.6, 0.3, "Points of water cover per year · p < 0.05 · lakes ≥ 10 ha",
                  size=9.5, color="7E98A8"))
    s.notes_slide.notes_text_frame.text = (
        "Be honest. 25 decline, 22 recover, 68 no clear trend. Trend in points of water cover per year, "
        "lakes of 10 hectares or more.")
    animate(s, f, [0, 300, 700, 1000, 1300, 1700, 2600])
    transition(s)

    # 7 ------------------------------------------------------------------
    s = new_slide(bg_main)
    furniture(s, 7)
    f = [kicker(s, "Chapter 6  ·  Year by year"),
         head(s, "Collapse, and comeback.", size=40, h=0.9)]
    f.append(s.shapes.add_picture(str(ASSETS / "chart_years.png"), Inches(0.9), Inches(1.95), Inches(11.4)))
    f.append(text(s, 0.9, 6.45, 11.0, 0.7,
                  "13 lakes lost more than 20 points of water cover in all three comparison windows.",
                  size=15, color=AM, bold=True))
    s.notes_slide.notes_text_frame.text = (
        "Collapse and comeback. Ulsoor steps up around 2004. 13 lakes lose more than 20 points in all three windows.")
    animate(s, f, [0, 300, 700, 2100])
    transition(s)

    # 8 ------------------------------------------------------------------
    s = new_slide(bg_main)
    furniture(s, 8)
    f = [kicker(s, "Chapter 7  ·  The whole window"),
         head(s, "Rain can fool a snapshot.", size=40, h=0.9)]
    f.append(s.shapes.add_picture(str(ASSETS / "chart_region.png"), Inches(0.9), Inches(2.05), Inches(9.8)))
    f.append(text(s, 0.9, 6.02, 5.4, 1.0, "5.7 → 4.1 km²\npermanent water, about −28%",
                  size=14, color=AM, bold=True, spacing=1.2))
    f.append(text(s, 6.7, 6.02, 5.6, 1.0, "+108 · +10 · −116 ha\nnet change flips sign with the baseline window",
                  size=14, color=SK, bold=True, spacing=1.2))
    s.notes_slide.notes_text_frame.text = (
        "Rain can fool a snapshot. 1991 is a very dry year. Net change in the outlines flips sign with the baseline.")
    animate(s, f, [0, 300, 700, 1800, 2000])
    transition(s)

    # 9 ------------------------------------------------------------------
    s = new_slide(bg_main)
    furniture(s, 9)
    f = [kicker(s, "Chapter 8  ·  Why do lakes disappear?"),
         head(s, "The usual suspects.", size=40, h=0.9)]
    cards = [("98%", "of 105 lakes encroached", "Buildings on lake beds, edges and drains"),
             ("~90%", "of lakes sewage-fed", "Untreated waste water; 38% ringed by slums"),
             ("82%", "lost catchment", "Built over, drains blocked: lakes starve")]
    for i, (v, l, note) in enumerate(cards):
        x = 0.86 + i * 4.12
        f.append(card(s, x, 2.45, 3.8, 1.95))
        f.append(text(s, x + 0.3, 2.65, 3.2, 0.9, v, size=46, color=CO, font=SERIF, bold=True))
        f.append(text(s, x + 0.3, 3.5, 3.2, 0.35, l, size=11.5, color=TX, bold=True, caps=True, tracking=1.2))
        f.append(text(s, x + 0.3, 3.85, 3.2, 0.5, note, size=10.5, color=MU, spacing=1.25))
    f.append(card(s, 0.86, 4.72, 11.6, 1.55))
    f.append(text(s, 1.16, 4.95, 5.4, 0.35, "A hotter city: land surface temperature", size=13, color=TX, bold=True))
    bar = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.16), Inches(5.42), Inches(8.4), Inches(0.16))
    bar.adjustments[0] = 0.5
    grad = bar.fill
    grad.gradient()
    grad.gradient_stops[0].color.rgb = rgb(SK)
    grad.gradient_stops[0].position = 0.0
    grad.gradient_stops[1].color.rgb = rgb(CO)
    grad.gradient_stops[1].position = 1.0
    bar.line.fill.background()
    f.append(bar)
    f.append(text(s, 1.16, 5.68, 2.0, 0.3, "33 °C  →  41 °C", size=12, color=AM, bold=True))
    f.append(text(s, 1.16, 5.98, 10.9, 0.28, "1992 → 2017, tied to falling vegetation. Sources: IISc ENVIS Report 101 (2015); Murali & Pradhan (2025).",
                  size=9.5, color="7E98A8"))
    s.notes_slide.notes_text_frame.text = (
        "These numbers come from published IISc studies. Our satellite data shows where water changed, not why.")
    animate(s, f, [0, 300] + [600 + i * 160 for i in range(9)] + [2000, 2200, 2400, 2600])
    transition(s)

    # 10 -----------------------------------------------------------------
    s = new_slide(bg_main)
    furniture(s, 10)
    f = [kicker(s, "Chapter 9  ·  Honest limits"),
         head(s, "What the data can't tell you.", size=40, h=0.9)]
    limits = [("30 m pixels", "Lakes of a few hectares are a few dozen squares: noisy. Headline charts use 10 ha or more.", AM),
              ("Rain and sensors", "1991 is a very low year; abrupt steps (about 2004, 2007–10) need imagery checks.", AM),
              ("Not causes", "We map where water changed. Why the gainers gained is untested.", AM),
              ("Loss is concentrated", "In this run, the top 10% of lakes account for about 74% of lost water area.", SK),
              ("No ground truth yet", "Next: validate a sample of lakes with high-resolution imagery.", SK),
              ("Robustness", "8 analysis variants, 3 baseline windows, bootstrap intervals.", SK)]
    for i, (t, body, col) in enumerate(limits):
        x, y = 0.86 + (i % 3) * 4.12, 2.35 + (i // 3) * 2.28
        f.append(card(s, x, y, 3.8, 1.98))
        f.append(text(s, x + 0.28, y + 0.24, 3.2, 0.3, t, size=13, color=col, bold=True))
        f.append(text(s, x + 0.28, y + 0.66, 3.25, 1.1, body, size=10.5, color=MU, spacing=1.35))
    s.notes_slide.notes_text_frame.text = (
        "Name the limits yourself before anyone asks. These are strengths of an honest analysis, not weaknesses.")
    animate(s, f, [0, 300] + [600 + i * 120 for i in range(18)])
    transition(s)

    # 11 -----------------------------------------------------------------
    s = new_slide(bg_end)
    furniture(s, 11)
    f = [kicker(s, "Finale  ·  What now?"),
         head(s, "The satellites are still watching.\nSo should we.", size=42, w=9.1, h=2.45)]
    for i, (a, b) in enumerate([("Protect", "the 13 persistent losers"), ("Clean", "only treated sewage in"),
                                ("Keep watching", "an open pipeline & API")]):
        x = 0.9 + i * 3.35
        f.append(text(s, x, 4.06, 3.1, 0.7, f"{a}\n{b}", size=11.5, color=MU, spacing=1.35))
    f.append(button(s, 0.9, 5.12, 3.5, "Explore the live platform →", API_URL, primary=True))
    f.append(button(s, 4.62, 5.12, 2.9, "GitHub repo →", REPO_URL, primary=False))
    f.append(text(s, 0.9, 6.05, 6.6, 0.3, "lakewatch-frontend.onrender.com", size=10.5, color="9DB7C7", tracking=1.2))
    qr_card = card(s, 10.35, 3.9, 2.42, 2.55)
    f.append(qr_card)
    qr = s.shapes.add_picture(str(POSTER / "assets/github-qr.png"), Inches(10.55), Inches(4.06), Inches(1.5), Inches(1.5))
    qr.click_action.hyperlink.address = REPO_URL
    f.append(qr)
    f.append(text(s, 12.15, 4.12, 0.6, 0.3, "SCAN", size=9, color=AM, bold=True, tracking=2.0))
    f.append(text(s, 10.55, 5.68, 2.1, 0.6, "github.com/avi839/\nLakeWatch-Bengaluru", size=9, color=MU, spacing=1.3))
    f.append(text(s, 0.9, 6.75, 11.0, 0.3, "Data: JRC Global Surface Water (Pekel et al. 2016); ATREE-CSEI lake outlines via OpenCity (CC BY).",
                  size=9.5, color="7E98A8"))
    s.notes_slide.notes_text_frame.text = (
        "Close with hope. Lakes that recovered prove it is possible. Say the last line and stop.")
    animate(s, f, [0, 300, 900, 1100, 1300, 1500, 1800, 2100, 2200, 2400, 2500, 2700, 2900])
    transition(s, "slow")

    out = POSTER / "Vanishing_Waters_Cinematic.pptx"
    prs.save(out)
    print(f"saved {out.relative_to(ROOT)}  ({out.stat().st_size / 1e6:.2f} MB, {len(prs.slides.__iter__.__self__._sldIdLst)} slides)")


if __name__ == "__main__":
    build()
