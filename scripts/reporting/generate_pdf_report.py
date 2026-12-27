import json
from pathlib import Path
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

# Generate the Corix technical results PDF report in docs/

ROOT = Path(__file__).resolve().parents[2]
DOCS_DIR = ROOT / "docs"
DOCS_DIR.mkdir(parents=True, exist_ok=True)
OUT_PDF = DOCS_DIR / "Corix_Technical_Analysis_Report.pdf"

NAVY = colors.HexColor("#1B365D")
SLATE = colors.HexColor("#4A607A")
LIGHT_BG = colors.HexColor("#F2F5F9")
BORDER = colors.HexColor("#CBD5E1")


# Build ReportLab paragraph styles for titles, headings, body, and tables
def build_styles():
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="ReportTitle",
            parent=styles["Title"],
            fontSize=20,
            leading=24,
            textColor=NAVY,
            spaceAfter=6,
        )
    )
    styles.add(
        ParagraphStyle(
            name="ReportSubtitle",
            parent=styles["Normal"],
            fontSize=11,
            leading=15,
            textColor=SLATE,
            spaceAfter=14,
        )
    )
    styles.add(
        ParagraphStyle(
            name="SectionHeading",
            parent=styles["Heading1"],
            fontSize=13.5,
            leading=17,
            textColor=NAVY,
            spaceBefore=12,
            spaceAfter=6,
        )
    )
    styles.add(
        ParagraphStyle(
            name="SubHeading",
            parent=styles["Heading2"],
            fontSize=11,
            leading=14,
            textColor=SLATE,
            spaceBefore=8,
            spaceAfter=4,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Body",
            parent=styles["Normal"],
            fontSize=9.3,
            leading=13,
            spaceAfter=6,
        )
    )
    styles.add(
        ParagraphStyle(
            name="BulletItem",
            parent=styles["Normal"],
            fontSize=9.2,
            leading=12.5,
            leftIndent=14,
            bulletIndent=4,
            spaceAfter=3,
        )
    )
    styles.add(
        ParagraphStyle(
            name="TableCell",
            parent=styles["Normal"],
            fontSize=7.8,
            leading=10,
        )
    )
    styles.add(
        ParagraphStyle(
            name="TableHeader",
            parent=styles["Normal"],
            fontSize=8.0,
            leading=10,
            textColor=colors.white,
            fontName="Helvetica-Bold",
        )
    )
    styles.add(
        ParagraphStyle(
            name="Caption",
            parent=styles["Normal"],
            fontSize=8.2,
            leading=11,
            textColor=SLATE,
            alignment=1,
            spaceAfter=8,
        )
    )
    return styles


# Format a DataFrame into a styled ReportLab table with alternating row shading
def make_table(df: pd.DataFrame, col_widths: list[float], styles) -> Table:
    header = [Paragraph(str(c), styles["TableHeader"]) for c in df.columns]
    rows = [header]
    for _, row in df.iterrows():
        rows.append([Paragraph(str(v), styles["TableCell"]) for v in row.tolist()])

    tbl = Table(rows, colWidths=col_widths, repeatRows=1)
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
                ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return tbl


# Embed a PNG figure scaled to width_in while preserving aspect ratio
def add_image(path: Path, width_in: float, caption: str, styles, story: list) -> None:
    if not path.exists():
        return
    from PIL import Image as PILImage

    with PILImage.open(path) as im:
        w, h = im.size
    aspect = h / float(w)
    img = Image(str(path), width=width_in * inch, height=(width_in * aspect) * inch)
    img.hAlign = "CENTER"
    story.append(img)
    story.append(Paragraph(caption, styles["Caption"]))


# Draw running header and page number footer on every PDF page
def draw_header_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(SLATE)
    canvas.drawString(0.65 * inch, 10.55 * inch, "Corix — Global Food, Energy, Water & Climate Security Intelligence")
    canvas.line(0.65 * inch, 10.48 * inch, 7.85 * inch, 10.48 * inch)
    canvas.drawRightString(7.85 * inch, 0.45 * inch, f"Page {doc.page}")
    canvas.drawString(0.65 * inch, 0.45 * inch, "Generated from verified Corix pipeline outputs")
    canvas.restoreState()


# Format numeric values with compact B/M suffixes for large magnitudes
def fmt_num(x, decimals=2):
    if pd.isna(x):
        return "NA"
    if abs(x) >= 1e9:
        return f"{x/1e9:.2f}B"
    if abs(x) >= 1e6:
        return f"{x/1e6:.2f}M"
    return f"{x:,.{decimals}f}"


def main():
    styles = build_styles()
    doc = SimpleDocTemplate(
        str(OUT_PDF),
        pagesize=letter,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.65 * inch,
        title="Corix Technical Analysis Report",
    )
    story = []

    # Load verified pipeline outputs
    val_summary = pd.read_csv(ROOT / "reports/integrated_model_validation/integrated_model_validation_summary.csv")
    unmapped = pd.read_csv(ROOT / "reports/integrated_model_validation/unmapped_source_geographies.csv")
    col_prof = pd.read_csv(ROOT / "reports/eda/integrated_column_profile.csv")
    pak_summary = pd.read_csv(ROOT / "reports/eda/pakistan_vs_peers_summary.csv")
    food_tb = pd.read_csv(ROOT / "reports/eda/food_top_bottom_by_crop.csv")
    feat_dict = pd.read_csv(ROOT / "data/analysis/feature_dictionary.csv")
    sp_details = pd.read_csv(ROOT / "reports/statistical_analysis/spearman_pairwise_details.csv")
    ws_comp = pd.read_csv(ROOT / "reports/statistical_analysis/water_stress_group_comparisons.csv")
    fc_metrics = pd.read_csv(ROOT / "reports/model_evaluation/forecast_model_metrics.csv")
    err_country = pd.read_csv(ROOT / "reports/model_evaluation/error_by_country_test.csv")
    err_year = pd.read_csv(ROOT / "reports/model_evaluation/error_by_year_test.csv")
    perm_delta = pd.read_csv(ROOT / "reports/model_evaluation/permutation_importance_delta_validation.csv")
    k_sel = pd.read_csv(ROOT / "reports/model_evaluation/cluster_k_selection.csv")
    cl_prof = pd.read_csv(ROOT / "reports/model_evaluation/cluster_profiles.csv")
    v2_metrics = pd.read_csv(ROOT / "reports/model_evaluation/v2_multi_target_metrics.csv")
    with (ROOT / "models/forecast_model_metadata.json").open("r", encoding="utf-8") as f:
        ml_meta = json.load(f)

    # Title Page / Header
    story.append(Paragraph("Corix Technical Analysis &amp; Results Report", styles["ReportTitle"]))
    story.append(
        Paragraph(
            "Global Food, Energy, Water &amp; Climate Security Intelligence (2010–2025) — "
            "Data Correction, Profiling, EDA, Feature Engineering, Statistical Analysis &amp; Machine Learning",
            styles["ReportSubtitle"],
        )
    )

    # 1. Executive Summary
    story.append(Paragraph("1. Executive Summary &amp; Pipeline Overview", styles["SectionHeading"]))
    vs = val_summary.iloc[0]
    story.append(
        Paragraph(
            f"The Corix analytical pipeline integrates four source domains (World Bank, FAOSTAT, Ember, and UN Comtrade) "
            f"across <b>{int(vs['Countries'])} countries</b> and <b>{int(vs['First_Year'])}–{int(vs['Last_Year'])}</b> into a "
            f"validated <b>{int(vs['Integrated_Records'])}-row, {int(vs['Integrated_Columns'])}-column</b> country-year table "
            f"with <b>{int(vs['Duplicate_Country_Year_Keys'])}</b> duplicate keys. Detailed fact tables preserve "
            f"{int(vs['Food_Records']):,} food records, {int(vs['Energy_Records']):,} energy records, and "
            f"{int(vs['Trade_Records']):,} trade records. Missing source values were never imputed into the base model.",
            styles["Body"],
        )
    )
    for b in [
        "<b>Phase 0 (China M49 Fix):</b> Separated FAOSTAT M49 code 159 (China aggregate, 225 rows) from mainland China (ISO3 CHN) in Fact_Country_Year while retaining traceability in Fact_Food.",
        "<b>Phase 1 (Data Freeze &amp; Profiling):</b> Created immutable SHA-256 verified snapshot, data dictionary, coverage matrix, and missingness register.",
        "<b>Phase 2–3 (EDA &amp; Feature Engineering):</b> Generated 30 EDA plots and 18 summary tables; engineered 22 derived columns (74 total columns) with explicit validity flags.",
        "<b>Phase 4 (Statistical Analysis):</b> Computed pooled, between-country (2010–2022 means), and two-way country/year demeaned Spearman correlations with pairwise sample sizes.",
        "<b>Phase 5–6 (ML Forecasting &amp; Clustering):</b> Trained chronological 1-year-ahead electricity generation models; RandomForest_Delta_Multi cut test MAE by 49.8% vs. persistence. Clustered 29 countries into 4 interpretable archetypes (silhouette = 0.4440).",
    ]:
        story.append(Paragraph(b, styles["BulletItem"], bulletText="•"))

    # 2. Phase 0 & Phase 1
    story.append(Paragraph("2. Data Model Validation, China Correction &amp; Coverage", styles["SectionHeading"]))
    story.append(
        Paragraph(
            "In FAOSTAT, China appeared under M49 code 159 rather than standard UN M49 code 156. "
            "To prevent aggregate contamination of mainland China energy, trade, and macroeconomic records, "
            "code 159 was excluded from the CHN country-year join and documented in <i>unmapped_source_geographies.csv</i>:",
            styles["Body"],
        )
    )
    unmapped_tbl = unmapped[["Source", "Country", "Country_M49", "Records", "First_Year", "Last_Year", "Included_In_Country_Year_Join"]].copy()
    story.append(make_table(unmapped_tbl, [0.8 * inch, 0.8 * inch, 0.9 * inch, 0.7 * inch, 0.8 * inch, 0.8 * inch, 2.4 * inch], styles))
    story.append(Spacer(1, 6))

    story.append(Paragraph("Key Structural Missingness Findings (Non-Imputed Base Model)", styles["SubHeading"]))
    miss_summary = pd.DataFrame([
        ["World Bank (water_stress, average_precipitation)", "90 / 480 (18.75%)", "2023–2025 reporting gaps across all 30 countries; 2010–2022 complete."],
        ["World Bank (gdp_current_usd, inflation, population)", "0–10 / 480 (0–2.1%)", "Population 100% complete; GDP missing 1 row (USA 2025); inflation missing 10 rows."],
        ["FAOSTAT Food (Wheat, Maize, Rice, Soybeans, Sugar cane)", "90–202 / 480 (18.8–42.1%)", "2025 absent; AUS & MEX absent; CHN M49=159 excluded; DEU rice 2018–2024 = 0 t (yield NaN)."],
        ["Ember Electricity (Total generation & intensity)", "17 / 480 (3.54%)", "PHL absent (16 rows); NPL missing 2025 (1 row). 28–29 countries uninterrupted."],
        ["UN Comtrade (7 selected commodities, World partner)", "23 / 480 (4.79%)", "Not total national trade; 2024–2025 has 24/30 reporting countries (20% missing)."],
    ], columns=["Domain / Indicator Group", "Missingness", "Documented Cause"])
    story.append(make_table(miss_summary, [2.3 * inch, 1.3 * inch, 3.6 * inch], styles))

    # 3. EDA Results
    story.append(PageBreak())
    story.append(Paragraph("3. Exploratory Data Analysis (EDA) Highlights", styles["SectionHeading"]))
    story.append(
        Paragraph(
            "<b>Pakistan vs. Regional Peers &amp; Global 30-Country Sample (2010–2022 Common Window):</b> "
            "Pakistan faces severe physical water stress (115.6% mean, 90th percentile of the 30-country sample) and low precipitation (494 mm/yr, 16.7th percentile), "
            "while maintaining lower electricity emissions intensity (447.8 gCO2e/kWh) and higher renewable share (30.6%) than the regional peer median (16.7%). "
            "Its wheat yield (2,818 kg/ha) and rice yield (3,686 kg/ha) trail global sample medians.",
            styles["Body"],
        )
    )
    pak_disp = pak_summary.copy()
    for col in ["PAK_Value", "Regional_Peers_Median", "Global_30_Median", "Global_30_Mean"]:
        pak_disp[col] = pak_disp[col].apply(lambda v: fmt_num(v, 1))
    pak_disp = pak_disp[["Indicator", "PAK_Value", "Regional_Peers_Median", "Global_30_Median", "PAK_Percentile_In_Sample", "Countries_With_Data"]]
    pak_disp.columns = ["Indicator", "PAK", "Peer Med", "Global Med", "PAK Pct%", "n"]
    story.append(make_table(pak_disp, [2.2 * inch, 0.95 * inch, 0.95 * inch, 0.95 * inch, 0.7 * inch, 0.45 * inch], styles))
    story.append(Spacer(1, 6))

    add_image(
        ROOT / "reports/eda/plots/pakistan_vs_peers_trends.png",
        6.5,
        "Figure 1: Pakistan vs. selected peers across water stress, wheat yield, power emissions intensity, and renewable share.",
        styles,
        story,
    )

    story.append(Paragraph("Top Crop Producers &amp; Yield Leaders (Standard M49 Countries, 2010–2024 Mean)", styles["SubHeading"]))
    crop_highlights = food_tb[food_tb["Category"].isin(["Top 5 Production", "Top 5 Yield"])].groupby(["Crop", "Category"]).first().reset_index()
    crop_highlights["Value"] = crop_highlights.apply(
        lambda r: fmt_num(r["mean_production_t"], 1) + " t" if "Production" in r["Category"] else fmt_num(r["mean_yield_kg_ha"], 0) + " kg/ha",
        axis=1,
    )
    crop_disp = crop_highlights[["Crop", "Category", "Country_ISO3", "Country_Name", "Value"]]
    crop_disp.columns = ["Crop", "Metric Leader", "ISO3", "Country", "2010–2024 Mean"]
    story.append(make_table(crop_disp, [1.1 * inch, 1.5 * inch, 0.7 * inch, 2.2 * inch, 1.7 * inch], styles))

    story.append(PageBreak())
    add_image(
        ROOT / "reports/eda/plots/energy_mix_by_country.png",
        5.8,
        "Figure 2: Latest available electricity generation mix by country (Renewables, Nuclear, Fossil).",
        styles,
        story,
    )
    add_image(
        ROOT / "reports/eda/plots/trend_selected_trade_totals.png",
        5.8,
        "Figure 3: Annual median selected-commodity trade (7 commodities) alongside reporting country counts.",
        styles,
        story,
    )

    # 4. Feature Engineering & Statistical Analysis
    story.append(PageBreak())
    story.append(Paragraph("4. Engineered Features &amp; Statistical Analysis", styles["SectionHeading"]))
    story.append(
        Paragraph(
            f"Phase 3 generated <b>{len(feat_dict)} documented derived indicators</b> (plus validity flags) in "
            "<i>data/analysis/country_year_engineered.csv</i> (480 rows, 74 columns). Ember renewable and fossil shares were "
            "constructed strictly from mutually exclusive individual source components (verified to sum with nuclear to 99.99%–100.01%). "
            "Selected-commodity trade balances cover only the 7 tracked HS4 commodities and preserve NaNs when exports are unreported.",
            styles["Body"],
        )
    )

    story.append(Paragraph("Top Statistically Significant Within-Panel &amp; Between-Country Associations (2010–2022)", styles["SubHeading"]))
    within_top = (
        sp_details[sp_details["analysis_level"].str.startswith("Two-way") & (sp_details["p_value"] < 0.05)]
        .sort_values("spearman_rho", key=lambda s: s.abs(), ascending=False)
        .head(8)
        .copy()
    )
    within_top["p_value"] = within_top["p_value"].apply(lambda p: f"{p:.2e}")
    within_disp = within_top[["var_x", "var_y", "spearman_rho", "p_value", "pairwise_n", "countries_represented"]]
    within_disp.columns = ["Variable X", "Variable Y", "Within Rho", "p-value", "n", "Countries"]
    story.append(make_table(within_disp, [2.0 * inch, 2.0 * inch, 0.8 * inch, 0.9 * inch, 0.65 * inch, 0.85 * inch], styles))
    story.append(Spacer(1, 6))

    story.append(Paragraph("Water Stress Group Comparison (2010–2022 Country Means: >=50% vs. &lt;50%)", styles["SubHeading"]))
    ws_disp = ws_comp[["metric", "n_high_critical_countries", "median_high_critical", "n_lower_stress_countries", "median_lower_stress", "p_value"]].copy()
    ws_disp["median_high_critical"] = ws_disp["median_high_critical"].apply(lambda v: fmt_num(v, 1))
    ws_disp["median_lower_stress"] = ws_disp["median_lower_stress"].apply(lambda v: fmt_num(v, 1))
    ws_disp["p_value"] = ws_disp["p_value"].apply(lambda p: f"{p:.4f}" if pd.notna(p) else "NA")
    ws_disp.columns = ["Metric", "n (>=50%)", "Median (>=50%)", "n (<50%)", "Median (<50%)", "MW-U p-val"]
    story.append(make_table(ws_disp, [2.2 * inch, 0.75 * inch, 1.15 * inch, 0.75 * inch, 1.15 * inch, 1.2 * inch], styles))
    story.append(Spacer(1, 6))

    add_image(
        ROOT / "reports/statistical_analysis/correlation_matrix_within_panel.png",
        5.5,
        "Figure 4: Two-way demeaned within-panel Spearman correlations (2010–2022, country & year effects removed; non-causal).",
        styles,
        story,
    )

    # 5. ML Forecasting
    story.append(PageBreak())
    story.append(Paragraph("5. Machine Learning — Electricity Generation Forecasting (t+1)", styles["SectionHeading"]))
    story.append(
        Paragraph(
            f"<b>Task:</b> Predict 1-year-ahead total electricity generation (<b>{ml_meta['target_column_in_model']}</b>, in TWh) "
            "using strictly lagged features observed at or before year <i>t</i> across 29 countries (405 examples, 2012–2025). "
            "Chronological splits: <b>Train</b> 2012–2018 (n=203), <b>Validation</b> 2019–2021 (n=87), <b>Test</b> 2022–2025 (n=115). "
            "Direct tree regression on raw generation levels fails to extrapolate for growing high-scale economies (China, India, USA), "
            "whereas predicting year-over-year change (<b>RandomForest_Delta_Multi</b>) or log-growth (<b>Ridge_LogGrowth_Multi</b>) "
            "outperforms the Persistence baseline on both validation and test splits.",
            styles["Body"],
        )
    )

    fc_disp = fc_metrics[["model", "split", "years", "n", "MAE_TWh", "RMSE_TWh", "sMAPE_Percent", "Mean_Bias_TWh", "Beats_Persistence_MAE"]].copy()
    for c in ["MAE_TWh", "RMSE_TWh", "sMAPE_Percent", "Mean_Bias_TWh"]:
        fc_disp[c] = fc_disp[c].apply(lambda v: f"{v:.2f}")
    fc_disp.columns = ["Model", "Split", "Years", "n", "MAE", "RMSE", "sMAPE%", "Bias", "Beats Base"]
    story.append(make_table(fc_disp, [1.65 * inch, 0.75 * inch, 0.8 * inch, 0.35 * inch, 0.65 * inch, 0.65 * inch, 0.65 * inch, 0.65 * inch, 0.75 * inch], styles))
    story.append(Spacer(1, 6))

    story.append(Paragraph("Top-8 Test Error Countries &amp; Error by Test Year (RandomForest_Delta_Multi)", styles["SubHeading"]))
    ec_disp = err_country.head(8)[["Country_ISO3", "n", "mean_actual_twh", "persistence_mae_twh", "selected_mae_twh", "selected_bias_twh", "share_of_total_abs_error_pct"]].copy()
    for c in ["mean_actual_twh", "persistence_mae_twh", "selected_mae_twh", "selected_bias_twh"]:
        ec_disp[c] = ec_disp[c].apply(lambda v: f"{v:,.1f}")
    ec_disp["share_of_total_abs_error_pct"] = ec_disp["share_of_total_abs_error_pct"].apply(lambda v: f"{v:.1f}%")
    ec_disp.columns = ["ISO3", "n", "Mean TWh", "Persist MAE", "Model MAE", "Bias TWh", "Share Err%"]
    story.append(make_table(ec_disp, [0.75 * inch, 0.4 * inch, 1.1 * inch, 1.2 * inch, 1.2 * inch, 1.2 * inch, 1.05 * inch], styles))
    story.append(Spacer(1, 6))

    ey_disp = err_year.copy()
    for c in ["persistence_mae_twh", "selected_mae_twh", "selected_bias_twh"]:
        ey_disp[c] = ey_disp[c].apply(lambda v: f"{v:.2f}")
    ey_disp.columns = ["Test Year", "n", "Persistence MAE (TWh)", "Selected Model MAE (TWh)", "Selected Bias (TWh)"]
    story.append(make_table(ey_disp, [1.0 * inch, 0.6 * inch, 1.85 * inch, 1.95 * inch, 1.8 * inch], styles))

    story.append(PageBreak())
    add_image(
        ROOT / "reports/model_evaluation/actual_vs_predicted_test.png",
        5.3,
        "Figure 5: Test set (2022–2025) actual vs. predicted total electricity generation for RandomForest_Delta_Multi.",
        styles,
        story,
    )
    add_image(
        ROOT / "reports/model_evaluation/country_mae_comparison_test.png",
        5.6,
        "Figure 6: Top-12 highest absolute error countries on the 2022–2025 test set (China alone accounts for 34.6% of total TWh error).",
        styles,
        story,
    )
    add_image(
        ROOT / "reports/model_evaluation/permutation_importance_delta_validation.png",
        5.5,
        "Figure 7: Validation permutation importance on the YoY delta component (drives predicted change; non-causal).",
        styles,
        story,
    )

    story.append(Paragraph("5b. v2 Multi-Target &amp; Log-Growth Forecasting Summary", styles["SubHeading"]))
    story.append(
        Paragraph(
            "v2 extends forecasting to scale-normalized log-growth models on electricity generation (improving small-country sMAPE, "
            "with RandomForest_LogGrowth_v2 reaching 3.65% test sMAPE and beating persistence on both MAE and RMSE) and adds two "
            "secondary targets: power emissions intensity (gCO2e/kWh) and wheat yield (kg/ha, 23 countries 2010–2024).",
            styles["Body"],
        )
    )
    v2_test = v2_metrics[v2_metrics["split"] == "test"].copy()
    v2_disp = v2_test[["target", "unit", "model", "n", "MAE", "RMSE", "sMAPE_Percent", "Beats_Persistence_MAE", "Beats_Persistence_RMSE"]].copy()
    for c in ["MAE", "RMSE", "sMAPE_Percent"]:
        v2_disp[c] = v2_disp[c].apply(lambda v: f"{v:.2f}")
    v2_disp.columns = ["Target", "Unit", "Model", "n", "Test MAE", "Test RMSE", "sMAPE%", "Beat MAE", "Beat RMSE"]
    story.append(make_table(v2_disp, [1.55 * inch, 0.55 * inch, 1.55 * inch, 0.35 * inch, 0.65 * inch, 0.65 * inch, 0.55 * inch, 0.65 * inch, 0.7 * inch], styles))
    story.append(Spacer(1, 6))
    add_image(
        ROOT / "reports/model_evaluation/v2_multi_target_comparison.png",
        6.4,
        "Figure 7b: v2 Multi-target test sMAPE comparison across electricity generation, emissions intensity, and wheat yield.",
        styles,
        story,
    )

    # 6. Country Clustering & Caveats
    story.append(PageBreak())
    story.append(Paragraph("6. Secondary Analysis — Country Clustering (2018–2022 Reference Window)", styles["SectionHeading"]))
    story.append(
        Paragraph(
            "KMeans clustering was evaluated over <i>k = 2..6</i> on 29 countries (>=4 of 5 comparable standardized indicators; "
            "PHL excluded due to absent Ember coverage). <b>k = 4</b> achieved the highest silhouette score (<b>0.4440</b>). "
            "Cluster IDs are descriptive archetypes, not causal categories or rankings.",
            styles["Body"],
        )
    )
    cl_disp = cl_prof.copy()
    cl_disp["water_stress_median"] = cl_disp["water_stress_median"].apply(lambda v: f"{v:,.1f}%")
    cl_disp["gdp_per_capita_median"] = cl_disp["gdp_per_capita_median"].apply(lambda v: f"${v:,.0f}")
    cl_disp["renewable_share_median"] = cl_disp["renewable_share_median"].apply(lambda v: f"{v:.1f}%")
    cl_disp["intensity_gco2_kwh_median"] = cl_disp["intensity_gco2_kwh_median"].apply(lambda v: f"{v:.1f}")
    cl_disp["gen_per_capita_mwh_median"] = cl_disp["gen_per_capita_mwh_median"].apply(lambda v: f"{v:.2f}")
    cl_disp.columns = ["ID", "n", "Countries", "Water Stress", "GDP/Cap", "Renew%", "gCO2/kWh", "MWh/Cap"]
    story.append(make_table(cl_disp, [0.35 * inch, 0.3 * inch, 2.55 * inch, 0.85 * inch, 0.85 * inch, 0.75 * inch, 0.8 * inch, 0.75 * inch], styles))
    story.append(Spacer(1, 6))

    add_image(
        ROOT / "reports/model_evaluation/clustering_evaluation.png",
        6.4,
        "Figure 8: Silhouette score selection (left) and PCA 2D projection of the 4 country clusters (right).",
        styles,
        story,
    )

    story.append(Paragraph("7. Power BI Data Package, Caveats &amp; Reproducibility", styles["SectionHeading"]))
    for c in [
        "<b>Power BI Export Ready (data/powerbi/):</b> Includes enriched Dim_Country (regions, peer groups, cluster archetypes), Dim_Year, Fact_Country_Year_PowerBI (480 x 77), Fact_Food_PowerBI, Fact_Energy_PowerBI, Fact_Trade_PowerBI, Fact_ML_Forecast_Predictions_PowerBI, Fact_ML_Model_Metrics_PowerBI, Fact_Correlations_PowerBI, and PowerBI_Model_Relationships.csv.",
        "<b>Non-Causality:</b> All correlations, group comparisons, and permutation importances are observational associations and do not imply causation.",
        "<b>Selected Commodity Scope:</b> UN Comtrade indicators cover 7 HS4 commodities (world partner only), not total national trade or bilateral supplier concentration (HHI).",
        "<b>Scale Sensitivity in ML:</b> Aggregate TWh MAE/RMSE is dominated by high-volume power systems (China 34.6%, USA 10.0%); sMAPE (3.65%–3.80% on test) provides scale-normalized perspective.",
        "<b>Full Reproducibility:</b> Re-run the entire pipeline with <i>.\\.venv\\Scripts\\python.exe scripts\\run_full_pipeline.py</i>.",
    ]:
        story.append(Paragraph(c, styles["BulletItem"], bulletText="•"))

    doc.build(story, onFirstPage=draw_header_footer, onLaterPages=draw_header_footer)
    print("Saved PDF report to:", OUT_PDF)


if __name__ == "__main__":
    main()
