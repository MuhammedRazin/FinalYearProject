"""Build the project report as a DOCX.

Run from the repo root:
  python report/build_report.py
Output: report/Crop_Stress_Kannur_Report.docx

Every number here is taken from results/tables/*.csv, stage11_report.txt, and LOG.md.
"""
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
FIGS = ROOT / "results" / "figures"
OUT = Path(__file__).resolve().parent / "Crop_Stress_Kannur_Report.docx"

doc = Document()

# ---------- page + styles ----------
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
for m in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
    setattr(sec, m, Cm(2.5))

normal = doc.styles["Normal"]
normal.font.name = "Calibri"
normal.font.size = Pt(11)
normal.paragraph_format.space_after = Pt(6)
normal.paragraph_format.line_spacing = 1.15


def add_page_number_footer():
    p = sec.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    fld1 = OxmlElement("w:fldChar"); fld1.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve"); instr.text = "PAGE"
    fld2 = OxmlElement("w:fldChar"); fld2.set(qn("w:fldCharType"), "end")
    run._r.append(fld1); run._r.append(instr); run._r.append(fld2)
    run.font.size = Pt(9)


def para(text, style=None, bold=False, italic=False, size=None, align=None, space_after=None):
    p = doc.add_paragraph(style=style)
    r = p.add_run(text)
    r.bold = bold
    r.italic = italic
    if size:
        r.font.size = Pt(size)
    if align is not None:
        p.alignment = align
    if space_after is not None:
        p.paragraph_format.space_after = Pt(space_after)
    return p


def rich(p, text):
    """Add text to paragraph p, honouring **bold** and *italic* markers."""
    for tok in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", text):
        if not tok:
            continue
        if tok.startswith("**") and tok.endswith("**"):
            p.add_run(tok[2:-2]).bold = True
        elif tok.startswith("*") and tok.endswith("*") and len(tok) > 2:
            p.add_run(tok[1:-1]).italic = True
        else:
            p.add_run(tok)
    return p


def body(text):
    return rich(doc.add_paragraph(), text)


def bullet(text):
    return rich(doc.add_paragraph(style="List Bullet"), text)


def caption(text):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.italic = True
    r.font.size = Pt(9)
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(12)
    return p


def table_caption(text):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.italic = True
    r.font.size = Pt(9)
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    return p


def _repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trPr.append(el)


def add_table(headers, rows, widths=None, font_size=9):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    hdr = t.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = ""
        p = hdr[i].paragraphs[0]
        r = p.add_run(str(h))
        r.bold = True
        r.font.size = Pt(font_size)
    _repeat_header(t.rows[0])
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            r = p.add_run(str(v))
            r.font.size = Pt(font_size)
    if widths:
        for i, w in enumerate(widths):
            t.columns[i].width = Cm(w)
            for cell in t.columns[i].cells:
                cell.width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def figure(name, cap, width_cm=15.0):
    path = FIGS / name
    if not path.exists():
        raise SystemExit(f"missing figure: {path}")
    doc.add_picture(str(path), width=Cm(width_cm))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption(cap)


# =====================================================================
# TITLE PAGE
# =====================================================================
for _ in range(6):
    doc.add_paragraph()
para("Forecasting Crop Moisture Stress in Kannur District, Kerala",
     bold=True, size=24, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=6)
para("A one-month-ahead NDMI forecast, evaluated honestly against climatology",
     italic=True, size=14, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=30)

for _ in range(6):
    doc.add_paragraph()
para("Author:  [name]", size=12, align=WD_ALIGN_PARAGRAPH.CENTER)
para("Supervisor:  [name]", size=12, align=WD_ALIGN_PARAGRAPH.CENTER)
para("12 December 2026", size=12, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=30)
para("Data: 1,721 cropland points, January 2019 - December 2025 (84 months)",
     size=10, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER)

doc.add_page_break()

# =====================================================================
# ABSTRACT
# =====================================================================
doc.add_heading("Abstract", level=1)
body(
    "Moisture stress in crops is usually monitored by optical satellite indices, but a forecast "
    "issued one month ahead is what water management or advisory services would actually use. This "
    "study forecasts the Normalised Difference Moisture Index (NDMI) one month ahead at 1,721 fixed "
    "cropland points in Kannur district, Kerala, over 2019-2025, and asks a deliberately unglamorous "
    "question: does a machine-learning model beat the strong, cheap baselines that already exist?"
)
body(
    "Monthly Sentinel-2, Sentinel-1, CHIRPS rainfall and ERA5-Land soil-moisture series were assembled "
    "into 38 features and used to train Ridge regression, a Random Forest and XGBoost against three "
    "baselines: persistence, seasonal naive and per-point climatology. Models were validated on 2024, "
    "tested once on 2025, and additionally evaluated by rolling-origin cross-validation over 2021-2025 "
    "and by an equal-history comparison that gives the model and the baseline the same number of "
    "training years."
)
body(
    "The Random Forest reduced RMSE by 7.8% against climatology on the 2024 validation year "
    "(0.0860 against 0.0933) and by 4.5% on 2024 points held out spatially, but it did not do so on the "
    "2025 test year, where it was 1.4% worse than climatology on seen points. Rolling-origin gains "
    "shrank from +24.5% in 2021 to -4.8% in 2025 while the model's own error stayed flat: the "
    "climatology baseline improves as it accumulates history, and once it has five to six years the "
    "model no longer leads. An equal-history comparison partly rescues the case for machine learning, "
    "showing a model trained on one or two years is about as accurate as a climatology built from every "
    "earlier year (+1.7% and +3.5%, both intervals containing zero)."
)
body(
    "Independently, the NDMI class label agrees only moderately with SMAP and ERA5-Land soil moisture "
    "(Cohen's kappa about 0.31 against a chance level of zero) though district-mean monthly anomalies "
    "track closely (r = 0.79 with SMAP root-zone). The honest conclusion is that no improvement over "
    "climatology is established across years, that the proxy label is imperfectly related to soil "
    "water, and that the conditions under which a learned forecast is worth its complexity are narrow. "
    "Both findings are reported as results rather than as failures."
)

doc.add_page_break()

# =====================================================================
# 1 INTRODUCTION
# =====================================================================
doc.add_heading("1  Introduction", level=1)
body(
    "Kannur district lies on the Malabar coast of Kerala, where agriculture is shaped by a single "
    "concentrated southwest monsoon between June and September and by a dry season from December to "
    "March. Water stress in the dry season, and waterlogging or cloud-driven data loss in the monsoon, "
    "are the two operational problems a monitoring system faces. Satellite optical indices such as the "
    "Normalised Difference Vegetation Index (Tucker, 1979) and the Normalised Difference Water Index "
    "(Gao, 1996) are the standard tools: they are cheap, repeatable and physically interpretable. NDMI, "
    "formed from the near-infrared and shortwave-infrared bands, responds to canopy water content and is "
    "the index used here."
)
body(
    "Almost all operational use of these indices is retrospective or near-real-time: a stress map is "
    "produced for a date that has already passed. A one-month-ahead forecast is more useful, because "
    "advisory and irrigation decisions are made in advance. The question is whether such a forecast can "
    "be produced from freely available data with skill that exceeds the obvious alternatives."
)
body(
    "That last clause is the whole difficulty. Per-point climatology - the mean NDMI for a given "
    "calendar month at a given point, averaged over previous years - is nearly free to compute, "
    "requires no model, and is hard to beat for a seasonal variable. Persistence and seasonal naive are "
    "weaker but equally free. Any claim that a learned model is worth deploying has to be measured "
    "against these baselines, and it has to survive the fact that the baseline improves as the "
    "observation record lengthens. A model evaluated against a two-year climatology will look far "
    "better than the same model evaluated against a six-year one, with no improvement in the model at all."
)
body(
    "This report therefore asks three questions, in order of decreasing ambition:")
for q in (
    "Can a machine-learning model forecast next-month NDMI more accurately than climatology, and does "
    "any such advantage hold across years rather than in a single favourable year?",
    "How much history does each approach need? Specifically, is a learned model able to match a "
    "long-record climatology when trained on only one or two years?",
    "Is the NDMI proxy actually related to soil water? Without that, any forecast - however accurate - "
    "forecasts a quantity of uncertain meaning.",
):
    doc.add_paragraph(q, style="List Number")
body(
    "A fourth, quieter question runs underneath: which inputs does the fitted model rely on? That is "
    "answered with feature-group ablations and permutation importance in Section 4.6, and it is where "
    "the report's most transferable finding sits."
)
body(
    "The contribution is not a new model. It is a careful evaluation: multiple baselines, a spatial "
    "hold-out, rolling-origin and equal-history designs, a one-shot test year, and an independent "
    "soil-moisture cross-check. The headline result is a negative one, and the report states it as such."
)

# =====================================================================
# 2 DATA
# =====================================================================
doc.add_heading("2  Study area and data", level=1)

doc.add_heading("2.1  Sampling frame", level=2)
body(
    "The analysis uses 1,721 fixed cropland points drawn from the ESA WorldCover cropland class "
    "(class 40) on a 100 m grid with a stratified sample (Zanaga et al., 2022). The sample is fixed for "
    "the whole study: every point is followed through every month, which makes the panel balanced apart "
    "from missing observations and allows point-level and district-level aggregation without "
    "re-sampling. Tree crops - coconut, rubber and arecanut - largely fall outside the cropland class, "
    "so the sample represents annual and field-crop agriculture rather than the district's dominant "
    "perennial cover. This is a property of the sampling frame, not a defect of the analysis, and it "
    "bounds how far the results generalise."
)

doc.add_heading("2.2  Satellite and reanalysis inputs", level=2)
body(
    "Five predictor families were extracted for every point and month:")
for t_ in (
    "Sentinel-2 Level-2A bands B3 (green), B4 (red), B8 (near-infrared) and B11 "
    "(shortwave-infrared), cloud-masked with the scene classification layer and composited to a monthly "
    "median at 20 m (Drusch et al., 2012).",
    "Sentinel-1 VV and VH backscatter, which is unaffected by cloud and therefore survives the monsoon.",
    "CHIRPS monthly rainfall (Funk et al., 2015).",
    "ERA5-Land soil moisture, surface and root-zone layers (Munoz-Sabater et al., 2021).",
    "Quality metadata: number of contributing Sentinel-2 scenes, months since the last valid optical "
    "observation, and a low-confidence month flag.",
):
    bullet(t_)
body(
    "The export consists of seven CSV files totalling 144,564 rows (1,721 points x 84 months, January "
    "2019 to December 2025). Missing values are stored as the sentinel -9999 so that real zeros remain "
    "distinguishable from absent data."
)

doc.add_heading("2.3  Data quality", level=2)
body(
    "13.1% of optical point-months are missing. Three months have no usable optical observation at any "
    "point - August 2022, July 2024 and August 2025 - and a further five fall below 50% valid points, "
    "all in the monsoon: August and September 2023, June and July 2024, and June and July 2025. No "
    "point is valid in fewer than 76% of months, so the panel is usable at point level throughout. "
    "Sentinel-1 is missing for four entire months (April 2019, February 2020, March 2023, December "
    "2023), and nineteen points have no ERA5-Land soil moisture in any month."
)
body(
    "Coverage is therefore not random with respect to season, which matters for interpretation: the "
    "months with least optical data are precisely the months of highest rainfall and greatest "
    "agricultural interest. Figure 1 shows the pattern across the whole panel."
)
figure("coverage_heatmap.png",
       "Figure 1. Monthly optical coverage across the 1,721 points, 2019-2025. Empty and thin months "
       "cluster in the monsoon (June-September), not scattered at random through the year.", 14.0)

doc.add_heading("2.4  Gap handling", level=2)
body(
    "Missing optical values were filled by climatology: for each point and calendar month, the mean of "
    "the same month in earlier years only. This preserves causality - a value in month t is never "
    "informed by a value at t+1 - which matters because the fills are used as model inputs and any "
    "future information would leak into the forecast. Three candidate fill methods (climatology, last "
    "observation carried forward, and anomaly persistence) were compared by hiding known NDMI values "
    "and scoring the reconstructions; climatology was the most accurate in five of six test cases "
    "(Figure 2). Validation of the filled panel confirmed no remaining NaN in the filled columns and "
    "confirmed that real observations were left unmodified."
)
figure("gap_fill_validation.png",
       "Figure 2. Validation of the climatology fill: reconstructed values against hidden observations. "
       "Climatology was the best of the three methods tested in five of six cases.", 13.0)
body(
    "One consequence is stated plainly: the climatology used to fill the *training* years is built from "
    "those same training years, so filled training inputs are mildly self-referential. Validation and "
    "test rows use a climatology built only from 2023 and earlier. Because every score in this report is "
    "computed only on rows where the target observation is real, and because a sensitivity check using "
    "only rows with a real current-month input gave almost identical results (Section 4.3), this does "
    "not drive the findings. It is nonetheless a real limitation (Section 6)."
)

doc.add_heading("2.5  Target and labels", level=2)
body(
    "The regression target is the *observed* NDMI at month t+1, and rows are usable as targets only "
    "where that observation is real rather than filled. Stress classes are thresholds on NDMI itself: "
    "High stress below 0, Moderate from 0 to 0.2, and Low above 0.2. These thresholds are a fixed "
    "convention, not a calibrated agronomic definition, which is why every classification result in this "
    "report is described as skill on a proxy label rather than detection of crop stress."
)

doc.add_heading("2.6  Independent reference data", level=2)
body(
    "Two external soil-moisture products provide an independent check on what NDMI means: SMAP L4 "
    "version 008 (Entekhabi et al., 2010) and ERA5-Land, both re-extracted on the same 20 m grid as the "
    "satellite data so that the pixels correspond. The district contains approximately 25 ERA5-Land "
    "pixels and 29 SMAP pixels, which sets the spatial resolution of that comparison at 9-11 km and is "
    "the reason the cross-check is regional rather than point-level. Reference classes are per-point "
    "terciles of the 2016-2025 record, so chance-level class accuracy for that comparison is 0.33."
)
body(
    "The distinction between the two references matters. SMAP is independent of the model inputs; "
    "ERA5-Land layer 1 is itself a feature (soil_moist). SMAP is therefore the primary reference and "
    "ERA5-Land a secondary, descriptive one."
)

# =====================================================================
# 3 METHODS
# =====================================================================
doc.add_heading("3  Methods", level=1)

doc.add_heading("3.1  Features", level=2)
body(
    "The feature table has 38 columns, built from the filled panel: current-month values and lags of one, "
    "two and three months for NDMI, NDVI, NDWI, rainfall, soil moisture and both radar polarisations; "
    "cumulative rainfall over two and three months; a first difference of NDMI; and sine and cosine "
    "encodings of calendar month. Including the current month explicitly means the model is not asked to "
    "predict the present, only the change - which is what makes the persistence baseline a fair "
    "comparator. Feature construction was checked for alignment and leakage with automated assertions: "
    "lag features for a given row were confirmed to come from strictly earlier months, and the target was "
    "confirmed to be the following month's real observation."
)

doc.add_heading("3.2  Splits", level=2)
body(
    "Three splits are used, and the discipline around them is stated because it governs the credibility "
    "of every number that follows.")
for t_ in (
    "Temporal: training on target months up to and including 2023, validation on 2024, test on 2025. "
    "Scorable rows are 91,366 (train), 16,908 (validation) and 15,606 (test) before the spatial "
    "hold-out is removed.",
    "Spatial: 224 points in five 0.1-degree blocks (about 13% of points) are excluded from training and "
    "validation and scored only as unseen locations. After exclusion the training set is 74,948 rows "
    "from 1,497 points.",
    "One-shot test: the 2025 test set is scored once, after the models were final. It has since been "
    "seen, so no model choice in this report is made on its effect on 2025.",
):
    bullet(t_)
body(
    "The spatial hold-out is not a formality. A model that has memorised point identity can score well "
    "on time-based validation while generalising poorly to new locations, and only a spatial split "
    "exposes that."
)

doc.add_heading("3.3  Models and baselines", level=2)
body(
    "Three learners were trained: Ridge regression as a linear reference, a Random Forest of 300 trees "
    "(Breiman, 2001) and XGBoost with 500 rounds at learning rate 0.05 (Chen and Guestrin, 2016). Three "
    "baselines were computed on identical rows: persistence (next month equals this month), seasonal "
    "naive (next month equals the same calendar month one year earlier) and climatology (the mean of the "
    "same calendar month at the same point over earlier years). All use a fixed seed of 42."
)
body(
    "The Random Forest was chosen as the primary model for interpretability rather than accuracy: its "
    "regression RMSE is marginally better than XGBoost's (0.0860 against 0.0874 on validation) and the "
    "two are a statistical tie on classification. Reporting that difference as a win would be an "
    "overstatement."
)
body(
    "A 50/50 average of the Random Forest and climatology is also reported. It performs well, but it was "
    "proposed *after* seeing the 2024 and 2025 results, so its performance on those years is not a clean "
    "test. It is labelled exploratory throughout and should be read that way."
)

doc.add_heading("3.4  Evaluation design", level=2)
body(
    "Regression is scored with RMSE, MAE and R-squared; classification with accuracy, weighted F1 and "
    "per-class F1. Uncertainty is quantified by resampling, in two ways: over year-months (57 clusters), "
    "which captures temporal variability, and over spatial blocks (21 blocks), which captures "
    "spatial variability. Reporting both matters, because a result can be robust in time and fragile in "
    "space, or the reverse."
)
body(
    "Three additional evaluations go beyond a single validation year:")
for t_ in (
    "Rolling origin (2021-2025): for each test year, models are trained only on earlier years and the "
    "climatology is recomputed from those same earlier years. This makes the baseline's growing history "
    "an explicit part of the experiment rather than an accident of the split.",
    "Equal history: for each test year, the model and the climatology are given the same one to five "
    "years of history. This isolates whether any advantage comes from the model's inductive bias or "
    "merely from having seen more data.",
    "Oracle ablation: a variant given the actual next-month rainfall, to test whether the difficulty is "
    "simply that future rain is unknown.",
):
    bullet(t_)

doc.add_heading("3.5  Interpretability", level=2)
body(
    "Three complementary views are used, and the distinction between them is the point. Impurity "
    "importance describes how a fitted forest splits; it is biased toward high-cardinality features and "
    "splits credit among correlated ones. Retrain ablations measure what is lost when a feature group is "
    "removed and the model is allowed to adapt, which is a statement about *skill contribution*. "
    "Permutation importance measures how much the fitted model depends on a group of features, which is "
    "a statement about *reliance*. These quantities differ substantially, and Section 4.6 reports both "
    "rather than choosing the flattering one."
)

# =====================================================================
# 4 RESULTS
# =====================================================================
doc.add_heading("4  Results", level=1)

doc.add_heading("4.1  Model comparison on validation and test", level=2)
body(
    "Table 1 gives regression accuracy on all four evaluation sets. On the 2024 validation year the "
    "Random Forest beats climatology by 7.8% RMSE on seen points and 4.5% on spatially held-out points. "
    "On the 2025 test year the picture reverses on seen points: the model is 1.4% worse than "
    "climatology, although it retains a 2.1% advantage on unseen points. Persistence is comfortably the "
    "worst method everywhere, which is expected for a variable with a strong seasonal cycle."
)
table_caption("Table 1. Regression accuracy by evaluation set. 'Gain' is the percentage RMSE "
              "improvement over climatology; negative values mean the model is worse.")
add_table(
    ["Set", "Model", "n", "RMSE", "MAE", "R\u00b2", "Gain vs clim. (%)"],
    [
        ["val 2024, seen", "Persistence", "14,792", "0.1320", "0.0909", "0.522", "-41.4"],
        ["", "Seasonal naive", "", "0.0989", "0.0706", "0.732", "-6.0"],
        ["", "Climatology", "", "0.0933", "0.0705", "0.761", "0.0"],
        ["", "Random Forest", "", "0.0860", "0.0637", "0.797", "+7.8"],
        ["", "XGBoost", "", "0.0874", "0.0649", "0.791", "+6.4"],
        ["val 2024, unseen", "Climatology", "2,116", "0.0868", "0.0648", "0.797", "0.0"],
        ["", "Random Forest", "", "0.0829", "0.0624", "0.815", "+4.5"],
        ["", "XGBoost", "", "0.0838", "0.0631", "0.811", "+3.4"],
        ["test 2025, seen", "Climatology", "13,654", "0.0971", "0.0740", "0.695", "0.0"],
        ["", "Random Forest", "", "0.0984", "0.0733", "0.686", "-1.4"],
        ["", "XGBoost", "", "0.0982", "0.0737", "0.688", "-1.2"],
        ["test 2025, unseen", "Climatology", "1,952", "0.0865", "0.0641", "0.746", "0.0"],
        ["", "Random Forest", "", "0.0847", "0.0642", "0.757", "+2.1"],
        ["", "XGBoost", "", "0.0857", "0.0644", "0.751", "+0.9"],
    ],
    widths=[3.6, 3.4, 1.8, 1.7, 1.7, 1.5, 2.6],
)
body(
    "Two features of this table deserve emphasis. First, the validation and test years disagree, and "
    "they disagree in a way that is not explained by the model overfitting: unseen points do slightly "
    "better than seen points in both years, so spatial generalisation is fine. Second, the two model "
    "families move together - RF and XGBoost differ by about one point throughout - so the reversal is a "
    "property of the year, not of one algorithm."
)

doc.add_heading("4.2  Classification on the proxy label", level=2)
body(
    "Table 2 reports class accuracy. The pattern mirrors regression: the model leads on 2024, "
    "trails the seasonal and climatology baselines on 2025 seen points, and is again better on unseen "
    "points. The gap between the best model and the best baseline is small in every cell - one to two "
    "percentage points - which is itself the finding."
)
table_caption("Table 2. Classification accuracy on the NDMI proxy classes (Low / Moderate / High).")
add_table(
    ["Set", "Persistence", "Seasonal naive", "Climatology", "Random Forest", "XGBoost"],
    [
        ["val 2024, seen", "0.694", "0.762", "0.754", "0.784", "0.782"],
        ["val 2024, unseen", "0.730", "0.774", "0.773", "0.796", "0.791"],
        ["test 2025, seen", "0.677", "0.725", "0.719", "0.711", "0.709"],
        ["test 2025, unseen", "0.731", "0.745", "0.755", "0.733", "0.736"],
    ],
    widths=[3.8, 2.6, 2.9, 2.7, 2.8, 2.2],
)
body(
    "The Moderate class is consistently the hardest to predict (per-class F1 around 0.62 on validation, "
    "falling to 0.56 on test for the Random Forest), which is unsurprising: it is the central band, "
    "bounded on both sides, and thresholds on a continuous index make neighbouring classes physically "
    "indistinguishable near the boundary."
)

doc.add_heading("4.3  Which inputs carry the skill", level=2)
body(
    "Table 3 retrains the Random Forest with each feature group removed. Optical indices are "
    "indispensable: without them RMSE degrades by 36.4%, worse than climatology. Rainfall is second, "
    "worth about 3 percentage points of RMSE, and radar contributes a little. Soil moisture, season and "
    "quality flags add nothing measurable - their removal changes RMSE by 0.0002 to 0.0004, which is "
    "within single-seed noise."
)
table_caption("Table 3. Retrain ablations on the 2024 validation rows (150-tree forest; climatology "
              "RMSE 0.0933).")
add_table(
    ["Configuration", "Features", "RMSE", "Gain vs climatology (%)"],
    [
        ["All features", "38", "0.0869", "+6.8"],
        ["Without rain", "32", "0.0906", "+3.0"],
        ["Without optical", "25", "0.1273", "-36.4"],
        ["Without soil moisture", "34", "0.0873", "+6.4"],
        ["Without radar", "30", "0.0883", "+5.4"],
        ["Without season", "36", "0.0871", "+6.7"],
        ["Without quality flags", "33", "0.0870", "+6.8"],
        ["Rain + season only (no satellite)", "8", "0.1508", "-61.6"],
        ["Optical + season only", "15", "0.0989", "-6.0"],
    ],
    widths=[6.6, 2.4, 2.2, 4.2],
)
body(
    "The last two rows carry an important interpretive caveat. With rainfall and season alone the model "
    "has no point-specific information at all, so that row is not a fair test of 'forecasting without "
    "satellites'; it is a test of whether the model can work without knowing *where* it is. Optical plus "
    "season, the more meaningful minimal configuration, still fails to beat climatology. The gain over "
    "climatology therefore comes from combining optical indices with rainfall - about 3.8 percentage "
    "points - and from radar, not from any single family."
)

doc.add_heading("4.4  Rolling-origin evaluation", level=2)
body(
    "Table 4 is the report's most important result. Gains over climatology fall monotonically, from "
    "+24.5% in 2021 to -4.8% in 2025, while the Random Forest's own RMSE stays roughly flat (0.093-0.098 "
    "across folds). The model is not degrading; the baseline is improving. With two years of history "
    "climatology has an RMSE of 0.1237 and the model wins easily. With six years it has 0.0930 and the "
    "model loses."
)
table_caption("Table 4. Rolling-origin results: each fold trains only on earlier years; climatology is "
              "recomputed per fold from the same years. Seen points, scorable rows.")
add_table(
    ["Test year", "Rows", "Persistence", "Seasonal naive", "Climatology", "Random Forest", "RF gain (%)"],
    [
        ["2021", "17,202", "0.1382", "0.1170", "0.1237", "0.0934", "+24.5"],
        ["2022", "15,103", "0.1333", "0.1229", "0.1207", "0.0951", "+21.2"],
        ["2023", "15,192", "0.1331", "0.1440", "0.1054", "0.0927", "+12.1"],
        ["2024", "14,792", "0.1320", "0.0989", "0.0933", "0.0860", "+7.8"],
        ["2025", "13,654", "0.1235", "0.1077", "0.0930", "0.0975", "-4.8"],
    ],
    widths=[2.2, 2.0, 2.6, 2.7, 2.5, 2.6, 2.2],
)
body(
    "Two diagnostics rule out the obvious explanations. A fill-leak sensitivity check, restricted to "
    "rows with a real current-month optical input, gives almost identical gains (+25.0, +24.4, +13.2, "
    "+7.6, -3.7), so the gap-filling strategy is not responsible. An oracle model given the actual "
    "next-month rainfall changes little (+25.0, +21.9, +14.3, +4.7, -0.3), so ignorance of future "
    "rainfall is not the binding constraint either."
)
figure("stage7_rolling_origin.png",
       "Figure 3. Rolling-origin RMSE by test year. The Random Forest bars are almost constant across "
       "folds while the climatology bars fall as history accumulates; the apparent 'decline' in model "
       "skill is the baseline catching up.", 14.5)

doc.add_heading("4.5  Equal-history comparison", level=2)
body(
    "Table 5 gives the model and the climatology the same number of training years. With one or two "
    "years the model wins by roughly 12-14% pooled over 2024-2025. With three or more the pooled gain "
    "collapses to around zero - driven entirely by 2025, where adding 2022 to the training window flips "
    "the gain from +13.6% to -10.0%. That instability is unexplained and is reported rather than tuned "
    "away; choosing a training window by its effect on 2025 would be exactly the error the one-shot test "
    "is meant to prevent."
)
table_caption("Table 5. Equal-history comparison, test years 2024 and 2025 pooled (28,446 identical "
              "rows per history length). Intervals resample year-months.")
add_table(
    ["History", "Climatology RMSE", "RF RMSE", "Blend RMSE", "RF gain, year-months", "RF gain, blocks"],
    [
        ["1 year", "0.1047", "0.0916", "0.0847", "+11.5 [-1.2, +24.0]", "+12.1 [+9.2, +15.4]"],
        ["2 years", "0.1058", "0.0902", "0.0850", "+14.0 [-0.8, +27.3]", "+14.9 [+12.5, +16.9]"],
        ["3 years", "0.0971", "0.0942", "0.0830", "+2.6 [-15.0, +20.6]", "+2.7 [-1.0, +7.0]"],
        ["4 years", "0.0935", "0.0932", "0.0822", "+0.4 [-15.6, +15.1]", "+0.3 [-2.6, +3.0]"],
        ["5 years", "0.0918", "0.0928", "0.0810", "-0.9 [-17.3, +11.8]", "-1.1 [-4.5, +1.8]"],
        ["All", "0.0932", "0.0917", "0.0807", "+1.9 [-12.8, +13.0]", "+1.6 [-1.6, +4.4]"],
    ],
    widths=[2.0, 3.0, 2.2, 2.4, 3.6, 3.6],
)
body(
    "The narrower version of the data-efficiency claim survives: a model trained on one or two years "
    "matches a climatology built from all five or six earlier years (+1.7% and +3.5%, intervals "
    "including zero). It matches it; it does not clearly beat it."
)
figure("stage8_history_curve.png",
       "Figure 4. RMSE against available history for the model and the climatology. The curves converge "
       "as history grows, which is the mechanism behind the shrinking gain in Table 4.", 14.5)

doc.add_heading("4.6  What the fitted model relies on", level=2)
body(
    "Permutation importance on 5,000 validation rows shows a single feature dominating: shuffling "
    "current-month NDMI raises RMSE from 0.0848 to about 0.169, worse than climatology. Grouped "
    "permutation attributes 65.5% of the total to optical indices, 30.0% to rainfall, and under 5% to "
    "everything else (Table 6, Figure 5)."
)
table_caption("Table 6. Grouped permutation importance. All features of a group are shuffled together; "
              "5 shuffles, seed 42, 5,000 validation rows from 2024.")
add_table(
    ["Group", "Features", "RMSE increase", "Share of total (%)"],
    [
        ["Optical indices", "13", "0.1149", "65.5"],
        ["Rain", "6", "0.0526", "30.0"],
        ["Season", "2", "0.0036", "2.1"],
        ["Radar", "8", "0.0026", "1.5"],
        ["Soil moisture (ERA5-Land)", "4", "0.0018", "1.0"],
        ["Quality flags", "5", "-0.00003", "0.0"],
    ],
    widths=[6.0, 2.4, 3.2, 4.0],
)
body(
    "The contrast with Table 3 is the interesting part. Rainfall appears to account for 30% of the "
    "fitted model's reliance but only about 4% of its skill under retraining. The reason is "
    "substitutability: when rainfall is shuffled the forest cannot adapt and loses information, but when "
    "rainfall is removed and the forest is retrained, optical indices and season rebuild most of what it "
    "contributed. Both numbers are correct, and they answer different questions. A report that quoted "
    "only the 30% would overstate what rainfall adds; one that quoted only the 4% would hide how much "
    "the model leans on it."
)
body(
    "A second diagnostic from the same analysis: grouped importance exceeds the sum of the individual "
    "feature increases (optical 0.115 against 0.100; rain 0.053 against 0.033). This is the signature of "
    "correlated features compensating for each other, and it is the reason the group table, not the "
    "per-feature ranking, is the one to quote."
)
figure("stage10_group_importance.png",
       "Figure 5. Grouped permutation importance. Optical indices and rainfall account for 95% of the "
       "total; the remaining four groups are indistinguishable from zero at this sample size.", 14.0)
body(
    "The quality-flag group is effectively unused: the scene count has non-zero impurity importance but "
    "zero permutation importance, a split-count artefact rather than a real dependence. On this evidence "
    "the flags did not earn their place in the feature table."
)

doc.add_heading("4.7  Cross-check against independent soil moisture", level=2)
body(
    "If NDMI were unrelated to soil water, none of the above would mean much. Table 7 addresses that "
    "with two independent products. NDMI classes agree moderately with SMAP root-zone classes - accuracy "
    "0.537, Cohen's kappa 0.311 - and the rank correlation of de-seasonalised anomalies is about 0.30. "
    "Agreement is strongest at lag 0, not at the 1-2 month lead the hydrological intuition would "
    "suggest."
)
table_caption("Table 7. NDMI proxy classes and anomalies against independent soil moisture "
              "(125,601 observed point-months, 2019-2025). Chance class accuracy is 0.33.")
add_table(
    ["Reference", "Lead (months)", "Class accuracy", "Kappa", "Anomaly Spearman"],
    [
        ["SMAP root zone", "0", "0.537", "0.311", "0.301"],
        ["SMAP root zone", "1", "0.518", "0.279", "0.287"],
        ["SMAP surface", "0", "0.529", "0.300", "0.285"],
        ["ERA5-Land layer 3", "0", "0.516", "0.283", "0.263"],
        ["ERA5-Land layer 1", "1", "0.529", "0.301", "0.218"],
    ],
    widths=[4.6, 3.0, 3.4, 2.4, 3.8],
)
body(
    "At district scale the agreement is much tighter: the correlation between district-mean monthly "
    "NDMI anomalies and SMAP root-zone anomalies is +0.79 in the same month, and +0.69 for ERA5-Land "
    "layer 3. For calibration, the two reference products agree with *each other* at +0.71 on "
    "district-mean anomalies, so NDMI tracks regional soil moisture about as closely as the references "
    "track each other. The point-level correlation of about 0.30 is not in tension with this: a 20 m "
    "optical pixel is noisy, and averaging 1,721 points removes most of that noise."
)
figure("stage9_anomaly_series.png",
       "Figure 6. District-mean standardised monthly anomalies of NDMI, SMAP root-zone and ERA5-Land "
       "layer-3 soil moisture, 2019-2025. All three follow the same large swings; the departures are "
       "discussed in the text.", 15.0)
body(
    "Figure 6 also shows where the relationship is weak. NDMI exceeds both references by about four "
    "standard units around May 2022, sits about two units below them in spring 2024, and falls below "
    "SMAP in mid-2025. These are regional disagreements, not point-level noise, and they mark the limits "
    "of using a vegetation-water index as a stand-in for soil moisture."
)

doc.add_heading("4.8  Operational forecast export and uncertainty flag", level=2)
body(
    "To serve forecasts without loading the 329 MB Random Forest pickle or the 97 MB feature table in "
    "a web application, Stage 11 exports all 32,514 out-of-sample rows for 2024-2025 (22 observed months; "
    "July 2024 and August 2025 have no valid target) and the 1,721 point coordinates into two flat CSVs "
    "loaded into PostgreSQL (tables points and predictions, plus a district_monthly summary view). "
    "Each row carries observed NDMI, the Random Forest forecast, climatology, the 50/50 exploratory "
    "blend, text stress classes derived from the blend, and a binary low_confidence flag."
)
table_caption("Table 8. Stage 11 export performance across all four splits (32,514 scorable rows). "
              "The 50/50 blend is exploratory (proposed after Stage 6).")
add_table(
    ["Split", "Points", "Rows", "RF RMSE", "Climatology RMSE", "Blend RMSE", "Blend vs clim. (%)"],
    [
        ["Validation 2024", "seen", "14,792", "0.0860", "0.0933", "0.0795", "-14.8"],
        ["Validation 2024", "unseen", "2,116", "0.0829", "0.0868", "0.0743", "-14.4"],
        ["Test 2025", "seen", "13,654", "0.0984", "0.0971", "0.0844", "-13.1"],
        ["Test 2025", "unseen", "1,952", "0.0847", "0.0865", "0.0734", "-15.1"],
    ],
    widths=[3.0, 1.8, 1.8, 2.0, 2.8, 2.2, 2.8],
)
body(
    "Across all 32,514 exported rows, the blend achieves 77.6% exact stress-class agreement with "
    "observed NDMI classes and reduces RMSE by 13-15% relative to climatology on every split, "
    "including the 2025 test set where the Random Forest alone trailed climatology. Because the blend "
    "was introduced after viewing the 2024-2025 results, it is labelled exploratory in both the "
    "database schema and downstream views."
)
body(
    "The low_confidence flag marks 15.0% of rows overall (11.7% in 2024, 18.5% in 2025) whenever "
    "either (i) the target month has fewer than 50% valid optical points or (ii) the Random Forest "
    "and climatology disagree by more than 0.15 NDMI (roughly the 90th percentile of disagreement). "
    "Validation on the 28,446 seen rows confirms that the flag is informative rather than cosmetic "
    "(Table 9): flagged rows have a 39% higher blend RMSE (0.1061 against 0.0765) and 15 percentage "
    "points lower class accuracy (64.7% against 79.7%), with both triggers isolating higher-error "
    "forecasts across both years."
)
table_caption("Table 9. Empirical validation of the low_confidence flag on seen points (n = 28,446).")
add_table(
    ["Subset / Trigger", "Rows", "Blend RMSE", "Blend MAE", "RF RMSE", "Clim RMSE", "Class acc (%)"],
    [
        ["low_confidence = 0", "23,978", "0.0765", "0.0580", "0.0814", "0.0854", "79.7"],
        ["low_confidence = 1", "4,468", "0.1061", "0.0846", "0.1362", "0.1360", "64.7"],
        ["Validation 2024 (0 / 1)", "12,994 / 1,798", "0.0739 / 0.1123", "0.0560 / 0.0895", "0.0770 / 0.1342", "0.0838 / 0.1447", "82.0 / 61.8"],
        ["Test 2025 (0 / 1)", "10,984 / 2,670", "0.0796 / 0.1016", "0.0604 / 0.0813", "0.0862 / 0.1376", "0.0873 / 0.1298", "77.0 / 66.7"],
        ["Trigger: low coverage only", "1,487", "0.0933", "0.0731", "0.0974", "0.1039", "69.5"],
        ["Trigger: |RF - clim| > 0.15", "2,981", "0.1119", "0.0903", "0.1519", "0.1495", "62.4"],
    ],
    widths=[4.2, 2.5, 2.4, 2.4, 2.2, 2.2, 2.0],
    font_size=8,
)

# =====================================================================
# 5 DISCUSSION
# =====================================================================
doc.add_heading("5  Discussion", level=1)
body(
    "The central result is that a learned forecast of next-month NDMI does not reliably beat "
    "climatology, and the reason is not model weakness but baseline strength. Climatology is an "
    "excellent predictor of a seasonal variable. It has no parameters to overfit, it needs no "
    "infrastructure, and it improves every year as the record lengthens. Against that, a Random Forest "
    "must earn its advantage in a shrinking window - and after five or six years of history, in this "
    "dataset, it does not."
)
body(
    "The rolling-origin table makes this mechanism visible in a way that a single validation-year score "
    "hides completely. A model reported only against a two-year climatology would show a +24.5% "
    "improvement and look like a success. The same model, evaluated against a six-year climatology, "
    "loses by 4.8%. Nothing about the model changed. This is, in miniature, why baseline construction "
    "deserves more attention than it usually gets in applied forecasting work."
)
body(
    "The equal-history comparison is the most favourable framing available for the model, and it is "
    "worth stating precisely: a Random Forest trained on one or two years matches a climatology built "
    "from the entire earlier record. That is a genuine result about data efficiency - it means a newly "
    "instrumented district could produce a useful forecast in its second year rather than waiting six - "
    "but it is a claim about matching, not beating, and every year-month interval around it includes zero."
)
body(
    "Instability is the unexplained part. Adding 2022 to the training window for the 2025 fold moves the "
    "gain from +13.6% to -10.0%, and no diagnostic in this project accounts for it. Two candidate "
    "explanations - the fill strategy and ignorance of future rainfall - were tested and rejected "
    "(Section 4.4). The May 2025 and November 2024 errors remain unexplained as well: in May 2025 the "
    "model over-predicted NDMI by 0.128 during the wettest May in the record, and the oracle model "
    "performed no better. A hypothesis was tested and not supported; it is reported as such."
)
body(
    "On interpretation, the ablation and permutation results together give a more useful picture than "
    "either alone. The model runs on the present optical state plus rainfall, which is almost a "
    "statement of the obvious - NDMI now is the best predictor of NDMI next month - but it does mean the "
    "learned component is contributing a modest, local correction rather than discovering structure. "
    "Soil moisture, radar and quality flags contribute little. That is worth knowing before investing "
    "further in sensor fusion for this task."
)
body(
    "Finally, the cross-check tempers the whole exercise. Kappa of about 0.31 at point level is "
    "statistically well above chance and operationally modest: two-thirds of point-months are classified "
    "differently from an independent soil-moisture product, and the terciles themselves are a convention "
    "rather than a measurement. At district level the agreement (r = 0.79) is strong enough to support "
    "regional statements and not strong enough to support field-level ones. The forecast is therefore "
    "best described as a regional vegetation-water outlook, not a crop-stress warning system."
)

# =====================================================================
# 6 LIMITATIONS
# =====================================================================
doc.add_heading("6  Limitations", level=1)
for t_ in (
    "The label is a proxy. Stress classes are thresholds on NDMI itself, so classification results "
    "measure skill at forecasting a self-defined index, not at detecting agronomic stress. No field "
    "data were used.",
    "The reference products are coarse and modelled. ERA5-Land (about 9 km) and SMAP are regional "
    "products; the cross-check shows agreement, not field accuracy. SMAP L4 is model-only during the "
    "2019 and 2022 instrument outages.",
    "Only two evaluation years for the headline comparison. The gain was +7.8% in 2024 and about zero in "
    "2025; year-to-year variability at this length of record is large, and month-level resampling "
    "intervals include zero in every configuration.",
    "The spatial hold-out spans five blocks of 0.1 degrees (224 points). 'Unseen location' results "
    "therefore rest on few independent areas, and block-level intervals are wide.",
    "Monsoon coverage is thin. 2025 has almost no usable monsoon data, so monsoon test results rest on "
    "few rows; July 2022 rests on roughly one acquisition per point and should be treated as low "
    "confidence.",
    "The training-row climatology fill is mildly self-referential, as described in Section 2.4. A "
    "sensitivity check suggests it does not drive the results, but it is a real imperfection.",
    "Single district, single crop class, seven years. The cropland mask excludes tree crops, which are "
    "the district's dominant perennial cover. Findings may not transfer to other regions or crops.",
    "Training-window sensitivity is unexplained (Section 5) and is reported rather than resolved.",
    "The 50/50 blend with climatology is exploratory: it was proposed after the 2024 and 2025 results "
    "were seen, so its performance on those years is not a clean test.",
    "The exported forecast table (Stage 11 / PostgreSQL) covers 22 of 24 months in 2024-2025 because "
    "July 2024 and August 2025 have no valid observations, so downstream consumers cannot assume a "
    "contiguous monthly series; the table also indexes only the target month rather than issue month.",
):
    bullet(t_)

# =====================================================================
# 7 CONCLUSION
# =====================================================================
doc.add_heading("7  Conclusion", level=1)
body(
    "A one-month-ahead NDMI forecast can be built from free satellite and reanalysis data, and on a "
    "favourable year it beats climatology by about 8% RMSE. Across five rolling-origin folds, however, "
    "that advantage shrinks from +24.5% to -4.8% as the climatology baseline accumulates history, and on "
    "a one-shot 2025 test the model does not beat it. No improvement over climatology is therefore "
    "established across years."
)
body(
    "What does survive is narrower and still useful: a model trained on one to two years of data matches "
    "a climatology built from the entire earlier record, which matters for districts with short records; "
    "the forecast's skill rests on current optical state plus rainfall, with little contribution from "
    "soil moisture, radar or quality flags; and NDMI tracks regional soil moisture about as well as two "
    "independent reference products track each other, while agreeing only moderately at point level."
)
body(
    "The most transferable lesson is methodological. A model evaluated against a short-record baseline "
    "will appear to succeed. Evaluating against a baseline that grows with the record - and reporting "
    "the result per fold rather than pooled - changes the conclusion, and it is the difference between a "
    "defensible negative result and an indefensible positive one."
)

# =====================================================================
# REFERENCES
# =====================================================================
doc.add_heading("References", level=1)
refs = [
    "Breiman, L. (2001). Random forests. Machine Learning, 45(1), 5-32.",
    "Chen, T., & Guestrin, C. (2016). XGBoost: A scalable tree boosting system. Proceedings of the 22nd "
    "ACM SIGKDD International Conference on Knowledge Discovery and Data Mining, 785-794.",
    "Drusch, M., Del Bello, U., Carlier, S., Colin, O., Fernandez, V., Gascon, F., ... & Bargellini, P. "
    "(2012). Sentinel-2: ESA's optical high-resolution mission for GMES operational services. Remote "
    "Sensing of Environment, 120, 25-36.",
    "Entekhabi, D., Njoku, E. G., O'Neill, P. E., Kellogg, K. H., Crow, W. T., Edelstein, W. N., ... & "
    "Van Zyl, J. (2010). The Soil Moisture Active Passive (SMAP) mission. Proceedings of the IEEE, 98(5), "
    "704-716.",
    "Funk, C., Peterson, P., Landsfeld, M., Pedreros, D., Verdin, J., Shukla, S., ... & Michaelsen, J. "
    "(2015). The climate hazards infrared precipitation with stations - a new environmental record for "
    "monitoring extremes. Scientific Data, 2, 150066.",
    "Gao, B.-C. (1996). NDWI - a normalized difference water index for remote sensing of vegetation "
    "liquid water from space. Remote Sensing of Environment, 58(3), 257-266.",
    "Munoz-Sabater, J., Dutra, E., Agusti-Panareda, A., Albergel, C., Arduini, G., Balsamo, G., ... & "
    "Thepaut, J.-N. (2021). ERA5-Land: a state-of-the-art global reanalysis dataset for land "
    "applications. Earth System Science Data, 13(9), 4349-4383.",
    "Tucker, C. J. (1979). Red and photographic infrared linear combinations for monitoring vegetation. "
    "Remote Sensing of Environment, 8(2), 127-150.",
    "Zanaga, D., Van De Kerchove, R., Daems, D., De Keersmaecker, W., Brockmann, C., Kirches, G., ... & "
    "Vancutsem, C. (2022). ESA WorldCover 10 m 2021 v200. Zenodo.",
]
for r in refs:
    p = doc.add_paragraph(r)
    p.paragraph_format.left_indent = Cm(0.75)
    p.paragraph_format.first_line_indent = Cm(-0.75)
    p.paragraph_format.space_after = Pt(6)

# =====================================================================
# APPENDIX
# =====================================================================
doc.add_heading("Appendix A  Reproducibility", level=1)
body(
    "All analysis is scripted. The pipeline runs in order: export (01-03, Google Earth Engine and "
    "Python), data quality and gap handling (02-03), feature construction (04), training (05), "
    "evaluation (06), rolling origin (07), equal history (08), cross-check (09), feature importance "
    "(10), operational export (11_export_predictions.py) and PostgreSQL ingestion (db/schema.sql into "
    "database kannur). A pre-evaluation consistency check (preStage06_check.py) asserts that the fill "
    "method, feature count, class mix and split boundaries agree with the configuration before any "
    "score is computed."
)
body(
    "Environment: Python 3.14.0, numpy 2.4.4, pandas 3.1.0, scikit-learn 1.9.1, xgboost 3.3.0. "
    "All random operations use seed 42. Models are stored as joblib artefacts; the feature table and "
    "validation outputs are kept alongside the scripts."
)
body(
    "Every table in this report is generated from outputs in results/tables/. Direct sources: Table 1 and "
    "2 from stage6_regression.csv and stage6_classification.csv; Table 3 from stage6_ablation.csv; Table "
    "4 from stage7_rolling_origin.csv; Table 5 from stage8_common_years.csv; Table 6 from "
    "stage10_group_importance.csv; Table 7 from stage9_proxy_vs_reference.csv; Tables 8 and 9 from "
    "stage11_report.txt and stage11_predictions.csv."
)
body(
    "One component did not run: SHAP values could not be computed on this environment (a native-level "
    "crash in shap 0.54.1 against scikit-learn 1.9.1), so Section 4.6 reports impurity, retrain ablation "
    "and permutation importance instead. The permutation and grouped results do not depend on SHAP."
)

add_page_number_footer()
doc.save(OUT)
print(f"saved: {OUT}  ({OUT.stat().st_size/1024:.0f} KB)")
