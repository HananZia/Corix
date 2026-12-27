# Corix Project Guide: From Zero to Master

**Corix: Global Food, Energy, Water and Climate Security**
CS 366 Data Visualization (Section A), Fall 2026, SEECS, NUST

Group: Abdul Mueed (501166), Hanan Zia (515271), Saif Jamal (509165)

---

## How to use this guide

You do not need to know anything about this project. Read the parts in order. After Part 12 you should be able to
explain every number, every chart and every decision, run the demo, give the presentation and answer viva questions.

| If you have... | Read |
|---|---|
| 5 minutes | Part 1 (the story) and Part 16 (numbers cheat sheet) |
| 1 hour | Parts 1, 2, 6, 9, 10 |
| A full evening | Everything, then do the checklist in Part 15 |
| A demo tomorrow | Part 10 (demo script) and Part 12 (viva questions) |

**Two rules for the viva.** (1) Our instructor said the whole group is graded as one. Every member must be able to
answer about every part. (2) Be honest about how the work was done, including the tools used (see Part 5.4).

---

## Contents

1. The project in plain words
2. Ideas you must understand first
3. The data
4. The data pipeline (Hanan's repository)
5. What we did, step by step (timeline)
6. The Power BI file in depth
7. Data cleaning in depth
8. Exploratory data analysis (EDA)
9. The 10 insights
10. Demo script
11. Presentation script
12. Viva questions and answers
13. Weak points and honest answers
14. Repository map and how to run things
15. Pre-viva checklist
16. Numbers cheat sheet
17. Glossary

---

# Part 1. The project in plain words

## 1.1 The problem

Food, energy, water and climate are connected.

- A country with little water finds it hard to grow food, because farming uses most of the water.
- A country that makes electricity from coal releases a lot of carbon, which changes the climate.
- A country that cannot grow enough food or make enough fuel must buy it from others, so it depends on trade.

But the data about these topics is kept by different organizations. Each uses different country names, different
file formats and different units. So nobody can easily look at all four topics for many countries in one place.

## 1.2 What we built

1. **One joined dataset.** We combined four public sources (World Bank, FAOSTAT, Ember, UN Comtrade) for
   **30 countries** and **16 years** (2010 to 2025). This gives **480 rows**: one row for each country in each year.
2. **An interactive Power BI dashboard.** It has 3 main pages, 1 detail page (Country Profile) and 1 tooltip page.
   You can filter by year, region and country, click one chart to filter the others, and open one country in detail.
3. **Reports and slides.** A final report, the Lab 14 and Lab 15 reports, and a 12-slide presentation.

The special focus is **Pakistan**. We compare Pakistan with *regional peers* (similar neighbours) and *global
comparison* countries.

## 1.3 The five questions our dashboard answers

| No. | Question | Short answer |
|---|---|---|
| Q1 | How has electricity generation changed over time and between regions? | It rose from 16,213 TWh (2010) to 25,641 TWh (2025). East Asia and Pacific more than doubled, mostly China. |
| Q2 | Which countries have the most water stress, and how is it spread? | UAE (about 1,667%) and Saudi Arabia (about 940%) are extreme. The median is only 29.8%. 52 of 390 country-years are "Critical" (100% or more). |
| Q3 | Do countries with more renewable energy release less carbon per unit of electricity? | Yes, usually. The rank correlation is -0.82. France is an exception: it is clean because of nuclear power. |
| Q4 | How is Pakistan doing compared with its peers? | Pakistan has high water stress (above 100%), low wheat yield (3,268 vs 3,780 kg/ha for regional peers) and a fast-growing solar share. |
| Q5 | Which countries buy more food and fuel than they sell? | China and Japan buy much more than they sell. Saudi Arabia and the UAE sell much more. |

## 1.4 Who would use it (stakeholders)

| Stakeholder | What they need | Where in the dashboard |
|---|---|---|
| Government policy makers | Where water, food or energy risk is high; how Pakistan compares | Overview, Country Profile |
| Energy planners | Electricity mix and carbon level of each country | Energy and Food |
| Agriculture departments | Wheat yield and crop production | Energy and Food |
| Trade and economy analysts | Who depends on imports of food and fuel | Water, Economy and Trade |
| Researchers and students | One joined dataset with filters | All pages |

## 1.5 Why this is a "complex" problem

Our instructor wants a complex dataset. Ours is complex because:

- It combines **4 sources** that do not match (names, codes, units, file layouts).
- It has **4 topics** with very different units: percent, tonnes, TWh and US dollars.
- It has **missing data** (water stress ends in 2022; some countries are missing from some sources).
- It has **extreme values** (UAE water stress is about 60 times the median).
- It has **different levels of detail**: one row per country-year, but also one row per country-year-crop, per
  country-year-electricity source and per country-year-commodity-flow.
- It has **data traps**: a China total that must not be mixed with mainland China, and 7 countries with a repeated
  water stress value.

---

# Part 2. Ideas you must understand first

Read this part slowly. Everything later depends on it.

## 2.1 Data abstraction and task abstraction (what the instructor means)

The course uses the **what-why-how** framework (from Tamara Munzner's book *Visualization Analysis and Design*).

| Part | Question | Our answer |
|---|---|---|
| **What** (data abstraction) | What data do we have? | Tables. Each row is an *item* (a country in a year). Each column is an *attribute*. Attribute types: categorical (country, region, crop), ordinal (water stress level Low to Critical), quantitative (TWh, USD, kg/ha), time (year), spatial (country on a map). |
| **Why** (task abstraction) | What does the user want to do? | Discover trends (Q1), compare and find extremes (Q2, Q5), discover a relationship (Q3), compare with peers (Q4). |
| **How** (visual design) | How do we show it? | We **encode** data with position, length, color and size. We **manipulate** with filters, selection, drill-down, drill-through and tooltips. We **facet** into pages. We **reduce** with aggregation (median, average, sum) and filters. |

**Data abstraction** = describe the data (source, size, types).
**Task abstraction** = describe the questions (the actions and targets).
Both are required in the report.

### Which chart for which task (our design reasons)

| Chart | Task it supports | How data is encoded | Why it is a good choice |
|---|---|---|---|
| Line chart | See change over time | Year on x-axis position; value on y-axis position; color for group | Our eyes follow lines easily and see trends |
| Sorted horizontal bar | Compare and rank | Bar length from a common baseline | Length is one of the most accurate ways to compare values |
| 100% stacked bar | See the parts of a whole | Length for share; color for source | Shows the mix, not the size |
| Scatter plot | Find relationships and outliers | Position on two axes; color for group | Shows correlation, clusters and exceptions |
| Map (bubble) | See where | Position on map; size for amount | Geography matters for water and energy |
| Column chart | Totals and distribution | Height | Simple counts and comparisons |
| Table | Read exact values | Rows and numbers | When exact numbers matter (Pakistan vs peers) |
| Cards | Key numbers first | One big number | Quick summary |

## 2.2 Star schema, fact tables and dimension tables

A **star schema** is a way to organize tables for analysis.

- A **dimension table** describes *things*: countries, years. (`Dim_Country`, `Dim_Year`)
- A **fact table** stores *measurements*: electricity, crops, trade. (`Country_Year`, `Energy`, `Food`, `Trade`)
- Each fact table is linked to the dimension tables by **keys**: `Country_ISO3` and `Year`.

Why? One country list and one year list filter **all** fact tables at once. When you pick "Pakistan" in a slicer,
Power BI filters every fact table through the `Country_ISO3` link. This is why cross-filtering works.

Our relationships (all many-to-one, from fact to dimension):

```
Country_Year ──Country_ISO3──> Dim_Country        Country_Year ──Year──> Dim_Year
Energy       ──Country_ISO3──> Dim_Country        Energy       ──Year──> Dim_Year
Food         ──Country_ISO3──> Dim_Country        Food         ──Year──> Dim_Year
Trade        ──Country_ISO3──> Dim_Country        Trade        ──Year──> Dim_Year
```

## 2.3 Short glossary of data ideas

- **ISO3**: a 3-letter country code (PAK = Pakistan, CHN = China). We use it as the key because country *names*
  differ between sources ("Egypt, Arab Rep." vs "Egypt").
- **M49**: a numeric country code used by FAOSTAT and the UN. China total has the special code **159**.
- **Panel data**: the same countries measured over many years. Ours is 30 countries x 16 years.
- **Grain**: what one row means. Country-year, or country-year-crop, and so on.
- **Null / missing**: no value. We leave it blank. We do **not** invent values.
- **Imputation**: filling missing values with guesses. We do **not** do this in the base data.
- **Outlier**: a value far from the others. We check them with the IQR rule and keep the real ones.
- **Median vs mean**: the median is the middle value and is not moved by extreme values. The mean is the average and
  is pulled by extremes. Water stress: median 29.8%, mean 119.9%.
- **Log scale**: an axis where each step multiplies the value by 10. It lets us show very small and very large values
  on one chart.
- **Spearman rank correlation**: a number from -1 to +1 that shows if two variables move together (it works on ranks,
  so it is robust to outliers). -0.82 means strong opposite movement. It does **not** prove cause.
- **Correlation is not causation**: two things can move together without one causing the other.

## 2.4 Power BI ideas

- **Power Query**: the part of Power BI that loads and cleans data. Each step is saved in a list called
  **Applied Steps** (so it can be repeated and shown as proof of cleaning).
- **Semantic model (data model)**: the tables, relationships and measures.
- **DAX**: the formula language of Power BI. A **measure** is a formula calculated live for whatever is filtered.
- **Calculated column vs measure**: a column is calculated once per row and stored; a measure is calculated when the
  chart needs it, and changes with filters.
- **Slicer**: a filter box on the page (our Year, Region and Country dropdowns).
- **Cross-filtering**: clicking a bar or legend item filters the other charts.
- **Drill-down**: go from a summary to more detail *inside the same chart* (Crop to Country).
- **Drill-through**: jump to **another page** that shows details of the selected item (Country Profile).
- **Tooltip**: what appears when you hover. We made a custom **report page tooltip** with small charts.
- **Sync slicers**: the same slicer on many pages with the same selection.
- **PBIX vs PBIP**: a `.pbix` is one packed file that includes the data. A `.pbip` is a *project folder* of text files
  (easier to store in git) that loads data from the CSV files again.
- **TMDL / PBIR**: the text formats used inside a `.pbip` for the model (TMDL) and the report (PBIR JSON).

---

# Part 3. The data

## 3.1 The four sources

| Source | Who | What we took | Grain (one row means) | Years | How it was obtained |
|---|---|---|---|---|---|
| **World Bank** (World Development Indicators) | World Bank | Water stress (`ER.H2O.FWST.ZS`), average precipitation (`AG.LND.PRCP.MM`), GDP in current US dollars (`NY.GDP.MKTP.CD`), inflation (`FP.CPI.TOTL.ZG`), population (`SP.POP.TOTL`) | Country-year | 2010-2025 | API download (no key) |
| **FAOSTAT** | UN Food and Agriculture Organization | For 5 crops (wheat, maize, rice, soybeans, sugar cane): area harvested, production, yield | Country-crop-measure-year | 2010-2024 | Bulk CSV download |
| **Ember** | Ember (energy think tank) | Electricity generation (TWh), share of each source (%), capacity (GW), emissions (MtCO2e), carbon intensity (gCO2e/kWh) | Country-source-year | 2010-2025 | Yearly CSV download |
| **UN Comtrade** | UN Statistics Division | Imports and exports of 7 items, partner = World. HS codes: 1001 wheat, 1005 maize, 1006 rice, 1201 soybeans, 2709 crude petroleum, 2710 refined petroleum, 2711 petroleum gases | Country-item-flow-year | 2010-2025 | API download (needs an API key) |

**What "water stress" means.** It is the UN indicator SDG 6.4.2: *freshwater withdrawn as a percent of the
freshwater available*. At 100% a country takes all its renewable water. Above 100% it uses more than nature
renews (for example by pumping groundwater or using desalination). Levels used: Low (<25%), Low-Medium
(25 to <50%), Medium-High (50 to <75%), High (75 to <100%), Critical (100% or more).
It measures *water quantity pressure*, **not** whether drinking water is safe.

**What "carbon intensity" means.** Grams of CO2-equivalent released for each kilowatt-hour of electricity
(gCO2e/kWh). Low is cleaner. Our range: 23 (cleanest) to 808. It does not depend on country size.

**What "TWh" means.** Terawatt-hour = one billion kilowatt-hours. It measures electricity produced.

## 3.2 The 30 countries

| Region | Countries |
|---|---|
| South Asia | Pakistan, India, Bangladesh, Nepal |
| East Asia and Pacific | China, Japan, Indonesia, Viet Nam, Thailand, Philippines, Australia |
| Middle East and North Africa | Saudi Arabia, UAE, Iran, Egypt |
| Europe and Central Asia | Turkiye, Germany, France, United Kingdom, Italy, Spain |
| Sub-Saharan Africa | Nigeria, South Africa, Kenya, Ethiopia |
| North America | United States, Canada |
| Latin America | Brazil, Argentina, Mexico |

**Pakistan peer groups** (column `Pakistan_Peer_Group`):

- *Pakistan*: Pakistan.
- *Regional Peer* (7): Bangladesh, Egypt, Indonesia, India, Iran, Nepal, Turkiye.
- *Global Comparison*: all the other countries.

**Country groups** (from Hanan's clustering; we shortened the names for the dashboard):

| Dashboard name | Original name | Countries |
|---|---|---|
| Fossil exporters | Hyper-Arid Fossil-Heavy Exporters | UAE, Saudi Arabia |
| Emerging | Emerging and Industrializing Economies | Argentina, Bangladesh, China, Egypt, Indonesia, India, Iran, Mexico, Nigeria, Pakistan, Thailand, Turkiye, Viet Nam, South Africa |
| Hydro / renewable | High-Renewable / Hydro-Dominated | Brazil, Ethiopia, Kenya, Nepal |
| High income | High-Income Transitioning OECD | Australia, Canada, Germany, Spain, France, UK, Italy, Japan, USA |
| Not grouped | Unclustered (incomplete energy data) | Philippines |

## 3.3 The tables inside the dashboard

| Table | Rows | Columns | One row means |
|---|---:|---:|---|
| `Country_Year` (main) | 480 | 79 | One country in one year |
| `Food` | 6,075 | 18 | Country, year, crop and measure (area, production or yield) |
| `Energy` | 7,492 | 24 | Country, year and electricity source |
| `Trade` | 6,075 | 21 | Country, year, item and flow (imports or exports) |
| `Dim_Country` | 30 | 8 | One country |
| `Dim_Year` | 16 | 6 | One year |

`Country_Year` has 77 columns from the pipeline, plus 2 we added in Power Query (`Water_Stress_Order`,
`Water_Stress_Level`). `Dim_Country` has 7 columns from the pipeline plus 1 we added (`Country_Group`).
`Food` has 6,300 rows in the pipeline; the dashboard removes 225 China-total rows, leaving 6,075.

## 3.4 Missing data you must know about

| What is missing | Details | What we did |
|---|---|---|
| Water stress and rainfall, 2023 to 2025 | 90 of 480 rows are blank, so 390 values exist | Left blank. Cards say "2010-2022". |
| Philippines energy data | Not in Ember | Left blank. Philippines has no electricity values. |
| Australia and Mexico crop data | Not in FAOSTAT for our crops | Left blank. |
| Trade 2024 and 2025 | Only 24 of 30 countries reported | Charts say "(2024-25 incomplete)". |
| Energy in 2025 | One country has no value, so totals include 28 countries in 2025 and 29 in 2010 | Noted in the report. |
| Wheat yield | 345 values (135 blank) because not every country grows wheat | Left blank. |

---

# Part 4. The data pipeline (Hanan's repository)

The folder `Corix-main` is Hanan's repository. It contains all the work *before* Power BI. You must understand it
because the viva may ask "where did the data come from and how was it cleaned?".

## 4.1 The big picture

```
Providers (World Bank, FAOSTAT, Ember, Comtrade)
   -> Ingestion (download scripts)           -> data/raw          (not in git, about 320 MB)
   -> Processing (clean each source)         -> data/processed
   -> Integrated model (star schema)         -> data/processed/model
   -> Analytics (freeze, EDA, features, statistics)   -> data/analysis, reports/
   -> Machine learning (forecasts, clustering)        -> models/, reports/model_evaluation
   -> Power BI export                        -> data/powerbi      <- our dashboard reads this
   -> PDF technical report                   -> docs/Corix_Technical_Analysis_Report.pdf
```

**Design rule of the pipeline:** every number comes from a script, and missing source data stays missing.
Each layer reads files from the previous layer and writes new files. There is no database.

## 4.2 The pipeline phases (run by `scripts/run_full_pipeline.py`)

The runner stops at the first error, so a broken step cannot hide behind old output.

| Phase | Script | What it does | Output |
|---|---|---|---|
| 0 | `processing/build_integrated_data_model.py` | Builds the star schema. Stops with an error unless there are exactly 480 rows, 30 countries, 16 years and no duplicate keys. | `data/processed/model/` |
| 1 | `analysis/profile_integrated_data.py` | Freezes a snapshot of the main table and records a SHA-256 fingerprint of each file, so later steps cannot silently change the data. Makes a data dictionary and a missing-value register. | `data/analysis/` |
| 2 | `analysis/run_eda.py` | Exploratory analysis: summary tables and 30 plots. | `reports/eda/` |
| 3 | `analysis/build_engineered_features.py` | Adds derived columns: 52 columns grow to 77. | `data/analysis/country_year_engineered.csv` |
| 4 | `analysis/run_statistical_analysis.py` | Correlations (three views) and group tests. | `reports/statistical_analysis/` |
| 5 | `ml/build_forecast_dataset.py` | Builds a table to predict next year (t+1) without leaking the future. | `data/analysis/forecast_dataset.csv` |
| 6a | `ml/train_forecast_model.py` | First forecasting models (v1). | `models/`, `reports/model_evaluation/` |
| 6b | `ml/run_country_clustering.py` | Groups countries with KMeans (k = 4). | cluster tables |
| 6c | `ml/train_forecast_v2.py` | Better models for three targets (v2). | `models/v2_*` |
| 7 | `processing/build_powerbi_exports.py` | Makes the 9 CSV files for Power BI and a relationship guide. | `data/powerbi/` |
| 8 | `reporting/generate_pdf_report.py` | Writes the technical PDF report. | `docs/` |

Before phase 0, **ingestion** scripts download the raw data and **processing** scripts clean each source:
`download_world_bank.py`, `download_comtrade.py` (batched, can resume, retries on errors), `process_world_bank.py`,
`process_faostat.py`, `process_ember.py`, `build_comtrade_world_totals.py`, `process_comtrade_fact.py`.
There are also 17 **inspection** scripts that audit coverage, duplicates and classifications.
The API key for Comtrade is in a `.env` file that is not committed.

**Mexico repair.** Mexico was missing from the first World Bank download. It was re-downloaded into a separate
folder and merged by a script that makes a timestamped backup first and logs the result. This shows the data
was repaired in a traceable way, not by hand.

## 4.3 Feature engineering (new columns made from old ones)

| New column | Formula | Why |
|---|---|---|
| `GDP_Per_Capita_USD` | GDP / population | Fair comparison of countries of different size |
| `Energy_Renewable_Share_Percent` | Bioenergy + Hydro + Other renewables + Solar + Wind | One clean-energy number from non-overlapping sources |
| `Energy_Fossil_Share_Percent` | Coal + Gas + Other fossil | Fossil dependence |
| `Energy_Low_Carbon_Share_Percent` | Renewable + Nuclear | Matches Ember's "clean" idea |
| `Energy_Generation_Per_Capita_MWh` | TWh x 1,000,000 / population | Electricity per person |
| `Food_Selected_Crops_Production_Sum_t` | Sum of the 5 crops (blank if none) | Total food signal |
| `Food_3Cereals_Production_Sum_t` | Maize + Rice + Wheat when all present | Cereal total |
| `Selected_Trade_Balance_USD` | Exports - Imports (7 items) | Who sells more than buys |
| `Selected_Import_Export_Ratio` | Imports / Exports, with guards | Dependence ratio |
| `Trade_Selected_Food/Energy_Balance_USD` | Sub-balances (4 crops, 3 fuels) | Separates food and fuel security |
| `Water_Stress_SDG642_Category` | Five brackets by water stress % | UN SDG 6.4.2 levels |

Every derived column has a `*_Valid_Flag` column that tells if the value can be trusted (for example when exports are
zero, a ratio is not valid).

## 4.4 Statistics (what Hanan computed)

Three correlation views, over 2010 to 2022:

1. **Pooled**: all country-year rows together (most data, but significance is inflated because the same country
   appears many times).
2. **Between-country**: one average per country (fair for comparing countries).
3. **Within-panel**: values after removing country averages and year averages (shows what moves together *inside*
   countries).

Plus a Mann-Whitney test comparing countries with water stress of 50% or more against countries below 50%.
Every result shows the correlation, the p-value and the number of pairs, so the sample size can be checked.

## 4.5 Machine learning (Hanan's extra work; it is NOT in the dashboard pages)

**Goal:** predict next year's value (t+1) for electricity generation, carbon intensity and wheat yield.

- **No leakage:** predictors only use information up to year t. Lags are made per country. Rows without a target are
  dropped, never filled.
- **Chronological split:** train 2012-2018 (203 rows), validation 2019-2021 (87), test 2022-2025 (115).
- **Baseline:** "persistence" = predict that next year equals this year. Every model is compared with it.
- **Best results (test set):**

| Target | Best model | MAE | Persistence MAE | Beats it? |
|---|---|---:|---:|---|
| Electricity generation (TWh) | Random Forest, delta | 18.01 | 35.90 | Yes |
| Carbon intensity (gCO2e/kWh) | Random Forest, delta (v2) | 14.76 | 15.90 | Yes |
| Wheat yield (kg/ha) | Ridge, delta (v2) | 287.96 | 308.83 | Yes |

- **Clustering:** KMeans on 2018-2022 country averages of five indicators (water stress, GDP per capita, renewable
  share, carbon intensity, generation per capita). Silhouette score chose k = 4 (0.4440). The result gives the
  "country group" colors in our scatter plot.

**Honest answer if asked:** the ML work is part of the Python analysis. The dashboard uses its *cluster result*
(country groups) but does not show the forecasts. Forecast tables exist in `data/powerbi/` for future pages.

---

# Part 5. What we did, step by step (timeline)

## 5.1 Before 14 December 2026 (about 40% done)

1. Group formed; dataset chosen: four public sources combined.
2. Hanan built the Python pipeline in `Corix-main` (Part 4): downloads, cleaning, merging, star schema, features,
   statistics, ML, clustering, Power BI CSV export, technical PDF.
3. Result: clean CSV files ready for Power BI, but no dashboard yet.

## 5.2 Lab 14 (14 December 2026): first dashboard (70% done)

| Step | What | Result |
|---|---|---|
| 1 | Read the project description and the repository; wrote the 5 questions, users and complexity | Task abstraction |
| 2 | Chose to read the CSV files from `Corix-main/data/powerbi` | Six tables |
| 3 | Built the data model: 2 dimension tables + 4 fact tables, relationships on `Country_ISO3` and `Year` | Star schema |
| 4 | Wrote 15 DAX measures | Renewable share, median water stress, trade balance and others |
| 5 | Found the 225 China-total rows (no country code) that would show as "(Blank)" country, and removed them | Clean Food table |
| 6 | Built 3 pages: Overview, Energy and Food, Water, Economy and Trade (12 charts + 3 cards) | First dashboard |
| 7 | Added slicers (Year, Region, Country) synced on all pages; cross-filtering; drill-down Crop to Country | Interactivity |
| 8 | Checked outliers with the IQR rule in Python (`check_outliers.py`) and kept all of them | Outlier table |
| 9 | Checked card values against pandas (25,641 TWh; 25.5%; 29.8%) | Verified numbers |
| 10 | Wrote and submitted the Lab 14 report | `docs/labs/Lab_14_Report.pdf` |

## 5.3 Lab 15 (21 December 2026): improvement and documentation (95% done)

| Step | What | Why |
|---|---|---|
| 1 | Copied the dashboard to a new folder; left Lab 14 unchanged | Keep proof of the "before" state |
| 2 | **Country Profile** drill-through page (opens on Pakistan by default) | Let users study one country |
| 3 | **Custom tooltip** page (country name, renewable share, water stress, generation trend) | Details without leaving the page |
| 4 | **Fixed colors**: same region, source and group colors on every page (color-blind-friendly palette); Pakistan always orange | A color must keep one meaning |
| 5 | **Layout repairs**: legends cut off, rotated labels, cramped trade chart; data labels; hidden total row | Readability |
| 6 | **Cleaning moved into Power Query** as named steps (China rows, water stress order and level, country group) | Visible, repeatable cleaning with screenshots |
| 7 | **Found a data problem:** 7 countries have the same water stress value every year | Honest limitation and a chart note |
| 8 | Computed EDA summary statistics and correlations | EDA section |
| 9 | Wrote 10 insights; searched for published sources for the causes (IEA, Yale e360, Columbia CGEP, World Bank, Dawn) | Insights with causes |
| 10 | Saved the packaged `.pbix` | Required deliverable |
| 11 | Wrote the final report and 12 slides with speaker notes | Required deliverables |
| 12 | Wrote reports in LaTeX and compiled them with Overleaf | Submission format |

## 5.4 How the dashboard files were produced (be ready to say this)

The dashboard was created in two ways together:

1. A Python script (`dashboard/build_dashboard.py`) writes the Power BI **project files** (the data model in TMDL and
   the report pages in PBIR JSON). This makes the dashboard repeatable and easy to review in git.
2. The project was then **opened in Power BI Desktop**, the data was loaded, and every page was checked on screen
   (numbers compared with pandas; slicers, drill-down, drill-through and tooltips tested by hand). Power BI saved
   its own version of the files, and the packaged `.pbix` was saved from Power BI Desktop.

An AI coding assistant (Claude Code) was used to help write the script, run the checks and write the reports.
**Every group member must still understand every chart and measure** (this guide is for that), and must answer
honestly if the instructor asks which tools were used. Check the course rules about tool use and be ready to
explain any part in your own words.

---

# Part 6. The Power BI file in depth

File: `dashboard/Corix_Dashboard.pbix` (or open `dashboard/Corix.pbip`).
Pages: Overview, Energy and Food, Water Economy and Trade, Country Profile (drill-through), Country tooltip (hidden).

## 6.1 Power Query: loading and cleaning (Applied Steps)

Open: Home > Transform data. Each table has these steps:

| Step | What it does |
|---|---|
| `Source` | Reads the CSV file from the `DataFolder` parameter |
| `Promoted headers` | First row becomes column names |
| `Changed blanks to null` | Empty text becomes real `null` (missing) |
| `Set data types` | Text, whole number or decimal number for every column |
| *(table-specific steps below)* | |

Table-specific steps (these were added by us):

| Table | Step | What and why |
|---|---|---|
| `Food` | `Removed China total rows` | Keeps only rows where `Country_ISO3` is not null. Removes 225 FAOSTAT rows with code 159 (China total) which would show as "(Blank)" country. |
| `Country_Year` | `Added water stress order` | Number 1-5 from the category text (Low=1 ... Critical=5), so the levels sort correctly. |
| `Country_Year` | `Added water stress level` | Short name: Low, Low-Medium, Medium-High, High, Critical (labels fit on the chart). |
| `Dim_Country` | `Added short country group` | Turns long cluster names into short ones (Fossil exporters, Emerging, Hydro / renewable, High income, Not grouped). |

Column quality (View > Column quality) shows, for each column, the percent valid, error and empty. For example,
`water_stress` is 81% valid and 19% empty in the preview, matching the 2023-2025 gap.

**Parameter `DataFolder`:** the folder path that holds the CSV files. On a new PC you must change it (Home >
Transform data > Edit parameters).

## 6.2 DAX measures (all on the `Country_Year` table)

| Measure | Formula idea (plain words) | Why this way |
|---|---|---|
| `Generation TWh` | Sum of total generation | Basic electricity total |
| `Latest Year` | The largest year that has a generation value under the current filters | So cards always show the latest data. If you pick year 2015 in the slicer, "latest" becomes 2015. |
| `Generation Latest Year TWh` | Generation in `Latest Year` | Card 1 (25,641) |
| `Renewable Share %` | Average of renewable share **weighted by generation** | A big country counts more than a small one. Plain averages would be misleading. |
| `Carbon Intensity g per kWh` | Average of carbon intensity | Scatter plot y-axis |
| `Water Stress %` | **Average** of water stress | Bar chart, scatter x-axis |
| `Median Water Stress %` | **Median** of water stress | Card 3 (29.8%) because the mean is pulled up by UAE and Saudi Arabia |
| `GDP per Person USD` | Average of GDP per capita | Scatter y-axis |
| `Wheat Yield kg per ha` | Average wheat yield | Wheat line chart |
| `Country Years` | Count of water stress values | Distribution chart (390 total) |
| `Electricity by Source TWh` | Sum of generation by source, **excluding** aggregate rows and "Net imports", using `KEEPFILTERS` | The Energy table mixes totals and individual sources. Without the filter the same energy is counted twice. `KEEPFILTERS` keeps the legend's filter; without it every segment became equal (a bug we met and fixed). |
| `Crop Production Million t` | Sum of "Production" rows for standard country mapping, divided by 1,000,000 | Crop chart |
| `Imports Billion USD` / `Exports Billion USD` | Sum of trade value by flow, divided by 1,000,000,000 | Trade lines and columns |
| `Trade Balance Billion USD` | Exports minus imports | Positive = sells more than buys |
| `Latest Renewable Share %` | Renewable share in `Latest Year` | Country Profile card |
| `Latest Water Stress %` | Water stress in the latest year that has a value (2022) | Country Profile card |
| `Latest Wheat Yield kg per ha` | Wheat yield in the latest year that has a value (2024) | Country Profile card |
| `Selected Country` | The selected country name, or "All countries" | Title on the Country Profile |

**Important detail:** the `Water Stress %` measure is an *average over whatever years are selected*. With no year
filter it averages 2010-2022. This is why the bar chart says 115.6 for Pakistan, but the Country Profile card says
110.0 (the 2022 value only).

## 6.3 Page 1: Overview (answers Q1 and Q2)

| Visual | Type | Fields | What it shows | Design reason |
|---|---|---|---|---|
| Heading, Year/Region/Country slicers | Text, 3 dropdown slicers | Dim_Year, Dim_Country | Filters (synced on pages 1-3) | Dropdown saves space |
| Card 1 | Card | `Generation Latest Year TWh` | **25,641** TWh in 2025 | Key number first |
| Card 2 | Card | `Renewable Share %` | **25.5%** renewable share (weighted, all years) | |
| Card 3 | Card | `Median Water Stress %` | **29.8%** median (2010-2022) | Median because of extremes |
| Line chart "How has electricity generation changed by region?" | Line | Year, Region, `Generation TWh` | East Asia and Pacific rises steeply (6,088 to 12,877); Europe flat or down (2,374 to 2,272) | Trend task (Q1); region colors fixed |
| Bar chart "Which countries have the most water stress?" | Sorted bar | Country, `Water Stress %` | UAE 1,666.9; Saudi Arabia 939.7; Egypt 131.4; Pakistan 115.6 (orange) | Rank task (Q2); sorted; data labels; Pakistan highlighted; has the custom tooltip |
| Map "Where is electricity produced?" | Azure Map bubbles | Country, `Generation TWh` | Big bubbles for China, USA, India | Geography; bubble size = amount; has the custom tooltip |

## 6.4 Page 2: Energy and Food (answers Q3 and part of Q4)

| Visual | Type | Fields | What it shows | Design reason |
|---|---|---|---|---|
| "What is each country's electricity mix?" | 100% stacked bar | Country, Source, `Electricity by Source TWh` | Share of coal, gas, hydro, nuclear, solar, wind for each country. France mostly nuclear; Ethiopia almost all hydro; China mostly coal | Part-of-whole; source colors fixed (fossil = greys/black, renewable = colors) |
| "Do more renewables mean less carbon per kWh?" | Scatter | Country (points), Country group (color), x = `Renewable Share %`, y = `Carbon Intensity` | Downward pattern: more renewables, less carbon. Outlier: France (clean with nuclear) | Relationship task (Q3); has the custom tooltip |
| "Wheat yield: Pakistan and peers" | Line | Year, Peer group, `Wheat Yield kg per ha` | Pakistan (orange) lowest, rising from 2,553 to 3,268; regional peers 3,780; global 3,946 | Compare task (Q4); Pakistan stands out in orange |
| "Total crop production 2010-2024" | Column with drill-down | Crop then Country, `Crop Production Million t` | Sugar cane largest by weight (about 22,000 million t), then maize, rice, wheat, soybeans. Drill down shows countries | Drill-down; note tonnes are not food value |

## 6.5 Page 3: Water, Economy and Trade (answers Q2, Q4, Q5)

| Visual | Type | Fields | What it shows | Design reason |
|---|---|---|---|---|
| "Water stress (log scale) against GDP per person" | Scatter, log x-axis | Country, Region, x = `Water Stress %`, y = `GDP per Person USD` | Rich and poor countries at all levels of stress; Gulf states are rich with extreme stress | Log scale so 2% and 1,700% fit; tooltip |
| "Trade in 7 food and fuel items" | Line (2 lines) | Year, `Imports Billion USD`, `Exports Billion USD` | Dip 2015-16 and 2020; peak 2022. Imports always above exports | Trend; title warns 2024-25 are incomplete |
| "Who sells more than they buy?" | Sorted bar | Country, `Trade Balance Billion USD` | Saudi +3,378; UAE +1,728; China -4,946; Japan -2,568; Pakistan -192 (sums over 2010-2025) | Diverging values around zero; data labels; tooltip |
| "How is water stress distributed?" | Column | `Water_Stress_Level` (sorted Low to Critical), `Country Years` | 142 Low; 161 Low-Medium; 22 Medium-High; 13 High; 52 Critical | Distribution task (Q2) |
| "Pakistan compared with peers" | Table | Peer group; averages of water, wheat, carbon, renewables, GDP | Pakistan: 115.6, 2,868, 427, 33.0, 1,363. Regional peers: 51.9, 3,400, 555, 17.4, 4,147 | Exact numbers; total row off |

## 6.6 Page 4: Country Profile (drill-through)

Opened by **right-clicking a country** in a chart and choosing **Drill through > Country Profile**.
If you open the tab directly it shows **Pakistan** (a default filter).

- Back arrow (top left) returns to the page you came from (Ctrl+click in Power BI Desktop).
- "Selected Country" title.
- 4 cards: latest generation, latest renewable share, latest water stress, latest wheat yield.
- Stacked column of electricity by source over time.
- Water stress line (title warns that a flat line means one repeated estimate).
- Wheat yield line.
- Imports and exports columns.
- "Keep all filters" is on, so Year/Region choices carry over.

Example values: **Pakistan** 171 TWh, 46.9% renewable, 110.0% water stress, 3,268 kg/ha. **India** 2,093 TWh, 24.6%,
66.5% (flat), 3,559 kg/ha.

## 6.7 Page 5: Country tooltip (hidden)

A small page (320 x 240) used as the hover tooltip. It shows the country name, renewable share, water stress and a
mini line of generation. Visuals that use it: water stress bar, map, both scatter plots and the trade balance bar.
The numbers are averages for the selected years.

## 6.8 Interactions to know

- **Cross-filtering**: click a bar, a legend item or a point; others filter. Click an empty area to clear.
  Ctrl+click selects several.
- **Synced slicers**: Year, Region and Country on pages 1-3 share their selection.
- **Drill-down** (page 2 crop chart): turn on drill mode with the down-arrow icon in the visual header, click a crop
  bar, and the chart shows countries for that crop. Up-arrow goes back. The double-arrow icon expands all bars one
  level.
- **Drill-through**: right-click > Drill through.
- **Tooltips**: hover.
- **Sorting**: charts are sorted by value; the level chart is sorted by the order column.

## 6.9 Visual design choices

- **Color:** a color-blind-friendly palette. Region colors are the same on every page. Electricity sources: coal black,
  gas grey, other fossil light grey, nuclear pink, hydro dark blue, wind light blue, solar orange, bioenergy green.
  Pakistan is orange everywhere. Country groups have their own colors.
- **Layout:** title and slicers on top, cards under them, then main charts. Same slicer position on every page.
- **Titles are questions** ("Which countries have the most water stress?"), so the user knows what to look for.
- **Axis and labels:** short names, units in titles, data labels on bars, no clutter.
- **Log scale:** only on the scatter x-axis, and stated in the title.

---

# Part 7. Data cleaning in depth

The project requires: missing values, outliers, standard formats, derived variables, merging, integrity. Our answers:

| Task | What we did | Where | Proof |
|---|---|---|---|
| Missing values | Left as null. No invented values. | Pipeline + Power Query "Changed blanks to null" | Column quality screenshot |
| Standard formats | ISO3 codes, one year format, same units (TWh, USD, kg/ha) | Pipeline | Star schema |
| Merging | Four sources joined on `Country_ISO3` and `Year`: 480 rows, no duplicates | Pipeline phase 0 | Validation reports |
| Derived variables | GDP per person, shares, trade balance, water stress level, country group | Pipeline + Power Query | Feature dictionary |
| Integrity | China M49 159 kept out of mainland China; 225 rows removed from dashboard Food table | Pipeline + Power Query step | Screenshot Figure 10 of Lab 15 report |
| Outliers | IQR rule; all kept | Python (`check_outliers.py`) | Table below |
| Data types | Set in Power Query | Power Query | Applied steps |

## 7.1 The outlier rule

A value is an outlier if it is below **Q1 - 1.5 x IQR** or above **Q3 + 1.5 x IQR**, where Q1 and Q3 are the 25th and
75th percentiles and IQR = Q3 - Q1.

| Variable | Outliers | Main countries | Why we keep them |
|---|---:|---|---|
| Water stress | 52 | UAE, Egypt, Pakistan, Saudi Arabia | Dry countries really use more water than nature renews |
| GDP | 44 | China, USA, Japan, Germany | Very large economies |
| Population | 38 | China, India, USA | Very large countries |
| Electricity generation | 44 | China, USA, India | Large countries produce much more |
| Inflation | 43 | Iran, Argentina, Turkiye, others | Real periods of high inflation |
| Renewable share | 47 | Ethiopia, Nepal, Kenya, Brazil | They depend on hydro power |
| Wheat yield | 56 | Germany, UK, France, Egypt, Saudi Arabia | High-yield farming |

No outliers for precipitation, GDP per capita and carbon intensity. **Why not delete?** They are real, not errors,
and they are what the project is about (extreme water stress). To stop them hiding other countries we use the
median and a log scale.

## 7.2 Problems found in the data

1. **China total (FAOSTAT code 159).** The pipeline keeps these 225 rows with a note, but they have no ISO3 code, so
   in Power BI they appear as a "(Blank)" country. We remove them in Power Query.
2. **Repeated water stress values.** Bangladesh, India, Iran, Nepal, Nigeria, Thailand and Viet Nam have exactly
   one value in all 13 years (for example India 66.49 every year). Argentina has 2 values. The source seems to
   repeat one estimate. We keep the data, add a chart note and do not interpret trends for these countries.
3. **Missing years and countries** (Part 3.4).
4. **Different units and names** solved in the pipeline.

---

# Part 8. Exploratory data analysis (EDA)

## 8.1 Summary statistics

| Variable | Values | Lowest | Median | Mean | Highest |
|---|---:|---:|---:|---:|---:|
| Water stress (%) | 390 | 1.5 | 29.8 | 119.9 | 1,781.5 |
| Renewable share (%) | 463 | 0.0 | 22.8 | 31.9 | 100.0 |
| Carbon intensity (gCO2e/kWh) | 463 | 23 | 502 | 452 | 808 |
| Wheat yield (kg/ha) | 345 | 870 | 3,117 | 3,752 | 8,976 |
| GDP per person (USD) | 479 | 331 | 9,030 | 19,670 | 90,027 |
| Electricity generation (TWh) | 463 | 3 | 279 | 705 | 10,506 |

## 8.2 What we learned

- **Distributions:** water stress (skew 3.9) and generation (skew 4.0) are very right-skewed: a few very large
  values. This is why we show medians and use a log scale.
- **Relationships** (rank correlation of country averages):
  - renewable share and carbon intensity: **-0.82** (strong, negative)
  - rainfall and water stress: **-0.58** (more rain, less stress)
  - GDP per person and wheat yield: **0.60** (richer countries, higher yield)
  - water stress and renewable share: -0.41; water stress and carbon intensity: 0.41
- **Category comparisons:** Pakistan versus peers (Part 6.5 table).
- **Time:** same 28 countries 2010 to 2025: renewable share 18.4% to 33.8%; coal 44.9% to 37.0%; solar 0.2% to 9.8%;
  wind 1.9% to 9.3%. Total generation +58% (different number of countries, see limits).
- **Geography:** highest water stress in the Middle East, North Africa and South Asia. Change in water stress
  2010 to 2022: Mexico +50%, South Africa +42%, Turkiye +37%; Brazil -58%; Pakistan -3%.
- **Hanan's Python plots** (30 plots in `Corix-main/reports/eda/plots`) cover distributions and trends for every
  variable and the Pakistan-versus-peers comparison.

---

# Part 9. The 10 insights

For each: finding, where to see it, possible cause (with source), why it matters, recommendation.

**Sources used** (open each link once before the viva, so you can describe it):
[1] IEA, *Electricity 2025*; [2] Yale Environment 360, Pakistan's solar boom; [3] Columbia CGEP, China-Pakistan Economic
Corridor power projects; [4] World Bank (2019), Pakistan's scarce water; [5] Dawn, World Bank wheat roadmap;
[6] World Bank, *Commodity Markets Outlook*, April 2025. Full links are in the final report.

| No. | Finding | Where to show it | Possible cause | Why it matters | Recommendation |
|---|---|---|---|---|---|
| 1 | Generation rose from 16,213 TWh (2010, 29 countries) to 25,641 TWh (2025, 28). East Asia and Pacific 6,088 to 12,877; China 4,196 to 10,506 | Overview: line chart + card 1 | Rising demand, mainly China, including industry [1] | More demand can mean more emissions | Plan supply early, mostly low-carbon |
| 2 | Same 28 countries: renewables 18.4% to 33.8%; solar 0.2% to 9.8%; coal 44.9% to 37.0% | Energy and Food: mix chart (and EDA) | Fast build of solar and wind [1] | Cleaner but weather-dependent | Better grids and storage |
| 3 | More renewables, less carbon (-0.82). France is clean with few renewables | Energy and Food: scatter | Renewables replace coal and gas; France uses nuclear | Renewable share alone is not enough | Judge by carbon intensity too |
| 4 | UAE (about 1,667%) and Saudi Arabia (about 940%) are extreme; median 29.8% | Overview: bar chart | Very dry climate (rainfall vs water stress -0.58) and high use | Water limits food and growth | Save and reuse water |
| 5 | Pakistan stays 110% to 123% (2010-2022), change -3% | Country Profile (Pakistan) | Inefficient water use, mostly farming [4] | Uses more than renewable supply | Efficient irrigation, storage |
| 6 | Pakistan 2025: renewables 46.9%, solar 21.2%, but coal rose from 0.1% to 14.5% | Country Profile (Pakistan) | Cheap imported solar panels and high tariffs [2]; coal plants under CPEC [3] | Solar cuts fuel needs but new coal locks in emissions | Grow solar, manage grid, no new coal |
| 7 | Pakistan wheat 2,553 to 3,268 kg/ha (+28%), peers 3,780, global 3,946 | Energy and Food: wheat line + peers table | Seed quality, fertilizer use, water productivity [5] | Wheat is a staple | Seeds, fertilizer, water management |
| 8 | Richer countries have higher wheat yield (0.60) | EDA (and Water page scatter shows GDP) | More money for technology and inputs | Low income holds back food production (not proof of cause) | Credit and tools for small farmers |
| 9 | China (-4,946) and Japan (-2,568) buy much more than they sell; Saudi Arabia (+3,378) and UAE (+1,728) sell more (2010-2025, 7 items) | Water, Economy and Trade: balance bar | Importers lack their own fuel and food; exporters have oil and gas | Importers face price and supply risk | More suppliers, more local energy |
| 10 | Trade value fell 2015-16 and 2020, peaked 2022 | Water, Economy and Trade: line chart | 2020 COVID-19 price fall and 2022 surge after Russia invaded Ukraine [6]; the 2015-16 fall may be oil prices (not checked with a source) | Import bills can change fast | Plan for shocks, e.g. reserves |

**Pakistan facts (2025 mix):** hydro 23.1%, gas 23.0%, solar 21.2%, coal 14.5%, nuclear 14.1%, wind 2.2%.
In 2010: hydro 33.6%, gas 27.4%, other fossil 35.1% (oil-like), nuclear 2.7%, coal 0.1%, solar 0.01%.
Carbon intensity fell from about 430 to about 308 gCO2e/kWh. Pakistan imports (7 items) were about 10.9 billion USD
in 2010 and 16.9 billion USD in 2025; exports about 3.5 and 3.3.

**How to present an insight** (use this every time): "On the *[page]* we see *[finding with a number]*. A possible
reason is *[cause + source]*. This matters because *[implication]*. We recommend *[action]*. This shows a
relationship, not proof of cause."

---

# Part 10. Demo script (about 4 minutes)

## 10.1 Before you start (2 minutes)

1. Open `dashboard/Corix_Dashboard.pbix` in Power BI Desktop. Wait until the Overview page shows numbers.
2. If charts are empty: Home > Refresh. If the `.pbip` shows errors, fix the `DataFolder` parameter (Part 14).
3. Clear all slicers (Year, Region, Country = All). Go to page 1.
4. Close extra windows. Keep the Filters pane closed.
5. Remember: in Power BI Desktop, **buttons and links need Ctrl+click**.

## 10.2 The demo

| Time | Do | Say |
|---|---|---|
| 0:00 | Page 1. Point at the 3 cards. | "25,641 TWh of electricity in 2025, 25.5% renewable, and a median water stress of 29.8%." |
| 0:20 | Point at the line chart. | "East Asia and Pacific doubled since 2010, mostly China (Q1)." |
| 0:35 | Point at the bar chart. Hover over Pakistan. | "UAE and Saudi Arabia are extreme. Pakistan is orange: 115.6%. Hover shows renewable share and a trend line (tooltip)." |
| 1:00 | Region slicer: choose **South Asia**. | "Everything filters: cards, map, bars. The slicer stays on the other pages." |
| 1:20 | Go to page 2 (Energy and Food). | "South Asia is still selected. This is the synced slicer." |
| 1:30 | Clear Region. Point at the mix chart (France, Ethiopia). | "Each country's electricity mix. France is nuclear, Ethiopia is hydro." |
| 1:50 | Scatter plot. | "More renewables, less carbon. -0.82. France is the exception." |
| 2:10 | Click the **Hydro** legend item in the mix chart. | "Cross-filtering: the other charts react." Then click an empty area to reset. |
| 2:25 | Crop chart: turn on drill mode (down-arrow), click **Sugar cane**. | "Drill-down from crop to country." Click the up-arrow to return. |
| 2:45 | Wheat line chart. | "Pakistan in orange is below peers: 3,268 against 3,780 kg/ha." |
| 3:00 | Page 3: point at scatter (log scale) and the trade balance bar. | "Water stress against income on a log scale. China and Japan are net buyers; Saudi Arabia and UAE are sellers." |
| 3:20 | Right-click **Pakistan** bar on any page > Drill through > Country Profile (or open the tab). Ctrl+click the back arrow after. | "Drill-through shows one country: solar 21%, but coal rose too. Water stress above 100%." |
| 3:45 | Right-click **India** > Drill through. Point to flat water line. | "India's line is flat. That is a data problem: the source repeats one value. We show a note." |

## 10.3 If something goes wrong

| Problem | Fix |
|---|---|
| Visuals show "(Blank)" or empty | Home > Refresh; Transform data > Close and Apply |
| Data source error | Edit parameter `DataFolder` (Part 14) or use the `.pbix` |
| A click does nothing | Hold Ctrl while clicking (Desktop) |
| Slicers show a country and numbers look odd | Clear slicers: click the eraser icon, or choose All |
| Tooltip does not show | Wait one second while hovering over a bar or point |
| Map is empty | Check internet (Azure Maps needs it); say "the map needs internet" and skip it |

---

# Part 11. Presentation script (10 minutes)

12 slides in `docs/Corix_Presentation.pptx` (speaker notes inside). Suggested speakers (change if you agreed
something else):

| Slide | Title | Time | Speaker | Say |
|---|---|---|---|---|
| 1 | Title | 0:15 | Abdul | Names and project name. |
| 2 | Problem and questions | 0:45 | Abdul | The problem and Q1-Q5, and who uses the dashboard. |
| 3 | Dataset and complexity | 0:45 | Abdul | Four sources, 30 countries, 16 years, star schema, complexity. |
| 4 | Data cleaning | 1:00 | Saif | Formats, missing values, China rows, outliers, repeated water values. |
| 5 | Exploring the data | 0:45 | Saif | Median vs mean, correlations, log scale. |
| 6 | Dashboard: Overview | 1:00 | Abdul | **Live demo** (Part 10, first half). |
| 7 | Dashboard: Energy and Food | 1:00 | Hanan | **Live demo** (second half). |
| 8 | Drill-through and tooltip | 1:00 | Hanan | **Live demo**: tooltip and Country Profile. |
| 9 | Insights: energy | 1:00 | Hanan | Insights 1 to 3 and 6. |
| 10 | Insights: water, food, trade | 1:00 | Hanan | Insights 4, 5, 7 and 9, 10. |
| 11 | Recommendations | 0:45 | Saif | Link each recommendation to an insight. |
| 12 | Reflection | 0:30 | All | Challenges, limitations, thank you, questions. |

Total about 9:45. The instructor's required content is covered: dataset and complexity (2-3), cleaning steps and
challenges (4), dashboard demonstration (6-8), key insights and recommendations (9-11), reflection (12).

**Tips:** do not read the slides, say the reason (the "why") for each choice, keep numbers to a few, practise the demo
twice, know what to do if the data does not load (use the `.pbix`).

---

# Part 12. Viva questions and answers

Short, honest answers. Use your own words.

## A. The project

1. **What is your project about?** Food, energy, water and climate security of 30 countries from 2010 to 2025, with a
   focus on Pakistan. We joined four public datasets and built a Power BI dashboard.
2. **Why this topic?** The four areas affect each other, but their data is separate. A combined view helps policy makers.
3. **What are your 5 questions?** (Part 1.3.)
4. **Who are the users?** (Part 1.4.)
5. **What is complex about your data?** Four sources, different codes and units, missing years, extreme values,
   several levels of detail, traps like China code 159 and repeated water values.
6. **What did you build?** A joined dataset, a star-schema model, 12 main charts, 3 cards, a drill-through page, a
   tooltip, reports and slides.
7. **Why Pakistan?** It is our country, it has high water stress and a fast energy change, and we can compare it with peers.
8. **Is your data real and original?** Yes, public data from four organizations. The analysis, model, dashboard and
   text are ours. Sources are cited in the report.

## B. Data

9. **Name the four sources.** World Bank, FAOSTAT, Ember, UN Comtrade.
10. **How big is the data?** 480 country-year rows; Food 6,075; Energy 7,492; Trade 6,075 rows in the dashboard.
11. **What are the attribute types?** Categorical, ordinal, quantitative, time, spatial (Part 2.1).
12. **What is the key?** `Country_ISO3` and `Year`.
13. **Why ISO3 and not country names?** Names differ between sources.
14. **What is water stress?** Water withdrawn divided by water available, in percent. Above 100% means using more than
    renewable supply.
15. **Why can water stress be 1,667%?** The UAE uses desalination and groundwater far beyond its tiny renewable
    freshwater supply, so the ratio is huge.
16. **What is carbon intensity?** gCO2e emitted per kWh of electricity.
17. **What is the Comtrade data limited to?** 7 items (4 crops, 3 fuels), imports and exports, partner "World". It
    is not total trade.
18. **Why only 30 countries?** To combine four sources with complete enough coverage and keep a clear comparison.
19. **Why 2010 to 2025?** The common period of the sources (water ends 2022, crops 2024).

## C. Cleaning

20. **How did you handle missing values?** Left blank. Inventing values would create false data. Charts show what is
    known and say what is incomplete.
21. **How did you find outliers?** The IQR rule (1.5 x IQR outside Q1-Q3).
22. **Why keep outliers?** They are real. Removing UAE and Saudi Arabia would remove the main water story.
23. **What did you do about the China rows?** FAOSTAT code 159 is a China total. It has no ISO3 code, so it appears as
    "(Blank)" country. We removed these 225 rows with a Power Query step.
24. **What derived variables did you create?** GDP per person, renewable share, trade balance, water stress level,
    country group.
25. **How did you merge?** On country code and year. Hanan's script checks 480 unique rows and stops if not.
26. **How do you prove your cleaning?** Power Query Applied Steps screenshots and the validation reports.
27. **What data problem did you find yourself?** 7 countries have the same water stress value every year.
28. **How did you standardize formats?** Same ISO3 codes, year format and units. Types set in Power Query.

## D. EDA

29. **What did EDA show about distributions?** Water stress and generation are very skewed. Median 29.8, mean 119.9.
30. **Strongest relationship?** Renewable share and carbon intensity, rank correlation -0.82.
31. **Why Spearman, not Pearson?** It uses ranks, so it is robust to outliers and works for non-linear monotone links.
32. **Does correlation prove cause?** No.
33. **Time pattern?** Generation rose; renewable share went from 18.4% to 33.8% in the same 28 countries.
34. **Geographic pattern?** Highest water stress in Middle East, North Africa and South Asia.

## E. Design

35. **What is the what-why-how framework?** What = data, why = tasks, how = encode, manipulate, facet, reduce.
36. **Why a line chart for trends?** Position along a time axis shows change clearly.
37. **Why a sorted bar chart?** Length from a common baseline is easy and accurate to compare; sorting gives ranking.
38. **Why a 100% stacked bar for the mix?** We want shares, not totals.
39. **Why a scatter plot for renewables and carbon?** Two numbers per country; we look for a relationship and outliers.
40. **Why a log scale on one chart?** Water stress goes from about 2% to 1,700%. On a linear axis most points would
    be squashed to the left. We say "log scale" in the title.
41. **Why the median on the card?** The mean (119.9) is pulled up by a few extreme countries.
42. **Why those colors?** A color-blind-friendly palette; the same color for the same region, source or group on
    every page; Pakistan is always orange.
43. **Why dropdown slicers?** They use little space and sync across pages.
44. **Why titles as questions?** They tell the user what to look for.
45. **What is the difference between drill-down and drill-through?** Drill-down changes level inside a chart
    (Crop to Country). Drill-through jumps to another page for the selected item (Country Profile).
46. **Why a custom tooltip?** To show 3 extra facts without leaving the chart or crowding the page.
47. **Why 12 visuals?** The brief asks for 9-12, four per student. We have 12 main charts and 3 cards. The profile
    and tooltip pages are detail views.
48. **How does your dashboard support decisions?** It lets a policy maker see where risk is, compare with peers
    and open one country.
49. **What did you improve in Lab 15?** Colors, legends and labels, drill-through, tooltip, visible cleaning steps.

## F. Power BI and DAX

50. **What is a star schema?** Dimension tables (country, year) linked to fact tables (country-year, energy, food, trade).
51. **Why is it good?** One filter on a dimension filters all facts; fewer repeated values; fast.
52. **What is a measure?** A DAX formula calculated live for the current filters.
53. **How is "renewable share" calculated?** A weighted average by generation, so big countries count more.
54. **What does `KEEPFILTERS` do?** It keeps the existing filter (the legend's source) when the measure adds its own
    filter. Without it, every source had the same bar.
55. **What does `Latest Year` do?** Finds the largest year with data in the current filter.
56. **Why does Pakistan show 115.6 in the bar but 110.0 in the profile?** The bar averages 2010-2022; the profile card
    shows the latest year (2022).
57. **Why exclude "Net imports" and aggregate rows?** Aggregates (Total, Renewables, Fossil) already include the
    parts, so counting them too would double count.
58. **What is the `DataFolder` parameter?** The folder path to the CSV files.
59. **What is the difference between `.pbix` and `.pbip`?** A `.pbix` is a single file with data; a `.pbip` is a
    folder of text files that reloads data.
60. **How did you add the sort for water stress levels?** An order column (1 to 5) is the "sort by" column.

## G. Insights

61. **Give your top 3 insights.** (Pick from Part 9.) Example: generation up 58%; renewables up from 18.4% to 33.8%;
    Pakistan's water stress stays above 100%.
62. **What would you recommend to Pakistan?** More efficient irrigation and storage, keep growing solar with grid
    and storage, avoid new coal, improve wheat seeds and fertilizer use.
63. **Are the causes proven?** No. They are possible reasons supported by sources. Our charts show relationships.
64. **Which source supports insight 6?** Yale e360 on Pakistan's solar boom and Columbia CGEP on CPEC coal.

## H. Hanan's pipeline and ML

65. **Describe the pipeline.** Download, clean each source, build the star schema, freeze, engineer features,
    statistics, ML, export for Power BI.
66. **What is the persistence baseline?** Predict that next year equals this year.
67. **Why chronological splits?** Random splits would let the model see the future.
68. **Which clustering method?** KMeans, k = 4 chosen by silhouette score 0.4440.
69. **Does the dashboard use ML?** It uses the cluster groups for coloring; forecasts are in Python only.
70. **What are the limits of the ML?** Short series (16 years), test years have incomplete reporting; association, not cause.

## I. Teamwork and honesty

71. **Who did what?** Fill in truthfully. Known: Hanan built the Python data pipeline, ML and technical report;
    Abdul built the Power BI dashboard and lab reports; Saif joined later (write his real part here).
72. **Did you use any tools to help?** Answer honestly: yes, an AI assistant (Part 5.4) was used to help generate
    files and write text, and we checked everything ourselves.
73. **Did you copy anything?** No. Data is public and cited; code and text are ours.
74. **What would you do next?** Test with users, add forecast and cluster pages, add total national trade, include
    bilateral partners.

---

# Part 13. Weak points and honest answers

The instructor may attack these. Know them.

| Weak point | Honest answer |
|---|---|
| "Total generation 2010 vs 2025 compares different countries." | Yes: 29 countries in 2010, 28 in 2025. So we also compare the **same 28 countries** (renewables 18.4% to 33.8%). |
| "Trade is only 7 items." | Yes. It is food and fuel only, not total trade. Titles say "7 food and fuel items". |
| "Water stress data stops at 2022 and 7 countries repeat one value." | Yes. We show a note and do not read trends for those countries. |
| "Why average the water stress?" | The bar uses an average of the selected years. The cards use the median. Both are labeled. |
| "Correlation is not causation." | Agreed. We use words like "possible cause" and cite sources. |
| "Why are 2024-2025 trade values lower?" | Only 24 of 30 countries reported. Title says incomplete. |
| "Why is there a Philippines gap?" | Not in the Ember energy data. Left blank and "Not grouped". |
| "The 2015-16 trade fall has no source." | We say it may be oil prices and did not check it. |
| "Is your ML in the dashboard?" | No. It is in the Python analysis; only clusters are used. |
| "Tooltip numbers differ from the profile page." | The tooltip shows averages for the selected years; the profile shows the latest year. |
| "Sugar cane is largest, so is it most important?" | No. Sugar cane is heavy. Tonnes do not show food value. |
| "Is the dashboard 12 visuals?" | 12 main charts + 3 cards. Extra detail pages are for drill-through and hover. |

---

# Part 14. Repository map and how to run things

## 14.1 This repository

```
Corix-Dashboard/
  README.md                       Short description and quick start
  dashboard/
    Corix_Dashboard.pbix          Packed dashboard (data inside). Open this first.
    Corix.pbip                    Project file (open with Power BI Desktop)
    Corix.Report/                 Report pages and visuals (text)
    Corix.SemanticModel/          Data model, measures and Power Query steps (text)
    data/                         The 6 CSV files used by the dashboard
    build_dashboard.py            Python script that writes the project files
  docs/
    PROJECT_GUIDE.md              This guide
    Corix_Final_Report_LaTeX.pdf  Final report (+ .zip = LaTeX source for Overleaf)
    Corix_Presentation.pptx/.pdf  Slides with speaker notes
    labs/                         Lab 14 and Lab 15 reports
    screenshots/                  Images used in the reports
```

Hanan's data pipeline lives in his own repository (`Corix-main`): `scripts/`, `data/`, `reports/`, `models/`.
The dashboard CSV files are copies of `Corix-main/data/powerbi/` (Dim_Country, Dim_Year,
Fact_Country_Year_PowerBI, Fact_Energy_PowerBI, Fact_Food_PowerBI, Fact_Trade_PowerBI).

## 14.2 Open the dashboard

**Easy way:** double-click `dashboard/Corix_Dashboard.pbix` (needs Power BI Desktop, free from Microsoft).

**Project way:** open `dashboard/Corix.pbip`. The data path is stored for the original PC. Fix it:
Home > Transform data > Manage parameters (or Edit parameters) > set `DataFolder` to the full path of the
`dashboard/data/` folder **ending with a backslash**, for example `C:\Projects\Corix-Dashboard\dashboard\data\`.
Then Close and Apply, and Refresh.

**Or rebuild the files for your PC:** `python dashboard/build_dashboard.py` (needs `pandas`). It rewrites the
project files with the right path. Then open `Corix.pbip`.
To refresh the CSVs from Hanan's pipeline first, set the environment variable `CORIX_SOURCE` to his
`data/powerbi` folder.

## 14.3 Run Hanan's pipeline (summary)

```
python -m venv .venv ; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts\run_full_pipeline.py        # phases 0 to 8, stops on first error
```
Raw downloads need the `data/raw` folder (not in git) and a UN Comtrade key in `.env`.

## 14.4 Rebuild the reports

Reports were written as Word documents by Python scripts and converted to LaTeX, then compiled on Overleaf.
To edit the final report: upload `docs/Corix_Final_Report_LaTeX.zip` to Overleaf (New project > Upload project)
and edit `main.tex`.

## 14.5 Git basics for the group

```
git clone <repo-url>        # first time
git pull                    # get partners' changes
git add <files> ; git commit -m "message" ; git push
```
Do not commit: `.pbi/cache.abf`, `.pbi/localSettings.json` (already ignored), `.env`, large raw data.

---

# Part 15. Pre-viva checklist

- [ ] I can state the problem, the 5 questions and the users from memory.
- [ ] I can name the 4 sources and what each gives.
- [ ] I can explain the star schema and draw it.
- [ ] I can explain water stress, carbon intensity and TWh.
- [ ] I can explain every cleaning step and why outliers were kept.
- [ ] I know the 3 data problems (China 159, repeated water values, missing years).
- [ ] I can explain each of the 12 charts: what, why, how, and the finding.
- [ ] I can explain drill-down, drill-through and tooltip, and show each.
- [ ] I know why the card uses the median and why one chart uses a log scale.
- [ ] I can explain `KEEPFILTERS` and `Latest Year`.
- [ ] I can state the 10 insights with a number and a recommendation each.
- [ ] I can say what is NOT in the dashboard (ML forecasts) and the limits of the data.
- [ ] I opened the 6 source links and can say what each supports.
- [ ] I practised the demo twice and have the `.pbix` as backup.
- [ ] I practised my slides and timing (10 minutes).
- [ ] I can say truthfully who did what and which tools were used.

---

# Part 16. Numbers cheat sheet

| Fact | Value |
|---|---|
| Countries / years / rows | 30 / 16 (2010-2025) / 480 |
| Main table columns | 79 (77 + 2 added) |
| Food / Energy / Trade rows (dashboard) | 6,075 / 7,492 / 6,075 |
| China-total rows removed | 225 |
| Water stress values / missing | 390 / 90 |
| Water stress median / mean / max | 29.8 / 119.9 / 1,781.5 |
| Critical level (100% or more) | 52 of 390 country-years |
| Water level counts | Low 142; Low-Medium 161; Medium-High 22; High 13; Critical 52 |
| UAE / Saudi / Egypt / Pakistan / India water stress (avg) | 1,666.9 / 939.7 / 131.4 / 115.6 / 66.5 |
| Generation 2010 → 2025 | 16,213 TWh (29 countries) → 25,641 TWh (28) |
| East Asia and Pacific | 6,088 → 12,877 TWh |
| Europe and Central Asia | 2,374 → 2,272 TWh |
| China | 4,196 → 10,506 TWh |
| Renewable share, 28 countries 2010 → 2025 | 18.4% → 33.8% |
| Coal share | 44.9% → 37.0% |
| Solar share | 0.2% → 9.8% |
| Wind share | 1.9% → 9.3% |
| Renewable vs carbon correlation | -0.82 |
| Rainfall vs water stress | -0.58 |
| GDP per person vs wheat yield | 0.60 |
| Pakistan wheat yield | 2,553 (2010) → 3,268 (2024); peers 3,780; global 3,946 |
| Pakistan water stress | 113.7 (2010); peak 122.7 (2017); low 108.6 (2019); 110.0 (2022) |
| Pakistan 2025 | 171 TWh; renewables 46.9%; solar 21.2%; coal 14.5%; nuclear 14.1% |
| Trade balance 2010-2025 (billion USD) | Saudi +3,378; UAE +1,728; Canada +1,188; China -4,946; Japan -2,568; Pakistan -192 |
| Outliers (IQR) | Water 52; GDP 44; population 38; generation 44; inflation 43; renewable 47; wheat 56 |
| Clustering | KMeans, k = 4, silhouette 0.4440 |
| ML test split | Train 2012-2018 (203), validation 2019-2021 (87), test 2022-2025 (115) |
| Generation model MAE | 18.01 TWh vs persistence 35.90 |
| Charts | 12 main + 3 cards; plus Country Profile (drill-through) and tooltip page |
| Grading | Dashboard 25% (10), Insights 15% (6), Presentation 10% (4), Dataset and problem 15% (6), Cleaning 20% (8), EDA 15% (6); total 40 |

---

# Part 17. Glossary

- **API**: a way for programs to request data from a website.
- **Applied steps**: the saved list of cleaning steps in Power Query.
- **Attribute**: a column; one property of an item.
- **Cardinality**: how rows relate in a join (many-to-one here).
- **Categorical**: values are names or groups.
- **Cluster**: a group of similar countries.
- **Cross-filtering**: clicking in one chart to filter others.
- **CPEC**: China-Pakistan Economic Corridor, a set of projects including power plants.
- **DAX**: Power BI formula language.
- **Derived variable**: a new column calculated from others.
- **Dimension table**: a table that describes things (countries, years).
- **Drill-down / drill-through**: see Part 2.4.
- **EDA**: exploratory data analysis, looking at data to find patterns before concluding.
- **Fact table**: a table of measurements.
- **Grain**: what one row means.
- **gCO2e/kWh**: grams of CO2-equivalent per kilowatt-hour.
- **HS code**: a world product code used in trade data (for example 1001 = wheat).
- **IQR**: interquartile range, Q3 minus Q1.
- **ISO3**: 3-letter country code.
- **KEEPFILTERS**: DAX function that keeps existing filters when a measure adds its own.
- **KMeans**: a clustering method that groups points around centers.
- **Log scale**: axis where equal steps mean multiplying the value.
- **MAE**: mean absolute error, average size of prediction errors.
- **Measure**: a live DAX calculation.
- **Median**: the middle value.
- **M49**: UN numeric country code (China total = 159).
- **Ordinal**: ordered categories (Low to Critical).
- **Outlier**: value far from the others.
- **Panel data**: same units (countries) measured over time.
- **PBIP / PBIX**: Power BI project folder / packed file.
- **Persistence baseline**: predict next year equals this year.
- **Power Query**: Power BI's load and clean tool (language M).
- **Semantic model**: the tables, relationships and measures.
- **Silhouette score**: how well separated clusters are (higher is better).
- **Slicer**: an on-page filter.
- **Spearman correlation**: rank-based correlation from -1 to +1.
- **Star schema**: dimension tables linked to fact tables.
- **Stakeholder**: a person who uses or is affected by the results.
- **SDG 6.4.2**: UN indicator "level of water stress".
- **Tooltip**: info shown when hovering.
- **TWh**: terawatt-hour, a billion kWh.
- **Water stress**: freshwater withdrawn as a percent of freshwater available.
