"""
LakeWatch Bengaluru - Enhanced Presentation with Actual Graphs
Includes all the generated figures from outputs/figures/
"""

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor
import os

def create_presentation_with_images():
    prs = Presentation()
    prs.slide_width = Inches(10)
    prs.slide_height = Inches(7.5)
    
    # Base paths
    figures_path = "outputs/figures"
    
    # Define colors
    dark_blue = RGBColor(31, 78, 121)
    light_blue = RGBColor(68, 114, 196)
    accent_orange = RGBColor(237, 125, 49)
    text_gray = RGBColor(89, 89, 89)
    
    def add_title_slide(title, subtitle=""):
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        background = slide.shapes.add_shape(1, 0, 0, prs.slide_width, prs.slide_height)
        background.fill.solid()
        background.fill.fore_color.rgb = dark_blue
        background.line.color.rgb = dark_blue
        
        title_box = slide.shapes.add_textbox(Inches(0.5), Inches(2.5), Inches(9), Inches(1.5))
        title_frame = title_box.text_frame
        title_frame.text = title
        title_frame.paragraphs[0].font.size = Pt(54)
        title_frame.paragraphs[0].font.bold = True
        title_frame.paragraphs[0].font.color.rgb = RGBColor(255, 255, 255)
        title_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
        
        if subtitle:
            subtitle_box = slide.shapes.add_textbox(Inches(0.5), Inches(4.2), Inches(9), Inches(1))
            subtitle_frame = subtitle_box.text_frame
            subtitle_frame.text = subtitle
            subtitle_frame.paragraphs[0].font.size = Pt(28)
            subtitle_frame.paragraphs[0].font.color.rgb = RGBColor(200, 200, 200)
            subtitle_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
        
        return slide
    
    def add_content_slide(title, content_items):
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        
        title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.3), Inches(9), Inches(0.8))
        title_frame = title_box.text_frame
        title_frame.text = title
        title_frame.paragraphs[0].font.size = Pt(36)
        title_frame.paragraphs[0].font.bold = True
        title_frame.paragraphs[0].font.color.rgb = dark_blue
        
        content_top = Inches(1.3)
        content_box = slide.shapes.add_textbox(Inches(0.7), content_top, Inches(8.6), Inches(5.7))
        text_frame = content_box.text_frame
        text_frame.word_wrap = True
        
        for i, item in enumerate(content_items):
            if i > 0:
                p = text_frame.add_paragraph()
            else:
                p = text_frame.paragraphs[0]
            
            if isinstance(item, tuple):
                p.text = item[0]
                p.level = item[1] if len(item) > 1 else 0
            else:
                p.text = item
                p.level = 0
            
            p.font.size = Pt(18 if p.level == 0 else 16)
            p.font.color.rgb = text_gray
            p.space_after = Pt(10)
        
        return slide
    
    def add_image_slide(title, image_filename, caption="", explanation_items=None):
        """Add a slide with an image and optional explanation text"""
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        
        # Title
        title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.2), Inches(9), Inches(0.6))
        title_frame = title_box.text_frame
        title_frame.text = title
        title_frame.paragraphs[0].font.size = Pt(28)
        title_frame.paragraphs[0].font.bold = True
        title_frame.paragraphs[0].font.color.rgb = dark_blue
        
        # Image path
        image_path = os.path.join(figures_path, image_filename)
        
        if explanation_items:
            # Split layout: image on left, explanation on right
            if os.path.exists(image_path):
                try:
                    slide.shapes.add_picture(image_path, Inches(0.3), Inches(1), width=Inches(5))
                except Exception as e:
                    print(f"Warning: Could not add image {image_filename}: {e}")
            
            # Explanation text on right
            text_box = slide.shapes.add_textbox(Inches(5.5), Inches(1), Inches(4.2), Inches(6))
            text_frame = text_box.text_frame
            text_frame.word_wrap = True
            
            for i, item in enumerate(explanation_items):
                if i > 0:
                    p = text_frame.add_paragraph()
                else:
                    p = text_frame.paragraphs[0]
                
                if isinstance(item, tuple):
                    p.text = item[0]
                    p.level = item[1] if len(item) > 1 else 0
                else:
                    p.text = item
                    p.level = 0
                
                p.font.size = Pt(14 if p.level == 0 else 12)
                p.font.color.rgb = text_gray
                p.space_after = Pt(6)
        else:
            # Full image with caption
            if os.path.exists(image_path):
                try:
                    # Try to fit image nicely
                    slide.shapes.add_picture(image_path, Inches(0.5), Inches(1), width=Inches(9))
                except Exception as e:
                    print(f"Warning: Could not add image {image_filename}: {e}")
            else:
                # Placeholder
                placeholder = slide.shapes.add_textbox(Inches(2), Inches(3), Inches(6), Inches(1))
                p_frame = placeholder.text_frame
                p_frame.text = f"[Graph: {image_filename}]"
                p_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
                p_frame.paragraphs[0].font.size = Pt(16)
                p_frame.paragraphs[0].font.color.rgb = text_gray
            
            if caption:
                caption_box = slide.shapes.add_textbox(Inches(0.5), Inches(6.9), Inches(9), Inches(0.4))
                caption_frame = caption_box.text_frame
                caption_frame.text = caption
                caption_frame.paragraphs[0].font.size = Pt(12)
                caption_frame.paragraphs[0].font.color.rgb = text_gray
                caption_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
        
        return slide
    
    # ========== BUILD PRESENTATION ==========
    
    # Title
    add_title_slide("LakeWatch Bengaluru", "34 Years of Urban Lake Change Through Big Data & Satellite Imagery")
    
    # Overview
    add_content_slide("Project Overview", [
        "🎯 Objective: Monitor and analyze 181 lakes in Bengaluru over 34 years (1988-2021)",
        "", "📊 Scale: 136.8 million pixel-year records analyzed using big data processing",
        "", "🛰️ Data Source: JRC Global Surface Water yearly classification (30m resolution)",
        "", "💡 Key Innovation: Complete end-to-end pipeline from satellite data download to interactive web visualization",
        "", "🌍 Impact: Quantifies urban lake shrinkage, identifies at-risk water bodies, and provides evidence for conservation efforts"
    ])
    
    # Problem Statement
    add_content_slide("The Problem", [
        "🏙️ Rapid Urbanization: Bengaluru's urban area grew 1,028% from 1973-2017",
        "", "💧 Lake Crisis: 79% reduction in water bodies, 88% decline in vegetation",
        "", "⚠️ Consequences:",
        ("• 98% of surveyed lakes face illegal encroachment", 1),
        ("• 90% are sewage-fed, causing severe pollution", 1),
        ("• Frequent urban flooding since 2000", 1),
        ("• Falling water tables and urban heat island effects", 1),
        ("• Temperature rise from 33°C to 41°C (1992-2017)", 1),
        "", "❓ Challenge: Need systematic, data-driven monitoring across decades to understand trends and inform policy"
    ])
    
    # Architecture
    add_content_slide("System Architecture", [
        "📥 Layer 1: Data Acquisition",
        ("• Download 38 yearly satellite maps (JRC Global Surface Water)", 1),
        ("• Validate lake boundary files (181 lakes from ATREE-CSEI)", 1),
        "", "⚙️ Layer 2: Data Processing (PySpark)",
        ("• L0→L1: Clip tiles to study area, create lake raster", 1),
        ("• L1→L2: Build pixel-year table (136.8M rows, Parquet format)", 1),
        ("• L2→L3: Aggregate to lake-year time series", 1),
        ("• L3→L4: Compute trends, change points, statistics", 1),
        "", "📊 Layer 3: Analysis & Visualization",
        ("• Generate 17 insight graphs + 3 poster charts", 1),
        "", "🌐 Layer 4: Web Application",
        ("• FastAPI serves processed data", 1),
        ("• Vue.js frontend with interactive maps", 1)
    ])
    
    # Tech Stack
    add_content_slide("Technology Stack", [
        "🔥 Backend: Python 3.10+ | PySpark 3.5+ | FastAPI | NumPy | Pandas | GeoPandas",
        "", "🎨 Frontend: Vue 3.5 | TypeScript | MapLibre GL | GSAP | Vite 8",
        "", "📊 Analysis: PyMannKendall | SciPy | Matplotlib | Plotly",
        "", "🗺️ Geospatial: Rasterio | Shapely | PyOGRIO",
        "", "💾 Data: Parquet (PyArrow) | GeoJSON | 136.8M pixel-year records",
        "", "⚡ Why these choices?",
        ("• PySpark: Handle 136M records on a laptop", 1),
        ("• Vue 3: Lightweight (41KB), reactive, fast", 1),
        ("• MapLibre: Open-source, no API keys", 1),
        ("• FastAPI: Modern async, 3x faster than Flask", 1)
    ])
    
    # Methods
    add_content_slide("Statistical Methods", [
        "📈 Trend Detection:",
        ("• Theil-Sen slope: Robust to outliers", 1),
        ("• Mann-Kendall test: Non-parametric significance (p < 0.05)", 1),
        ("• Benjamini-Hochberg FDR: Controls false discovery rate", 1),
        "", "🔄 Change Point Analysis:",
        ("• Pettitt test: Identifies abrupt regime shifts", 1),
        "", "📊 Uncertainty Quantification:",
        ("• Moving-block bootstrap: 95% confidence intervals", 1),
        ("• Sensitivity analysis: 8 variants test robustness", 1),
        "", "🌧️ Climate Adjustment:",
        ("• Linear regression: Remove rainfall signal from trends", 1),
        ("• Regional proxy when weather data unavailable", 1)
    ])
    
    # Results Overview
    add_content_slide("Key Results - At a Glance", [
        "📊 Data Processed: 136,800,000 pixel-year records",
        "", "🏞️ Lakes Analyzed: 181 outlines → 173 usable → 115 trend-tested",
        "", "📉 Declining Lakes: 25 of 115 (22%) show significant long-term decline",
        "", "📈 Increasing Lakes: 22 of 115 (19%) show significant increase",
        "", "⚖️ No Clear Trend: 68 of 115 (59%) show no significant change",
        "", "🚨 Persistent Loss: 13 lakes lost >20 percentage points in ALL comparison windows",
        "", "💧 Region-Wide: Permanent water declined 28% (5.74 → 4.14 km²)",
        "", "🌊 Total Surface Water: Down 17% (37.94 → 31.36 km²)"
    ])
    
    # Graph 1: Winners and Losers (Poster)
    add_image_slide(
        "Winners and Losers",
        "P1_winners_and_losers.png",
        "",
        [
            "🔻 Steepest Decliners (≥10 ha):",
            ("• Doddanekundi: -1.69 pts/yr", 1),
            ("• Doddagubbi: -1.05 pts/yr", 1),
            ("• Rampura: -1.03 pts/yr", 1),
            "",
            "🔺 Steepest Gainers (≥10 ha):",
            ("• Ulsoor: +1.74 pts/yr", 1),
            ("• Lalbagh: +1.14 pts/yr", 1),
            ("• Madivala: +0.96 pts/yr", 1),
            "",
            "⚠️ Note: Causes are not statistically tested",
            "",
            "📊 This graph reproduces the Lake 2026 poster chart"
        ]
    )
    
    # Graph 2: Year by Year (Poster)
    add_image_slide(
        "Year-by-Year Trends - Poster Lakes",
        "P2_year_by_year.png",
        "Time series for the 6 featured lakes on the Lake 2026 poster"
    )
    
    # Graph 3: Before/After (Poster)
    add_image_slide(
        "Before & After - Poster Lakes",
        "P3_before_after_poster_lakes.png",
        "Early vs Late period comparison for Rampura, Doddanekundi, Doddagubbi, Madivala, Ulsoor, Lalbagh"
    )
    
    # Graph 4: Lake Barcode
    add_image_slide(
        "Lake Barcode Heatmap",
        "01_lake_barcode.png",
        "",
        [
            "🎨 Visual representation:",
            ("• Each row = one lake", 1),
            ("• Each column = one year", 1),
            ("• Color = water cover %", 1),
            "",
            "📊 Patterns visible:",
            ("• Persistent lakes (blue)", 1),
            ("• Declining lakes (blue→white)", 1),
            ("• Increasing lakes (white→blue)", 1),
            ("• Intermittent lakes (stripes)", 1),
            "",
            "💡 This chart shows all 115 tested lakes at once"
        ]
    )
    
    # Graph 5: Slope Chart
    add_image_slide(
        "Ranked Trends (Slope Chart)",
        "02_slope_chart.png",
        "",
        [
            "📈 What this shows:",
            ("• All 115 tested lakes ranked", 1),
            ("• Theil-Sen slope (pts/year)", 1),
            ("• Sorted from worst to best", 1),
            "",
            "🔍 Key insights:",
            ("• 13 persistent-loss lakes", 1),
            ("• 25 significant decliners", 1),
            ("• 22 significant gainers", 1),
            ("• 68 no clear trend", 1),
            "",
            "🎯 Top of chart = priority for conservation"
        ]
    )
    
    # Graph 6: Confidence Intervals
    add_image_slide(
        "Trends with Confidence Intervals",
        "03_ranked_trends_ci.png",
        "Theil-Sen slopes with 95% bootstrap confidence intervals"
    )
    
    # Graph 7: Lake Atlas
    add_image_slide(
        "Lake Atlas - All 181 Lakes",
        "04_lake_atlas.png",
        "Geographic layout showing every lake outline with trend direction color-coded"
    )
    
    # Graph 8: Trend Map
    add_image_slide(
        "Trend Map - Geographic Distribution",
        "05_trend_map.png",
        "Lakes color-coded by trend direction (decline, increase, no trend) on a map"
    )
    
    # Graph 9: Before/After Panels
    add_image_slide(
        "Before & After Panels - Multiple Lakes",
        "06_before_after_panels.png",
        "Side-by-side comparison of early vs late period water cover for key lakes"
    )
    
    # Graph 10: State Changes
    add_image_slide(
        "State Changes (Bar Chart)",
        "07_state_changes.png",
        "",
        [
            "📊 Shows transitions between:",
            ("• Permanent water", 1),
            ("• Seasonal water", 1),
            ("• No water", 1),
            "",
            "⏰ Comparison windows:",
            ("• Early: 1988-1997", 1),
            ("• Late: 2012-2021", 1),
            "",
            "📈 Bar heights = number of lakes in each category",
            "",
            "💡 Also available as interactive Sankey diagram (HTML)"
        ]
    )
    
    # Graph 11: Loss Ledger
    add_image_slide(
        "Loss Ledger by Valley, Custodian & Ward",
        "08_loss_ledger.png",
        "",
        [
            "🗺️ Breaks down net change:",
            ("• By valley (drainage basin)", 1),
            ("• By custodian (BBMP, etc.)", 1),
            ("• By ward (political unit)", 1),
            "",
            "📊 Shows in hectares:",
            ("• Total loss (red)", 1),
            ("• Total gain (blue)", 1),
            ("• Net change (bars)", 1),
            "",
            "🎯 Valley K shows largest loss: -22.6 ha"
        ]
    )
    
    # Graph 12: Rainfall vs Water
    add_image_slide(
        "Rainfall vs Water Cover",
        "09_rainfall_vs_water.png",
        "",
        [
            "🌧️ Climate adjustment:",
            ("• Regional rainfall proxy", 1),
            ("• Linear relationship fit", 1),
            ("• Trends re-tested after removing rainfall effect", 1),
            "",
            "✅ Result:",
            ("• 20 of 25 decliners remain significant", 1),
            ("• Most declines NOT explained by climate alone", 1),
            "",
            "💡 Human factors likely dominant"
        ]
    )
    
    # Graph 13: Change Points
    add_image_slide(
        "Change Point Timeline",
        "10_changepoints.png",
        "",
        [
            "📅 When did lakes change?",
            ("• 62 of 115 lakes show abrupt shifts", 1),
            ("• Most common: 2007 (8 lakes)", 1),
            "",
            "🛰️ Sensor events marked:",
            ("• Landsat 7 failure (2003): 9 lakes", 1),
            ("• Landsat 5 ends (2011): 10 lakes", 1),
            ("• Landsat 8 launch (2013): 6 lakes", 1),
            "",
            "⚠️ Steps near sensor events need validation"
        ]
    )
    
    # Graph 14: Uncertainty Ribbons
    add_image_slide(
        "Uncertainty Ribbons",
        "11_uncertainty_ribbons.png",
        "Example lakes showing trends with 95% bootstrap confidence bands"
    )
    
    # Graph 15: Lorenz Curve
    add_image_slide(
        "Concentration of Loss (Lorenz Curve)",
        "12_lorenz_loss.png",
        "",
        [
            "📊 Shows inequality:",
            ("• Top 10% of lakes = 74% of loss", 1),
            ("• Loss is highly concentrated", 1),
            "",
            "💡 Policy implication:",
            ("• Protect 11 key lakes → prevent 3/4 of further loss", 1),
            "",
            "🎯 Efficient targeting possible"
        ]
    )
    
    # Graph 16: Driver Associations
    add_image_slide(
        "Driver Associations",
        "13_driver_associations.png",
        "Statistical associations between lake characteristics and trend directions (exploratory analysis)"
    )
    
    # Graph 17: Data Quality
    add_image_slide(
        "Data Quality Report",
        "15_data_quality.png",
        "",
        [
            "✅ Quality metrics:",
            ("• 181 outlines total", 1),
            ("• 173 usable (8 never held water)", 1),
            ("• 115 trend-tested (≥20 usable years)", 1),
            "",
            "📅 Coverage:",
            ("• 1988-2021 (34 years)", 1),
            ("• 1984-1987 excluded (empty maps)", 1),
            "",
            "🔍 Validation:",
            ("• Golden check: all poster numbers match ✓", 1),
            ("• 22 unit tests pass ✓", 1)
        ]
    )
    
    # Graph 18: Sensitivity
    add_image_slide(
        "Sensitivity Matrix",
        "16_sensitivity_matrix.png",
        "",
        [
            "🔬 8 analysis variants:",
            ("1. Baseline", 1),
            ("2. Permanent water only", 1),
            ("3-4. Min 30/50 pixels", 1),
            ("5-6. Max 10%/30% missing", 1),
            ("7-8. Shrink/grow outlines", 1),
            "",
            "📊 Results range:",
            ("• Decliners: 15-26 lakes", 1),
            ("• Gainers: 9-24 lakes", 1),
            ("• Persistent loss: 2-14 lakes", 1),
            "",
            "✅ Core findings are robust"
        ]
    )
    
    # Graph 19: Region Water
    add_image_slide(
        "Region-Wide Surface Water",
        "17_region_water.png",
        "Total permanent and seasonal water across the entire study area, 1988-2021"
    )
    
    # Causes
    add_content_slide("Causes of Lake Shrinking", [
        "🏗️ Direct Encroachment:",
        ("• 98% of surveyed lakes face illegal buildings", 1),
        ("• 82% lost catchment area to urbanization", 1),
        ("• 38% ringed by informal settlements", 1),
        "", "💩 Pollution & Sewage:",
        ("• ~90% of lakes are sewage-fed with untreated wastewater", 1),
        ("• Economic loss: Rs 10,435/ha/day (polluted) vs Rs 20 (pristine)", 1),
        "", "🏙️ Urban Heat Island:",
        ("• Land surface temperature rose 33°C → 41°C (1992-2017)", 1),
        ("• Air temperature +0.23°C per decade since 1975", 1),
        "", "💧 Governance Failures:",
        ("• Poor inter-agency coordination", 1),
        ("• Lack of buffer zone enforcement", 1)
    ])
    
    # Limitations
    add_content_slide("Limitations & Caveats", [
        "🔍 Spatial Resolution: 30m pixels miss very small lakes (<1 ha)",
        "", "⏰ Temporal Resolution: Yearly snapshots miss within-year variations",
        "", "🌦️ Climate Confounding: Rainfall drives large year-to-year swings",
        "", "🛰️ Sensor Artifacts: JRC v1.4 may overestimate seasonal water (2016-2021)",
        "", "🔗 Causation vs Correlation: Trends are associations only",
        "", "✅ Mitigations:",
        ("• Climate adjustment for most lakes", 1),
        ("• Sensitivity analysis shows robustness", 1),
        ("• Change points cross-validated against sensor events", 1),
        ("• Causes cited from peer-reviewed literature", 1)
    ])
    
    # Web Platform
    add_content_slide("Interactive Web Platform", [
        "🗺️ Interactive Atlas:",
        ("• MapLibre GL map with satellite basemap", 1),
        ("• 181 lakes color-coded by trend direction", 1),
        ("• Click any lake for detailed time series", 1),
        "", "📊 Lake Ledger:",
        ("• Sortable table of all 115 tested lakes", 1),
        ("• Filter by trend direction, valley, custodian", 1),
        "", "📈 Insights Dashboard:",
        ("• 17 interactive charts", 1),
        ("• Responsive design for mobile and desktop", 1),
        "", "ℹ️ Causes & Context:",
        ("• Literature-backed explanations", 1),
        ("• Educational content for public awareness", 1)
    ])
    
    # Deployment
    add_content_slide("Deployment & Access", [
        "🌐 Live Website: https://lakewatch-bengaluru.embarko.app",
        "", "🔌 API: https://lakewatch-bengaluru-api.embarko.app",
        ("• GET /lakes - All lakes with metadata", 1),
        ("• GET /lakes/{id}/timeseries - Water cover over time", 1),
        ("• GET /insights - Computed statistics", 1),
        ("• Full API docs at /docs", 1),
        "", "💻 Source Code:",
        ("• Python backend + Vue.js frontend", 1),
        ("• Fully documented, reproducible pipeline", 1),
        ("• Runs on a standard laptop in ~20 minutes", 1),
        "", "📦 Docker: Containerized deployment for easy scaling"
    ])
    
    # Policy Recommendations
    add_content_slide("Policy Recommendations", [
        "🛡️ Immediate Protection (Priority: 13 persistent-loss lakes):",
        ("• Strictly enforce 30m buffer zones", 1),
        ("• Remove illegal encroachments within 90 days", 1),
        "", "💧 Water Quality:",
        ("• Mandatory sewage treatment before lake discharge", 1),
        ("• Prosecute industries dumping untreated effluent", 1),
        "", "🏛️ Governance:",
        ("• Single custodian per lake (clear accountability)", 1),
        ("• Real-time satellite monitoring dashboard", 1),
        ("• Annual public reporting of lake health metrics", 1),
        "", "🌳 Restoration:",
        ("• Restore natural drainage connections", 1),
        ("• Native vegetation planting in catchment areas", 1),
        ("• Community stewardship programs", 1)
    ])
    
    # Future Work
    add_content_slide("Future Enhancements", [
        "🛰️ Near-Real-Time Monitoring: Sentinel-2 live feed integration (prototyped)",
        "", "🌡️ Climate Data Integration: High-quality rainfall station data (IMD, CHIRPS, ERA5)",
        "", "🤖 Machine Learning:",
        ("• Predict future trends with time series models", 1),
        ("• Classify lakes by dominant driver", 1),
        ("• Anomaly detection for rapid change alerts", 1),
        "", "🗺️ Expanded Coverage: Other Indian cities (Chennai, Hyderabad, Mumbai)",
        "", "📱 Mobile App:",
        ("• Citizen reporting of lake conditions", 1),
        ("• Push notifications for lakes in user's neighborhood", 1)
    ])
    
    # References
    add_content_slide("References", [
        "[1] Pekel J-F et al. (2016). High-resolution mapping of global surface water. Nature 540:418-422.",
        "", "[2] ATREE-CSEI Bengaluru lakes map via OpenCity (CC BY).",
        "", "[3] Ramachandra TV et al. (2015). Wetlands: Treasure of Bangalore. ENVIS Technical Report 101, IISc.",
        "", "[4] Ramachandra TV et al. (2019). Micro level analyses of environmentally disastrous urbanization. Env. Monitoring and Assessment 191.",
        "", "[5] Murali J, Pradhan A (2025). Urban heat island in Bengaluru. E3S Web Conf 648:02019.",
        "", "[6] Apache Spark, FastAPI, Vue.js, MapLibre, and Python scientific stack"
    ])
    
    # Conclusion
    add_content_slide("Conclusion", [
        "✅ What We Built:",
        ("• End-to-end big data pipeline for 34 years of satellite data", 1),
        ("• Interactive web platform for exploring 181 Bengaluru lakes", 1),
        "", "🎯 Key Findings:",
        ("• 25 lakes declining, 22 increasing, 68 stable", 1),
        ("• 13 lakes in persistent crisis (priority targets)", 1),
        ("• Most declines NOT explained by climate alone", 1),
        ("• Loss is concentrated: top 10% of lakes = 74% of lost area", 1),
        "", "💡 Impact:",
        ("• Evidence-based conservation priorities identified", 1),
        ("• Transparent, reproducible methodology", 1),
        ("• Public access empowers citizens and policymakers", 1),
        "", "🚀 The lakes can be saved - but action must be immediate and sustained."
    ])
    
    # Thank You
    add_title_slide("Thank You", "Questions & Discussion")
    
    # Save
    output_path = "LakeWatch_Bengaluru_Complete.pptx"
    prs.save(output_path)
    print(f"\n✅ Enhanced presentation created: {output_path}")
    print(f"📊 Total slides: {len(prs.slides)}")
    print(f"📁 Includes graphs from: {figures_path}")
    print(f"\n📍 Location: {os.path.abspath(output_path)}")
    return output_path

if __name__ == "__main__":
    create_presentation_with_images()
