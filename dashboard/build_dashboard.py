# Build the Corix Power BI project (PBIP): data model, DAX measures, 4 report pages, and tooltip page
import json
import shutil
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
# the CSV files are already in dashboard/data; set CORIX_SOURCE to refresh them from the Corix data pipeline
import os
SOURCE = Path(os.environ.get("CORIX_SOURCE", HERE / "data"))
DATA = HERE / "data"
MODEL = HERE / "Corix.SemanticModel"
REPORT = HERE / "Corix.Report"
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report"

TABLES = {
    "Dim_Country": "Dim_Country.csv",
    "Dim_Year": "Dim_Year.csv",
    "Country_Year": "Fact_Country_Year_PowerBI.csv",
    "Energy": "Fact_Energy_PowerBI.csv",
    "Food": "Fact_Food_PowerBI.csv",
    "Trade": "Fact_Trade_PowerBI.csv",
}

# name: (DAX, format)
MEASURES = {
    "Generation TWh": ("SUM(Country_Year[Energy_Total_Generation_TWh])", "#,0"),
    "Latest Year": (
        "CALCULATE(MAX(Country_Year[Year]), FILTER(Country_Year, NOT ISBLANK(Country_Year[Energy_Total_Generation_TWh])))",
        "0"),
    "Generation Latest Year TWh": (
        "VAR y = [Latest Year] RETURN CALCULATE([Generation TWh], Dim_Year[Year] = y)", "#,0"),
    "Renewable Share %": (
        "DIVIDE(SUMX(Country_Year, Country_Year[Energy_Renewable_Share_Percent] * Country_Year[Energy_Total_Generation_TWh]), "
        "CALCULATE([Generation TWh], FILTER(Country_Year, NOT ISBLANK(Country_Year[Energy_Renewable_Share_Percent]))))",
        "0.0"),
    "Carbon Intensity g per kWh": ("AVERAGE(Country_Year[Energy_Total_Intensity_gCO2e_kWh])", "0"),
    "Water Stress %": ("AVERAGE(Country_Year[water_stress])", "#,0.0"),
    "Median Water Stress %": ("MEDIAN(Country_Year[water_stress])", "#,0.0"),
    "GDP per Person USD": ("AVERAGE(Country_Year[GDP_Per_Capita_USD])", "#,0"),
    "Wheat Yield kg per ha": ("AVERAGE(Country_Year[Food_Wheat_Yield])", "#,0"),
    "Country Years": ("COUNT(Country_Year[water_stress])", "#,0"),
    "Electricity by Source TWh": (
        'CALCULATE(SUM(Energy[Generation_TWh]), KEEPFILTERS(Energy[Is_Aggregated_Source] = FALSE()), KEEPFILTERS(Energy[Electricity_Source] <> "Net imports"))',
        "#,0"),
    "Crop Production Million t": (
        'DIVIDE(CALCULATE(SUM(Food[Food_Value]), Food[Indicator] = "Production", '
        'Food[Geography_Status] = "Standard country mapping"), 1000000)', "#,0"),
    "Imports Billion USD": ('DIVIDE(CALCULATE(SUM(Trade[Trade_Value_USD]), Trade[Flow] = "Imports"), 1000000000)', "#,0"),
    "Exports Billion USD": ('DIVIDE(CALCULATE(SUM(Trade[Trade_Value_USD]), Trade[Flow] = "Exports"), 1000000000)', "#,0"),
    "Trade Balance Billion USD": ("[Exports Billion USD] - [Imports Billion USD]", "#,0"),
    "Latest Renewable Share %": (
        "VAR y = [Latest Year] RETURN CALCULATE([Renewable Share %], Dim_Year[Year] = y)", "0.0"),
    "Latest Water Stress %": (
        "VAR y = CALCULATE(MAX(Country_Year[Year]), FILTER(Country_Year, NOT ISBLANK(Country_Year[water_stress]))) "
        "RETURN CALCULATE([Water Stress %], Dim_Year[Year] = y)", "#,0.0"),
    "Latest Wheat Yield kg per ha": (
        "VAR y = CALCULATE(MAX(Country_Year[Year]), FILTER(Country_Year, NOT ISBLANK(Country_Year[Food_Wheat_Yield]))) "
        "RETURN CALCULATE([Wheat Yield kg per ha], Dim_Year[Year] = y)", "#,0"),
    "Selected Country": ('SELECTEDVALUE(Dim_Country[Country_Name], "All countries")', None),
}


# Write UTF-8 text file with LF line endings
def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


# Serialize and write a formatted JSON file
def write_json(path, obj):
    write(path, json.dumps(obj, indent=2))


# Data model generation helpers
def column_types(frame):
    for name, dtype in frame.dtypes.items():
        if dtype == bool:
            yield name, "boolean", "type logical"
        elif name in ("Year", "Decade", "Year_Label", "Country_M49", "Cluster_ID", "Commodity_Code", "Water_Stress_Order"):
            yield name, "int64", "Int64.Type"
        elif pd.api.types.is_numeric_dtype(dtype):
            yield name, "double", "type number"
        else:
            yield name, "string", "type text"


LEVELS = ["Low", "Low-Medium", "Medium-High", "High", "Critical"]
CATEGORIES = ["Low (<25%)", "Low-Medium (25-<50%)", "Medium-High (50-<75%)", "High (75-<100%)", "Critical (>=100%)"]
GROUPS = {0: "Fossil exporters", 1: "Emerging", 2: "Hydro / renewable", 3: "High income"}


# Power Query cleaning steps applied after column type conversion
def extra_steps(table):
    if table == "Food":
        return [("Removed China total rows", "Table.SelectRows({prev}, each [Country_ISO3] <> null)", [])]
    if table == "Country_Year":
        order = " else ".join(f'if [Water_Stress_SDG642_Category] = "{c}" then {i}' for i, c in enumerate(CATEGORIES, 1))
        names = ", ".join(f'"{n}"' for n in LEVELS)
        return [
            ("Added water stress order", f'Table.AddColumn({{prev}}, "Water_Stress_Order", each {order} else null, Int64.Type)',
             [("Water_Stress_Order", "int64")]),
            ("Added water stress level", f'Table.AddColumn({{prev}}, "Water_Stress_Level", each if [Water_Stress_Order] = null then null else {{{{{names}}}}}{{{{[Water_Stress_Order] - 1}}}}, type text)',
             [("Water_Stress_Level", "string")]),
        ]
    if table == "Dim_Country":
        group = " else ".join(f'if [Cluster_ID] = {i} then "{n}"' for i, n in GROUPS.items())
        return [("Added short country group", f'Table.AddColumn({{prev}}, "Country_Group", each {group} else "Not grouped", type text)',
                 [("Country_Group", "string")])]
    return []


# Generate TMDL table definition, measures, and Power Query M partition
def table_tmdl(table, file):
    frame = pd.read_csv(DATA / file, low_memory=False)
    out = [f"table {table}", ""]
    if table == "Country_Year":
        for name, (dax, fmt) in MEASURES.items():
            out += [f"\tmeasure '{name}' = {dax}", *([f"\t\tformatString: {fmt}"] if fmt else []), ""]
    types = list(column_types(frame))
    steps = extra_steps(table)
    columns = [(n, d) for n, d, _ in types] + [c for _, _, new in steps for c in new]
    for name, dtype in columns:
        quoted = f"'{name}'" if " " in name else name
        out += [f"\tcolumn {quoted}", f"\t\tdataType: {dtype}", "\t\tsummarizeBy: none", f"\t\tsourceColumn: {name}"]
        if table == "Dim_Country" and name == "Country_Name":
            out.append("\t\tdataCategory: Country")
        if name in ("Water_Stress_Level", "Water_Stress_SDG642_Category"):
            out.append("\t\tsortByColumn: Water_Stress_Order")
        out.append("")
    changes = ", ".join(f'{{"{name}", {m}}}' for name, _, m in types)
    m = [
        ("Source", f'Csv.Document(File.Contents(DataFolder & "{file}"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv])'),
        ('#"Promoted headers"', "Table.PromoteHeaders(Source, [PromoteAllScalars=true])"),
        ('#"Changed blanks to null"', 'Table.ReplaceValue(#"Promoted headers", "", null, Replacer.ReplaceValue, Table.ColumnNames(#"Promoted headers"))'),
        ('#"Set data types"', f'Table.TransformColumnTypes(#"Changed blanks to null", {{{changes}}}, "en-US")'),
    ]
    for step, formula, _ in steps:
        m.append((f'#"{step}"', formula.format(prev=m[-1][0])))
    body = ",\n".join(f"\t\t\t\t    {n} = {f}" for n, f in m)
    out += [f"\tpartition {table} = m", "\t\tmode: import", "\t\tsource =", "\t\t\t\tlet", body,
            "\t\t\t\tin", f"\t\t\t\t    {m[-1][0]}", ""]
    return "\n".join(out)


# Copy CSVs and emit SemanticModel TMDL files and relationships
def build_model():
    DATA.mkdir(exist_ok=True)
    for file in TABLES.values():
        if SOURCE.resolve() != DATA.resolve():
            shutil.copyfile(SOURCE / file, DATA / file)
    write_json(MODEL / "definition.pbism", {"version": "4.0", "settings": {}})
    d = MODEL / "definition"
    write(d / "database.tmdl", "database\n\tcompatibilityLevel: 1567\n")
    write(d / "model.tmdl",
          "model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\n"
          "annotation __PBI_TimeIntelligenceEnabled = 0\n\n"
          + "".join(f"ref table {t}\n" for t in TABLES))
    write(d / "expressions.tmdl",
          f'expression DataFolder = "{DATA}\\" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n')
    links = [(f, "Country_ISO3", "Dim_Country") for f in ("Country_Year", "Energy", "Food", "Trade")]
    links += [(f, "Year", "Dim_Year") for f in ("Country_Year", "Energy", "Food", "Trade")]
    write(d / "relationships.tmdl", "".join(
        f"relationship {f}_{dim}\n\tfromColumn: {f}.{key}\n\ttoColumn: {dim}.{key}\n\n" for f, key, dim in links))
    for table, file in TABLES.items():
        write(d / "tables" / f"{table}.tmdl", table_tmdl(table, file))


# Report visual and page layout helpers
def literal(value):
    return {"expr": {"Literal": {"Value": value}}}


NAMES = {"Region_Group": "Region", "Country_Name": "Country", "Electricity_Source": "Source",
         "Cluster_Archetype": "Country group", "Pakistan_Peer_Group": "Group",
         "Water_Stress_SDG642_Category": "Water stress level", "Water_Stress_Level": "Water stress level",
         "Country_Group": "Country group", "Country Years": "Number of country-years"}


# Resolve a 'Table.Column' or '[Measure]' string into a Power BI projection object
def projection(spec):
    if spec.startswith("["):
        table, prop, kind = "Country_Year", spec[1:-1], "Measure"
    else:
        table, prop = spec.split(".")
        kind = "Column"
    field = {kind: {"Expression": {"SourceRef": {"Entity": table}}, "Property": prop}}
    out = {"field": field, "queryRef": f"{table}.{prop}", "nativeQueryRef": prop}
    if prop in NAMES:
        out["displayName"] = NAMES[prop]
    return out


# Build a Power BI visual container JSON specification
def visual(kind, title, box, roles, sort=None, objects=None, sync=None, names=None):
    x, y, w, h = box
    state = {role: {"projections": [projection(s) for s in specs]} for role, specs in roles.items()}
    for role, content in state.items():
        for i, item in enumerate(content["projections"]):
            if role == "Category":
                item["active"] = i == 0
            if names and item["nativeQueryRef"] in names:
                item["displayName"] = names[item["nativeQueryRef"]]
    query = {"queryState": state}
    if sort:
        field, direction = sort
        query["sortDefinition"] = {"sort": [{"field": projection(field)["field"], "direction": direction}]}
    body = {"visualType": kind, "query": query, "drillFilterOtherVisuals": True}
    if objects:
        body["objects"] = objects
    if title:
        body["visualContainerObjects"] = {"title": [{"properties": {
            "show": literal("true"), "text": literal("'" + title.replace("'", "''") + "'"),
            "fontSize": literal("11D")}}]}
    if sync:
        body["syncGroup"] = {"groupName": sync, "fieldChanges": True, "filterChanges": True}
    return {"position": {"x": x, "y": y, "width": w, "height": h}, "visual": body}


def heading(text, box):
    x, y, w, h = box
    run = {"value": text, "textStyle": {"fontSize": "18pt", "fontWeight": "bold"}}
    return {"position": {"x": x, "y": y, "width": w, "height": h}, "visual": {
        "visualType": "textbox",
        "objects": {"general": [{"properties": {"paragraphs": [{"textRuns": [run]}]}}]}}}


def slicers():
    style = {"data": [{"properties": {"mode": literal("'Dropdown'")}}]}
    fields = [("Dim_Year.Year", "Year", 640), ("Dim_Country.Region_Group", "Region", 850),
              ("Dim_Country.Country_Name", "Country", 1060)]
    return [visual("slicer", None, (x, 6, 205, 62), {"Values": [f]}, objects=style, sync=name)
            for f, name, x in fields]


def card(title, box, measure):
    objects = {"categoryLabels": [{"properties": {"show": literal("false")}}],
               "labels": [{"properties": {"labelDisplayUnits": literal("1D"), "fontSize": literal("30D")}}]}
    return visual("card", title, box, {"Values": [measure]}, objects=objects)


def right_legend():
    return {"legend": [{"properties": {"position": literal("'Right'")}}]}


def log_x():
    return {"categoryAxis": [{"properties": {"logAxisScale": literal("true"), "axisScale": literal("'log'")}}]}


def lit_color(c):
    return {"solid": {"color": literal(f"'{c}'")}}


# Fixed color mapping per category so colors stay consistent across pages
def colored(column, colors, **extra):
    table, prop = column.split(".")
    points = [{"properties": {"fill": lit_color(c)}, "selector": {"data": [{"scopeId": {"Comparison": {
        "ComparisonKind": 0,
        "Left": {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": prop}},
        "Right": {"Literal": {"Value": f"'{v}'"}}}}}]}} for v, c in colors.items()]
    return {"dataPoint": points, **extra}


REGION = {"East Asia & Pacific": "#0072B2", "Europe & Central Asia": "#56B4E9", "Latin America": "#009E73",
          "Middle East & North Africa": "#E69F00", "North America": "#7F7F7F", "South Asia": "#D55E00",
          "Sub-Saharan Africa": "#CC79A7"}
SOURCES = {"Coal": "#3A3A3A", "Gas": "#8C8C8C", "Other fossil": "#C4C4C4", "Nuclear": "#CC79A7", "Hydro": "#0072B2",
           "Wind": "#56B4E9", "Solar": "#E69F00", "Bioenergy": "#009E73", "Other renewables": "#A6D96A"}
PEERS = {"Pakistan": "#D55E00", "Regional Peer": "#0072B2", "Global Comparison": "#8C8C8C"}
COUNTRY_GROUPS = {"Fossil exporters": "#E69F00", "Emerging": "#0072B2", "Hydro / renewable": "#009E73",
                  "High income": "#7F7F7F", "Not grouped": "#CC79A7"}


def labels():
    return {"labels": [{"properties": {"show": literal("true"), "labelDisplayUnits": literal("1D")}}]}


def legend(position):
    return {"legend": [{"properties": {"position": literal(f"'{position}'"), "showTitle": literal("false")}}]}


def with_tooltip(item):
    item["visual"].setdefault("visualContainerObjects", {})["visualTooltip"] = [{"properties": {
        "show": literal("true"), "type": literal("'Canvas'"), "section": literal("'countrytip'")}}]
    return item


def back_button(box):
    x, y, w, h = box
    return {"position": {"x": x, "y": y, "width": w, "height": h}, "visual": {
        "visualType": "actionButton",
        "objects": {"icon": [{"properties": {"shapeType": literal("'back'")}, "selector": {"id": "default"}}]},
        "visualContainerObjects": {"visualLink": [{"properties": {"show": literal("true"), "type": literal("'Back'")}}]}}}


def text_card(box, measure, size="20D"):
    objects = {"categoryLabels": [{"properties": {"show": literal("false")}}],
               "labels": [{"properties": {"fontSize": literal(size)}}]}
    return visual("card", None, box, {"Values": [measure]}, objects=objects)


def profile_page():
    return [back_button((10, 14, 40, 40)), heading("Country Profile", (60, 10, 300, 50)),
        text_card((370, 8, 400, 56), "[Selected Country]"),
        heading_small("Right-click a country on any page, then Drill through > Country Profile", (780, 16, 490, 40)),
        card("Electricity generation, latest year (TWh)", (10, 78, 310, 100), "[Generation Latest Year TWh]"),
        card("Renewable share, latest year (%)", (327, 78, 310, 100), "[Latest Renewable Share %]"),
        card("Water stress, latest year (%)", (644, 78, 310, 100), "[Latest Water Stress %]"),
        card("Wheat yield, latest year (kg/ha)", (961, 78, 309, 100), "[Latest Wheat Yield kg per ha]"),
        visual("columnChart", "Electricity by source over time (TWh)", (10, 186, 630, 262),
               {"Category": ["Dim_Year.Year"], "Series": ["Energy.Electricity_Source"], "Y": ["[Electricity by Source TWh]"]},
               objects=colored("Energy.Electricity_Source", SOURCES, **legend("Top"),
                               categoryAxis=[{"properties": {"axisType": literal("'Categorical'")}}])),
        visual("lineChart", "Water stress over time (%) - a flat line means one repeated estimate", (650, 186, 620, 262),
               {"Category": ["Dim_Year.Year"], "Y": ["[Water Stress %]"]}, objects=labels()),
        visual("lineChart", "Wheat yield over time (kg per hectare)", (10, 456, 630, 254),
               {"Category": ["Dim_Year.Year"], "Y": ["[Wheat Yield kg per ha]"]}),
        visual("clusteredColumnChart", "Imports and exports of 7 food and fuel items (billion USD)", (650, 456, 620, 254),
               {"Category": ["Dim_Year.Year"], "Y": ["[Imports Billion USD]", "[Exports Billion USD]"]},
               objects={**legend("Top"), "valueAxis": [{"properties": {"showAxisTitle": literal("false")}}]}),
    ]


def tooltip_page():
    return [text_card((0, 0, 320, 48), "[Selected Country]", "16D"),
        card("Renewable share (%)", (0, 50, 160, 76), "[Renewable Share %]"),
        card("Water stress (%)", (160, 50, 160, 76), "[Water Stress %]"),
        visual("lineChart", "Electricity generation (TWh)", (0, 130, 320, 110),
               {"Category": ["Dim_Year.Year"], "Y": ["[Generation TWh]"]}),
    ]


def heading_small(text, box):
    out = heading(text, box)
    out["visual"]["objects"]["general"][0]["properties"]["paragraphs"][0]["textRuns"][0]["textStyle"] = {"fontSize": "10pt"}
    return out


# Assemble the three main pages, drillthrough profile page, and tooltip page
def pages():
    overview = [heading("Corix: Overview of Electricity and Water", (10, 10, 620, 50)), *slicers(),
        card("Electricity generation in latest year (TWh)", (10, 78, 415, 100), "[Generation Latest Year TWh]"),
        card("Renewable share of electricity (%)", (432, 78, 415, 100), "[Renewable Share %]"),
        card("Median water stress (%), 2010-2022", (855, 78, 415, 100), "[Median Water Stress %]"),
        visual("lineChart", "How has electricity generation changed by region? (TWh)", (10, 186, 630, 260),
               {"Category": ["Dim_Year.Year"], "Series": ["Dim_Country.Region_Group"], "Y": ["[Generation TWh]"]},
               objects=colored("Dim_Country.Region_Group", REGION, **right_legend(), categoryAxis=[{"properties": {"start": literal("2010D"), "end": literal("2025D")}}])),
        with_tooltip(visual("clusteredBarChart", "Which countries have the most water stress? (%, Pakistan in orange)", (650, 186, 620, 524),
               {"Category": ["Dim_Country.Country_Name"], "Y": ["[Water Stress %]"]}, sort=("[Water Stress %]", "Descending"),
               objects=colored("Dim_Country.Country_Name", {"Pakistan": "#D55E00"}, **labels()))),
        with_tooltip(visual("azureMap", "Where is electricity produced? (bubble size = TWh)", (10, 454, 630, 256),
               {"Category": ["Dim_Country.Country_Name"], "Size": ["[Generation TWh]"]},
               objects={"bubbleLayer": [{"properties": {"minBubbleRadius": literal("3L"), "maxRadius": literal("18L"),
                                                        "bubbleRadius": literal("6L")}}]})),
    ]
    energy = [heading("Energy and Food", (10, 10, 620, 50)), *slicers(),
        visual("hundredPercentStackedBarChart", "What is each country's electricity mix?", (10, 78, 630, 380),
               {"Category": ["Dim_Country.Country_Name"], "Series": ["Energy.Electricity_Source"], "Y": ["[Electricity by Source TWh]"]}, objects=colored("Energy.Electricity_Source", SOURCES, **legend("Right"))),
        with_tooltip(visual("scatterChart", "Do more renewables mean less carbon per kWh?", (650, 78, 620, 380),
               {"Category": ["Dim_Country.Country_Name"], "Series": ["Dim_Country.Country_Group"],
                "X": ["[Renewable Share %]"], "Y": ["[Carbon Intensity g per kWh]"]},
               objects=colored("Dim_Country.Country_Group", COUNTRY_GROUPS, **legend("Top")))),
        visual("lineChart", "Wheat yield: Pakistan and peers (kg per hectare)", (10, 466, 630, 244),
               {"Category": ["Dim_Year.Year"], "Series": ["Dim_Country.Pakistan_Peer_Group"], "Y": ["[Wheat Yield kg per ha]"]},
               objects=colored("Dim_Country.Pakistan_Peer_Group", PEERS)),
        visual("clusteredColumnChart", "Total crop production, 2010-2024 (million tonnes)", (650, 466, 620, 244),
               {"Category": ["Food.Crop", "Dim_Country.Country_Name"], "Y": ["[Crop Production Million t]"]}, sort=("[Crop Production Million t]", "Descending")),
    ]
    trade = [heading("Water, Economy and Trade", (10, 10, 620, 50)), *slicers(),
        with_tooltip(visual("scatterChart", "Water stress (log scale) against GDP per person", (10, 78, 630, 300),
               {"Category": ["Dim_Country.Country_Name"], "Series": ["Dim_Country.Region_Group"],
                "X": ["[Water Stress %]"], "Y": ["[GDP per Person USD]"]}, objects=colored("Dim_Country.Region_Group", REGION, **log_x(), **legend("Right")))),
        visual("lineChart", "Trade in 7 food and fuel items, billion USD (2024-25 incomplete)", (650, 78, 620, 300),
               {"Category": ["Dim_Year.Year"], "Y": ["[Imports Billion USD]", "[Exports Billion USD]"]},
               objects={**legend("Top"), "valueAxis": [{"properties": {"showAxisTitle": literal("false")}}]}),
        with_tooltip(visual("clusteredBarChart", "Who sells more than they buy? Trade balance (billion USD)", (10, 386, 440, 324),
               {"Category": ["Dim_Country.Country_Name"], "Y": ["[Trade Balance Billion USD]"]},
               sort=("[Trade Balance Billion USD]", "Descending"), objects=labels())),
        visual("clusteredColumnChart", "How is water stress distributed? (country-years)", (456, 386, 270, 324),
               {"Category": ["Country_Year.Water_Stress_Level"], "Y": ["[Country Years]"]},
               sort=("Country_Year.Water_Stress_Level", "Ascending"), objects=labels()),
        visual("tableEx", "Pakistan compared with peers (averages)", (732, 386, 538, 324),
               {"Values": ["Dim_Country.Pakistan_Peer_Group", "[Water Stress %]", "[Wheat Yield kg per ha]",
                           "[Carbon Intensity g per kWh]", "[Renewable Share %]", "[GDP per Person USD]"]},
               objects={"columnHeaders": [{"properties": {"wordWrap": literal("true")}}],
                        "total": [{"properties": {"totals": literal("false")}}]},
               names={"Water Stress %": "Water %", "Wheat Yield kg per ha": "Wheat kg/ha",
                      "Carbon Intensity g per kWh": "gCO2/ kWh", "Renewable Share %": "Renew %",
                      "GDP per Person USD": "GDP/ person"}),
    ]
    return [("overview", "Overview", overview), ("energyfood", "Energy and Food", energy),
            ("watertrade", "Water, Economy and Trade", trade),
            ("profile", "Country Profile", profile_page()), ("countrytip", "Country tooltip", tooltip_page())]


# Emit PBIP, PBIR, and all page/visual JSON files under Corix.Report
def build_report():
    shutil.rmtree(REPORT / "definition", ignore_errors=True)
    write_json(HERE / "Corix.pbip", {"version": "1.0", "artifacts": [{"report": {"path": "Corix.Report"}}],
                                     "settings": {"enableAutoRecovery": True}})
    write_json(REPORT / "definition.pbir", {"version": "4.0", "datasetReference": {"byPath": {"path": "../Corix.SemanticModel"}}})
    d = REPORT / "definition"
    write_json(d / "version.json", {"$schema": f"{SCHEMA}/definition/versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
    write_json(d / "report.json", {
        "$schema": f"{SCHEMA}/definition/report/1.0.0/schema.json",
        "themeCollection": {"baseTheme": {"name": "CY24SU10", "reportVersionAtImport": "5.61", "type": "SharedResources"}},
        "layoutOptimization": "None"})
    all_pages = pages()
    write_json(d / "pages" / "pages.json", {
        "$schema": f"{SCHEMA}/definition/pagesMetadata/1.0.0/schema.json",
        "pageOrder": [p[0] for p in all_pages], "activePageName": all_pages[0][0]})
    for name, title, visuals in all_pages:
        folder = d / "pages" / name
        page = {"$schema": f"{SCHEMA}/definition/page/1.0.0/schema.json",
                "name": name, "displayName": title, "displayOption": "FitToPage", "height": 720, "width": 1280}
        if name == "profile":
            page["$schema"] = f"{SCHEMA}/definition/page/2.0.0/schema.json"
            column = {"Column": {"Expression": {"SourceRef": {"Entity": "Dim_Country"}}, "Property": "Country_Name"}}
            page["filterConfig"] = {"filters": [{
                "name": "profilecountry", "field": column, "type": "Categorical", "howCreated": "Drillthrough",
                "filter": {"Version": 2, "From": [{"Name": "d", "Entity": "Dim_Country", "Type": 0}], "Where": [{"Condition": {"In": {
                    "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": "Country_Name"}}],
                    "Values": [[{"Literal": {"Value": "'Pakistan'"}}]]}}}]}}]}
            page["pageBinding"] = {"name": "profilebinding", "type": "Drillthrough",
                                   "parameters": [{"name": "profileparam", "boundFilter": "profilecountry"}]}
        if name == "countrytip":
            page.update({"$schema": f"{SCHEMA}/definition/page/2.0.0/schema.json", "displayOption": "ActualSize",
                         "height": 240, "width": 320, "type": "Tooltip", "visibility": "HiddenInViewMode",
                         "pageBinding": {"name": "tipbinding", "type": "Tooltip"}})
        write_json(folder / "page.json", page)
        for i, item in enumerate(visuals):
            vname = f"{name}{i:02d}"
            item["position"].update(z=i, tabOrder=i)
            write_json(folder / "visuals" / vname / "visual.json", {
                "$schema": f"{SCHEMA}/definition/visualContainer/1.0.0/schema.json", "name": vname, **item})


if __name__ == "__main__":
    build_model()
    build_report()
    print("Built", HERE / "Corix.pbip")
