# Corix Dashboard

Power BI dashboard for **Corix: Global Food, Energy, Water and Climate Security**
(CS 366 Data Visualization, SEECS NUST, Fall 2026).

Group: Abdul Mueed (501166), Hanan Zia (515271), Saif Jamal (509165).

It joins four public sources (World Bank, FAOSTAT, Ember, UN Comtrade) for 30 countries and 16 years (2010-2025),
with a focus on Pakistan. It has 3 main pages, a Country Profile drill-through page and a custom tooltip page.

**New here? Read [docs/PROJECT_GUIDE.md](../docs/PROJECT_GUIDE.md)** (PDF copy: [docs/PROJECT_GUIDE.pdf](../docs/PROJECT_GUIDE.pdf)). It explains the whole project from zero,
including a demo script, a presentation script and viva questions.

## Open the dashboard

1. Install Power BI Desktop (free, Windows).
2. Double-click `Corix_Dashboard.pbix`. The data is inside the file.

### Open the project version (`.pbip`)

`Corix.pbip` reads the CSV files in `data/`. The saved path points to the original PC,
so on a new PC do one of these:

- In Power BI: Home > Transform data > Edit parameters > set `DataFolder` to the full path of
  `data/` (end it with a backslash), then Close and Apply.
- Or run `python dashboard/build_dashboard.py` (needs `pandas`). It rewrites the project with your local path.
  Set the environment variable `CORIX_SOURCE` to use CSV files from another folder
  (for example `Corix-main/data/powerbi`).

## Folder map

| Path | What |
|---|---|
| `` | `.pbix`, `.pbip` project, report and model files, 6 CSV files, generator script |
| `../docs/PROJECT_GUIDE.md` | Complete guide to the project |
| `../docs/Corix_Final_Report_LaTeX.pdf` | Final report (`.zip` = LaTeX source) |
| `../docs/Corix_Presentation.pptx` / `.pdf` | Slides with speaker notes |
| `../docs/labs/` | Lab 14 and Lab 15 reports |
| `../docs/screenshots/` | Screenshots used in the reports |

The Python data pipeline (download, cleaning, star schema, statistics, machine learning) is in the
separate `Corix-main` repository by Hanan Zia. The CSV files here come from its `data/powerbi` folder.
