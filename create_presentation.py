"""
LakeWatch Bengaluru - Comprehensive PowerPoint Presentation Generator
Creates an end-to-end presentation with overview, tech stack, architecture, results, and analysis
"""

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.dml.color import RGBColor
import os

def create_presentation():
    prs = Presentation()
    prs.slide_width = Inches(10)
    prs.slide_height = Inches(7.5)
    
    # Define colors
    dark_blue = RGBColor(31, 78, 121)
    light_blue = RGBColor(68, 114, 196)
    accent_orange = RGBColor(237, 125, 49)
    text_gray = RGBColor(89, 89, 89)
    
    def add_title_slide(title, subtitle=""):
        slide = prs.slides.add_slide(prs.slide_layouts[6])  # Blank
        
        # Background
        background = slide.shapes.add_shape(1, 0, 0, prs.slide_width, prs.slide_height)
        background.fill.solid()
        background.fill.fore_color.rgb = dark_blue
        background.line.color.rgb = dark_blue
        
        # Title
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
    
    def add_content_slide(title, content_items, layout_type="bullet"):
        slide = prs.slides.add_slide(prs.slide_layouts[6])  # Blank
        
        # Title
        title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.3), Inches(9), Inches(0.8))
        title_frame = title_box.text_frame
        title_frame.text = title
        title_frame.paragraphs[0].font.size = Pt(36)
        title_frame.paragraphs[0].font.bold = True
        title_frame.paragraphs[0].font.color.rgb = dark_blue
        
        # Content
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
    
    def add_two_column_slide(title, left_content, right_content):
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        
        # Title
        title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.3), Inches(9), Inches(0.8))
        title_frame = title_box.text_frame
        title_frame.text = title
        title_frame.paragraphs[0].font.size = Pt(36)
        title_frame.paragraphs[0].font.bold = True
        title_frame.paragraphs[0].font.color.rgb = dark_blue
        
        # Left column
        left_box = slide.shapes.add_textbox(Inches(0.5), Inches(1.3), Inches(4.5), Inches(5.7))
        left_frame = left_box.text_frame
        left_frame.word_wrap = True
        for i, item in enumerate(left_content):
            if i > 0:
                p = left_frame.add_paragraph()
            else:
                p = left_frame.paragraphs[0]
            p.text = item
            p.font.size = Pt(16)
            p.font.color.rgb = text_gray
            p.space_after = Pt(8)
        
        # Right column
        right_box = slide.shapes.add_textbox(Inches(5.2), Inches(1.3), Inches(4.5), Inches(5.7))
        right_frame = right_box.text_frame
        right_frame.word_wrap = True
        for i, item in enumerate(right_content):
            if i > 0:
                p = right_frame.add_paragraph()
            else:
                p = right_frame.paragraphs[0]
            p.text = item
            p.font.size = Pt(16)
            p.font.color.rgb = text_gray
            p.space_after = Pt(8)
        
        return slide
    
    def add_image_slide(title, image_path, caption=""):
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        
        # Title
        title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.3), Inches(9), Inches(0.6))
        title_frame = title_box.text_frame
        title_frame.text = title
        title_frame.paragraphs[0].font.size = Pt(32)
        title_frame.paragraphs[0].font.bold = True
        title_frame.paragraphs[0].font.color.rgb = dark_blue
        
        # Image
        if os.path.exists(image_path):
            try:
                slide.shapes.add_picture(image_path, Inches(1), Inches(1.2), width=Inches(8))
            except:
                # If image doesn't fit, add placeholder text
                img_box = slide.shapes.add_textbox(Inches(2), Inches(3), Inches(6), Inches(1))
                img_frame = img_box.text_frame
                img_frame.text = f"[Image: {os.path.basename(image_path)}]"
                img_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
                img_frame.paragraphs[0].font.size = Pt(16)
                img_frame.paragraphs[0].font.color.rgb = text_gray
        
        # Caption
        if caption:
            caption_box = slide.shapes.add_textbox(Inches(0.5), Inches(6.8), Inches(9), Inches(0.5))
            caption_frame = caption_box.text_frame
            caption_frame.text = caption
            caption_frame.paragraphs[0].font.size = Pt(14)
            caption_frame.paragraphs[0].font.color.rgb = text_gray
            caption_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
        
        return slide
    
    # ========== SLIDES ==========
    
    # Slide 1: Title
    add_title_slide(
        "LakeWatch Bengaluru",
        "34 Years of Urban Lake Change Through Big Data & Satellite Imagery"
    )
    
    # Slide 2: Overview
    add_content_slide(
        "Project Overview",
        [
            "🎯 Objective: Monitor and analyze 181 lakes in Bengaluru over 34 years (1988-2021)",
            "",
            "📊 Scale: 136.8 million pixel-year records analyzed using big data processing",
            "",
            "🛰️ Data Source: JRC Global Surface Water yearly classification (30m resolution)",
            "",
            "💡 Key Innovation: Complete end-to-end pipeline from satellite data download to interactive web visualization",
            "",
            "🌍 Impact: Quantifies urban lake shrinkage, identifies at-risk water bodies, and provides evidence for conservation efforts"
        ]
    )
    
    # Slide 3: Problem Statement
    add_content_slide(
        "The Problem",
        [
            "🏙️ Rapid Urbanization: Bengaluru's urban area grew 1,028% from 1973-2017",
            "",
            "💧 Lake Crisis: 79% reduction in water bodies, 88% decline in vegetation",
            "",
            "⚠️ Consequences:",
            ("• 98% of surveyed lakes face illegal encroachment", 1),
            ("• 90% are sewage-fed, causing severe pollution", 1),
            ("• Frequent urban flooding since 2000", 1),
            ("• Falling water tables and urban heat island effects", 1),
            ("• Temperature rise from 33°C to 41°C (1992-2017)", 1),
            "",
            "❓ Challenge: Need systematic, data-driven monitoring across decades to understand trends and inform policy"
        ]
    )
    
    # Slide 4: Tech Stack - Backend
    add_two_column_slide(
        "Technology Stack - Backend",
        [
            "🐍 Core Language:",
            "• Python 3.10-3.12",
            "",
            "⚡ Big Data Processing:",
            "• Apache PySpark 3.5+",
            "• PyArrow for Parquet I/O",
            "• 136.8M records processed",
            "",
            "📊 Data Analysis:",
            "• NumPy & Pandas",
            "• SciPy for statistics",
            "• PyMannKendall (trend testing)",
            "",
            "🗺️ Geospatial:",
            "• GeoPandas & Shapely",
            "• Rasterio (satellite imagery)",
            "• PyOGRIO (vector data)"
        ],
        [
            "📈 Visualization:",
            "• Matplotlib",
            "• Plotly (interactive charts)",
            "",
            "🌐 API & Server:",
            "• FastAPI (REST API)",
            "• Uvicorn (ASGI server)",
            "• Pydantic for validation",
            "",
            "🔧 Additional Tools:",
            "• Typer (CLI interface)",
            "• PyYAML (configuration)",
            "• Requests (data download)",
            "",
            "☁️ Optional:",
            "• pystac-client (Sentinel-2)",
            "• scikit-learn (ML features)",
            "• DuckDB (benchmarking)"
        ]
    )
    
    # Slide 5: Tech Stack - Frontend
    add_content_slide(
        "Technology Stack - Frontend",
        [
            "⚡ Framework: Vue 3.5 (Composition API)",
            "",
            "🗺️ Mapping: MapLibre GL 6.18 (open-source map rendering)",
            "",
            "🎨 Styling & Animation:",
            ("• Custom CSS with modern design", 1),
            ("• GSAP 3.15 for smooth animations", 1),
            ("• Lenis 1.3 for smooth scrolling", 1),
            "",
            "📦 Build Tools:",
            ("• Vite 8.3 (lightning-fast builds)", 1),
            ("• TypeScript 6.0 (type safety)", 1),
            ("• Vue Router 5.5 (navigation)", 1),
            "",
            "🎯 Deployment: Static site hosting with API proxy"
        ]
    )
    
    # Slide 6: System Architecture
    add_content_slide(
        "System Architecture",
        [
            "📥 Layer 1: Data Acquisition",
            ("• Download 38 yearly satellite maps (JRC Global Surface Water)", 1),
            ("• Validate lake boundary files (181 lakes from ATREE-CSEI)", 1),
            ("• Optional: Rainfall data for climate adjustment", 1),
            "",
            "⚙️ Layer 2: Data Processing (PySpark)",
            ("• L0→L1: Clip tiles to study area, create lake raster", 1),
            ("• L1→L2: Build pixel-year table (136.8M rows, Parquet format)", 1),
            ("• L2→L3: Aggregate to lake-year time series", 1),
            ("• L3→L4: Compute trends, change points, statistics", 1),
            "",
            "📊 Layer 3: Analysis & Visualization",
            ("• Generate 17 insight graphs + 3 poster charts", 1),
            ("• Export GeoJSON and time series for API", 1),
            "",
            "🌐 Layer 4: Web Application",
            ("• FastAPI serves processed data", 1),
            ("• Vue.js frontend with interactive maps and charts", 1)
        ]
    )
    
    # Slide 7: Why These Technologies?
    add_content_slide(
        "Technology Choices - Rationale",
        [
            "🚀 PySpark: Essential for handling 136.8M pixel-year records efficiently on a laptop (4-8GB RAM)",
            "",
            "📦 Parquet Format: Columnar storage reduces file size by 80%, enables fast queries",
            "",
            "🌐 FastAPI: Modern async framework, auto-generated API docs, 3x faster than Flask",
            "",
            "⚡ Vue 3: Lightweight (41KB), reactive, excellent TypeScript support, faster than React",
            "",
            "🗺️ MapLibre: Open-source, no API keys required, Mapbox-compatible, smooth rendering",
            "",
            "🎨 Matplotlib + Plotly: Static exports for reports + interactive web charts",
            "",
            "✅ Python Ecosystem: Rich geospatial libraries (GeoPandas, Rasterio) mature and well-documented"
        ]
    )
    
    # Slide 8: Data Pipeline Flow
    add_content_slide(
        "Data Pipeline - Step by Step",
        [
            "1️⃣ DOWNLOAD (5-10 min): Fetch 38 yearly maps (~700MB) from JRC server",
            "",
            "2️⃣ VALIDATE (30 sec): Check data quality, map completeness",
            "",
            "3️⃣ PREPARE (3-5 min): Create lake raster + 136.8M row pixel-year table",
            "",
            "4️⃣ AGGREGATE (2-4 min): PySpark computes water cover per lake per year",
            "",
            "5️⃣ TRENDS (1-2 min): Theil-Sen slopes, Mann-Kendall tests, change point detection",
            "",
            "6️⃣ EXPORT (30 sec): Generate API-ready GeoJSON, time series JSON",
            "",
            "7️⃣ FIGURES (2-3 min): Create 20 publication-quality charts",
            "",
            "8️⃣ SERVE: Start FastAPI + Vue.js for interactive exploration",
            "",
            "⏱️ Total Runtime: ~15-20 minutes on a standard laptop"
        ]
    )
    
    # Slide 9: Key Algorithms & Methods
    add_content_slide(
        "Statistical Methods & Algorithms",
        [
            "📈 Trend Detection:",
            ("• Theil-Sen slope: Robust to outliers (median of all pairwise slopes)", 1),
            ("• Mann-Kendall test: Non-parametric significance testing (p < 0.05)", 1),
            ("• Benjamini-Hochberg FDR: Controls false discovery rate across 115 tests", 1),
            "",
            "🔄 Change Point Analysis:",
            ("• Pettitt test: Identifies abrupt regime shifts in time series", 1),
            "",
            "📊 Uncertainty Quantification:",
            ("• Moving-block bootstrap: 95% confidence intervals", 1),
            ("• Sensitivity analysis: 8 variants test robustness to parameters", 1),
            "",
            "🌧️ Climate Adjustment:",
            ("• Linear regression: Remove rainfall signal from trends", 1),
            ("• Regional proxy: Mean of other lakes when rainfall data unavailable", 1)
        ]
    )
    
    # Slide 10: Results Overview
    add_content_slide(
        "Key Results - At a Glance",
        [
            "📊 Data Processed: 136,800,000 pixel-year records",
            "",
            "🏞️ Lakes Analyzed: 181 outlines → 173 usable → 115 trend-tested",
            "",
            "📉 Declining Lakes: 25 of 115 (22%) show significant long-term decline",
            "",
            "📈 Increasing Lakes: 22 of 115 (19%) show significant increase",
            "",
            "⚖️ No Clear Trend: 68 of 115 (59%) show no significant change",
            "",
            "🚨 Persistent Loss: 13 lakes lost >20 percentage points in ALL comparison windows",
            "",
            "💧 Region-Wide: Permanent water declined 28% (5.74 → 4.14 km²)",
            "",
            "🌊 Total Surface Water: Down 17% (37.94 → 31.36 km²) from 1988-1997 to 2012-2021"
        ]
    )
    
    # Slide 11: Winners and Losers
    add_content_slide(
        "Winners and Losers",
        [
            "🔻 Steepest Decliners (lakes ≥10 ha):",
            ("• Doddanekundi Lake (41 ha): -1.69 percentage points/year", 1),
            ("• Doddagubbi Lake (28 ha): -1.05 pts/yr", 1),
            ("• Rampura Lake (64 ha): -1.03 pts/yr", 1),
            "",
            "🔺 Steepest Gainers (lakes ≥10 ha):",
            ("• Ulsoor Lake (40 ha): +1.74 pts/yr", 1),
            ("• Lalbagh Lake (14 ha): +1.14 pts/yr", 1),
            ("• Madivala Lake (90 ha): +0.96 pts/yr", 1),
            "",
            "⚠️ Note: Causes are not statistically tested - these are associations, not causation",
            "",
            "📊 See: P1_winners_and_losers.png, 02_slope_chart.png"
        ]
    )
    
    # Slide 12: Persistent Loss Lakes
    add_content_slide(
        "Persistent Loss - The Most At-Risk",
        [
            "🚨 13 lakes lost >20 percentage points in ALL 3 comparison windows:",
            "",
            "1. Rampura Lake (64 ha): 32% → 10% water cover",
            "2. Doddanekundi Lake (41 ha): 63% → 24% water cover",
            "3. Dodda Bommasandra Lake (38 ha): Severe decline",
            "4. Doddagubbi Lake (28 ha): 54% → 23% water cover",
            "5. Abbigere Lake (13 ha)",
            "6. Chikkabegur Lake (10 ha)",
            "7. Muppatu Kavalu Hosa Lake (5 ha)",
            "8. Panattur Lake (5 ha)",
            "... and 5 more",
            "",
            "📉 These lakes show consistent decline regardless of analysis window",
            "",
            "🎯 Priority targets for immediate conservation intervention"
        ]
    )
    
    # Slide 13: Climate vs Human Factors
    add_content_slide(
        "Climate-Adjusted Trends",
        [
            "🌧️ Question: Are declines just due to changing rainfall patterns?",
            "",
            "🔬 Method: Remove linear effect of regional rainfall proxy, re-test trends",
            "",
            "✅ Result: 20 of 25 significant decliners REMAIN significant after climate adjustment",
            "",
            "💡 Interpretation:",
            ("• Most lake declines are NOT explained by rainfall changes alone", 1),
            ("• Human factors (encroachment, pollution, urban development) likely dominant", 1),
            ("• 5 lakes might be declining primarily due to drought cycles", 1),
            "",
            "⚖️ Net Change Sensitivity:",
            ("• 1988-1997 vs 2012-2021: +108 ha (net gain)", 1),
            ("• 1988-2000 vs 2010-2021: +10 ha (nearly neutral)", 1),
            ("• 1992-2001 vs 2015-2021: -116 ha (net loss)", 1),
            "",
            "⚠️ Total change flips sign with window choice due to rainfall swings"
        ]
    )
    
    # Slide 14: Change Point Analysis
    add_content_slide(
        "When Did Lakes Change?",
        [
            "📊 Change Point Detection (Pettitt Test):",
            "",
            "🔍 62 of 115 lakes show a significant abrupt shift in water cover",
            "",
            "📅 Most Common Change Years:",
            ("• 2007: 8 lakes experienced step change", 1),
            ("• 1998: 6 lakes", 1),
            ("• 2000: 6 lakes", 1),
            "",
            "🛰️ Satellite Sensor Events:",
            ("• Landsat 7 scan-line failure (2003): 9 lakes changed", 1),
            ("• Landsat 5 ends imaging (2011): 10 lakes changed", 1),
            ("• Landsat 8 launch (2013): 6 lakes changed", 1),
            ("• Landsat 9 launch (2021): 0 lakes (too recent)", 1),
            "",
            "⚠️ Steps near sensor events require careful validation against high-res imagery",
            "",
            "📈 See: 10_changepoints.png"
        ]
    )
    
    # Slide 15: Loss Distribution
    add_content_slide(
        "Is Water Loss Concentrated?",
        [
            "📊 Lorenz Curve Analysis:",
            "",
            "🎯 Top 10% of lakes (11 lakes) account for 74% of all lost water area",
            "",
            "💡 This means:",
            ("• Loss is highly concentrated, not evenly distributed", 1),
            ("• A small number of large, severely impacted lakes dominate the signal", 1),
            ("• Targeted conservation of these 11 lakes could prevent 3/4 of further loss", 1),
            "",
            "🏆 Largest Losses (hectares, first window):",
            ("• Doddanekundi: -16.1 ha", 1),
            ("• Rampura: -14.0 ha", 1),
            ("• Dodda Bommasandra: -11.3 ha", 1),
            "",
            "📈 See: 12_lorenz_loss.png, 08_loss_ledger.png"
        ]
    )
    
    # Slide 16: Geographic Distribution
    add_content_slide(
        "Loss by Valley, Custodian & Ward",
        [
            "🗺️ Loss Ledger Analysis:",
            "",
            "🌊 By Valley:",
            ("• Valley K: -22.6 ha loss (29 lakes, 9 significant decliners)", 1),
            ("• Other valleys show mixed gains and losses", 1),
            "",
            "🏛️ By Custodian:",
            ("• EN: -1.1 ha (1 lake, 0 significant decliners)", 1),
            ("• BBMP: Majority of lakes under municipal jurisdiction", 1),
            ("• Mixed performance across custodians", 1),
            "",
            "🏘️ By Ward:",
            ("• Ward-level analysis shows localized hotspots", 1),
            ("• Urban core vs periphery differences", 1),
            "",
            "📊 See: 08_loss_ledger.png, 05_trend_map.png",
            "",
            "💡 Geographic clustering suggests common local drivers"
        ]
    )
    
    # Slide 17: Causes of Lake Shrinking
    add_content_slide(
        "Causes of Lake Shrinking",
        [
            "🏗️ Direct Encroachment:",
            ("• 98% of surveyed lakes face illegal buildings and construction", 1),
            ("• 82% lost catchment area to urbanization", 1),
            ("• 38% ringed by informal settlements (slums)", 1),
            "",
            "💩 Pollution & Sewage:",
            ("• ~90% of lakes are sewage-fed with untreated wastewater", 1),
            ("• Severe eutrophication kills aquatic ecosystems", 1),
            ("• Economic loss: Rs 10,435/ha/day (polluted) vs Rs 20 (pristine)", 1),
            "",
            "🏙️ Urban Heat Island:",
            ("• Land surface temperature rose 33°C → 41°C (1992-2017)", 1),
            ("• Air temperature +0.23°C per decade since 1975", 1),
            ("• Loss of vegetation (88% decline) exacerbates heating", 1),
            "",
            "💧 Governance Failures:",
            ("• Poor coordination between agencies", 1),
            ("• Lack of buffer zone enforcement (30m required)", 1),
            ("• Inadequate monitoring and enforcement", 1)
        ]
    )
    
    # Slide 18: Why Are Lakes Shrinking?
    add_content_slide(
        "Why Are Lakes Shrinking? (Scientific Evidence)",
        [
            "📚 Research Findings (Ramachandra et al., ENVIS 2015):",
            "",
            "1️⃣ Urban Sprawl: Bengaluru's urban area grew 1,028% (1973-2017)",
            "",
            "2️⃣ Hydrological Disruption:",
            ("• Removal of wetlands linked to falling water tables", 1),
            ("• Loss of natural drainage networks", 1),
            ("• Increased impervious surfaces (concrete, asphalt)", 1),
            "",
            "3️⃣ Flood-Drought Cycle:",
            ("• Frequent urban flooding since 2000 despite water scarcity", 1),
            ("• Loss of lakes eliminates natural water storage capacity", 1),
            "",
            "4️⃣ Economic Drivers:",
            ("• High land values incentivize illegal conversion", 1),
            ("• Short-term profit over long-term sustainability", 1),
            "",
            "📖 Sources: Ramachandra TV et al. (2015, 2019), Murali & Pradhan (2025)"
        ]
    )
    
    # Slide 19: Interactive Web Platform
    add_content_slide(
        "Web Application Features",
        [
            "🗺️ Interactive Atlas:",
            ("• MapLibre GL map with satellite basemap", 1),
            ("• 181 lakes color-coded by trend direction", 1),
            ("• Click any lake for detailed time series and statistics", 1),
            "",
            "📊 Lake Ledger:",
            ("• Sortable table of all 115 tested lakes", 1),
            ("• Columns: name, area, slope, significance, change points", 1),
            ("• Filter by trend direction, valley, custodian", 1),
            "",
            "📈 Insights Dashboard:",
            ("• 17 interactive charts (some using Plotly)", 1),
            ("• Downloadable as PNG for reports", 1),
            ("• Responsive design for mobile and desktop", 1),
            "",
            "ℹ️ Causes & Context:",
            ("• Literature-backed explanations of lake decline drivers", 1),
            ("• Educational content for public awareness", 1)
        ]
    )
    
    # Slide 20: Validation & Quality
    add_content_slide(
        "Data Quality & Validation",
        [
            "✅ Quality Gates:",
            ("• Only years with >80% classified pixels city-wide are used", 1),
            ("• Lakes must have ≥20 usable years for trend testing", 1),
            ("• Maximum 20% missing data per lake per year", 1),
            ("• Peak water cover ≥5% required for testing", 1),
            "",
            "🧪 Validation Methods:",
            ("• Golden check: Compare with poster's known answers (all match ✓)", 1),
            ("• 22 automated unit tests (all pass ✓)", 1),
            ("• Synthetic data with known trends validates pipeline end-to-end", 1),
            ("• Cross-check: NumPy aggregator vs PySpark (identical results)", 1),
            "",
            "🔍 Independent Verification:",
            ("• Optional validation against high-resolution satellite imagery", 1),
            ("• Change point dates can be verified visually on Google Earth Engine", 1),
            "",
            "📊 See: 15_data_quality.png"
        ]
    )
    
    # Slide 21: Robustness & Sensitivity
    add_content_slide(
        "Sensitivity Analysis",
        [
            "🔬 8 Analysis Variants Tested:",
            "",
            "1. Baseline (default parameters)",
            "2. Permanent water only (exclude seasonal)",
            "3. Minimum 30 pixels per lake",
            "4. Minimum 50 pixels per lake",
            "5. Allow up to 10% missing data",
            "6. Allow up to 30% missing data",
            "7. Shrink lake outlines by 1 pixel",
            "8. Grow lake outlines by 1 pixel",
            "",
            "📊 Results Range Across Variants:",
            ("• Significant decliners: 15 to 26 lakes", 1),
            ("• Significant gainers: 9 to 24 lakes", 1),
            ("• Persistent-loss lakes: 2 to 14 lakes", 1),
            "",
            "✅ Conclusion: Core findings are robust to reasonable parameter choices",
            "",
            "📈 See: 16_sensitivity_matrix.png"
        ]
    )
    
    # Slide 22: Limitations
    add_content_slide(
        "Limitations & Caveats",
        [
            "🔍 Spatial Resolution:",
            ("• 30m pixels miss very small lakes (<1 ha)", 1),
            ("• Headline charts use lakes ≥2 ha for reliability", 1),
            "",
            "⏰ Temporal Resolution:",
            ("• Yearly snapshots miss seasonal variations within a year", 1),
            ("• Change points have ±1 year uncertainty", 1),
            "",
            "🌦️ Climate Confounding:",
            ("• Rainfall drives large year-to-year swings", 1),
            ("• Single-year comparisons can be misleading", 1),
            ("• Climate adjustment uses a proxy (not weather station data)", 1),
            "",
            "🛰️ Sensor Artifacts:",
            ("• JRC v1.4 may overestimate seasonal water (2016-2021)", 1),
            ("• Landsat sensor changes can introduce step artifacts", 1),
            "",
            "🔗 Causation vs Correlation:",
            ("• Trends are associations only - causes are cited from literature", 1),
            ("• No field validation or water quality measurements", 1)
        ]
    )
    
    # Slide 23: Future Work
    add_content_slide(
        "Future Enhancements",
        [
            "🛰️ Near-Real-Time Monitoring:",
            ("• Sentinel-2 live feed integration (already prototyped)", 1),
            ("• Monthly updates instead of yearly", 1),
            "",
            "🌡️ Climate Data Integration:",
            ("• High-quality rainfall station data (IMD, CHIRPS, ERA5)", 1),
            ("• Temperature and humidity time series", 1),
            "",
            "🤖 Machine Learning:",
            ("• Predict future trends with time series models", 1),
            ("• Classify lakes by dominant driver (pollution, encroachment, climate)", 1),
            ("• Anomaly detection for rapid change alerts", 1),
            "",
            "🗺️ Expanded Coverage:",
            ("• Other Indian cities (Chennai, Hyderabad, Mumbai)", 1),
            ("• National-scale analysis", 1),
            "",
            "📱 Mobile App:",
            ("• Citizen reporting of lake conditions", 1),
            ("• Push notifications for lakes in user's neighborhood", 1)
        ]
    )
    
    # Slide 24: Policy Recommendations
    add_content_slide(
        "Policy Recommendations",
        [
            "🛡️ Immediate Protection (Priority 13 persistent-loss lakes):",
            ("• Strictly enforce 30m buffer zones", 1),
            ("• Remove illegal encroachments within 90 days", 1),
            ("• Deploy continuous monitoring cameras", 1),
            "",
            "💧 Water Quality:",
            ("• Mandatory sewage treatment before lake discharge", 1),
            ("• Prosecute industries dumping untreated effluent", 1),
            ("• Citizen water quality testing programs", 1),
            "",
            "🏛️ Governance:",
            ("• Single custodian per lake (clear accountability)", 1),
            ("• Real-time satellite monitoring dashboard for officials", 1),
            ("• Annual public reporting of lake health metrics", 1),
            "",
            "🌳 Restoration:",
            ("• Restore natural drainage connections between lakes", 1),
            ("• Native vegetation planting in catchment areas", 1),
            ("• Community stewardship programs", 1)
        ]
    )
    
    # Slide 25: Deployment
    add_content_slide(
        "Deployment & Access",
        [
            "🌐 Live Website:",
            ("• https://lakewatch-bengaluru.embarko.app", 1),
            ("• Interactive maps, charts, and data exploration", 1),
            ("• Mobile-responsive design", 1),
            "",
            "🔌 API Endpoints:",
            ("• https://lakewatch-bengaluru-api.embarko.app", 1),
            ("• GET /lakes - All lakes with metadata", 1),
            ("• GET /lakes/{id}/timeseries - Water cover over time", 1),
            ("• GET /insights - Computed statistics", 1),
            ("• Full API docs at /docs", 1),
            "",
            "💻 Source Code:",
            ("• Python backend + Vue.js frontend", 1),
            ("• Fully documented, reproducible pipeline", 1),
            ("• Runs on a standard laptop in ~20 minutes", 1),
            "",
            "📦 Docker:",
            ("• Containerized deployment for easy scaling", 1),
            ("• Works on Windows, Mac, Linux", 1)
        ]
    )
    
    # Slide 26: References - Part 1
    add_content_slide(
        "References (1/2)",
        [
            "📚 Primary Data Sources:",
            "",
            "[1] Pekel J-F, Cottam A, Gorelick N, Belward AS (2016). High-resolution mapping of global surface water and its long-term changes. Nature 540:418-422.",
            "",
            "[2] ATREE-CSEI Bengaluru lakes map via OpenCity (CC BY).",
            "",
            "📖 Literature - Lake Decline Drivers:",
            "",
            "[3] Ramachandra TV, Asulabha KS, Sincy V, Bhat S, Aithal BH (2015). Wetlands: Treasure of Bangalore (abused, polluted, encroached and vanishing). ENVIS Technical Report 101, IISc.",
            "",
            "[4] Ramachandra TV, Sellers J, Bharath HA, Setturu B (2019). Micro level analyses of environmentally disastrous urbanization in Bangalore. Environmental Monitoring and Assessment 191."
        ]
    )
    
    # Slide 27: References - Part 2
    add_content_slide(
        "References (2/2)",
        [
            "📖 Literature - Climate & Urban Heat:",
            "",
            "[5] Murali J, Pradhan A (2025). Urban heat island in Bengaluru: built-up growth and temperature trends. E3S Web of Conferences 648:02019.",
            "",
            "🛠️ Software & Libraries:",
            "",
            "[6] Apache Spark: Zaharia M et al. (2016). Apache Spark: A unified engine for big data processing. CACM 59(11):56-65.",
            "",
            "[7] FastAPI: https://fastapi.tiangolo.com",
            "",
            "[8] Vue.js: https://vuejs.org",
            "",
            "[9] MapLibre: https://maplibre.org",
            "",
            "📊 Statistical Methods:",
            "",
            "[10] Mann-Kendall trend test, Theil-Sen slope estimator, Pettitt change point test - standard non-parametric methods"
        ]
    )
    
    # Slide 28: Acknowledgments
    add_content_slide(
        "Acknowledgments",
        [
            "🙏 Data Providers:",
            ("• JRC (Joint Research Centre) - Global Surface Water dataset", 1),
            ("• ATREE-CSEI - Lake boundary mapping", 1),
            ("• OpenCity - Open data portal", 1),
            "",
            "🏛️ Research Inspiration:",
            ("• Prof. T.V. Ramachandra (IISc) - Foundational wetland research", 1),
            ("• Lake 2026 Poster Team - Original analysis", 1),
            "",
            "💻 Open Source Community:",
            ("• Apache Spark, Python scientific stack", 1),
            ("• Vue.js, MapLibre, and all library contributors", 1),
            "",
            "🌍 Conservation Organizations:",
            ("• Working to protect Bengaluru's lakes", 1),
            "",
            "👥 Citizens & Activists:",
            ("• For raising awareness and demanding accountability", 1)
        ]
    )
    
    # Slide 29: Conclusion
    add_content_slide(
        "Conclusion",
        [
            "✅ What We Built:",
            ("• End-to-end big data pipeline for 34 years of satellite data", 1),
            ("• Interactive web platform for exploring 181 Bengaluru lakes", 1),
            ("• Rigorous statistical analysis with uncertainty quantification", 1),
            "",
            "🎯 Key Findings:",
            ("• 25 lakes declining, 22 increasing, 68 stable", 1),
            ("• 13 lakes in persistent crisis (priority targets)", 1),
            ("• Most declines are NOT explained by climate alone", 1),
            ("• Loss is concentrated: top 10% of lakes = 74% of lost area", 1),
            "",
            "💡 Impact:",
            ("• Evidence-based conservation priorities identified", 1),
            ("• Transparent, reproducible methodology", 1),
            ("• Public access to data empowers citizens and policymakers", 1),
            "",
            "🚀 The lakes can be saved - but action must be immediate and sustained."
        ]
    )
    
    # Slide 30: Thank You
    add_title_slide(
        "Thank You",
        "Questions & Discussion"
    )
    
    # Save presentation
    output_path = "LakeWatch_Bengaluru_Presentation.pptx"
    prs.save(output_path)
    print(f"✅ Presentation created: {output_path}")
    print(f"📊 Total slides: {len(prs.slides)}")
    return output_path

if __name__ == "__main__":
    create_presentation()
