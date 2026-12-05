import pandas as pd 
import geopandas as gpd
import os
import math
import re
import altair as alt
import streamlit as st
from pathlib import Path

alt.data_transformers.disable_max_rows()

DATA = Path(__file__).parent
meteorites = pd.read_csv(DATA / "Meteorite_Landings.csv")

# fixing a typo error for the year of one of the meteorites
meteorites.loc[meteorites["id"] == 57150, "year"] = 2010.0

#filtering down to only the ones that have been observed when at the time of landing
df = meteorites[meteorites["fall"] == "Fell"]

# removing the observations that have null values for weight or lat / long
df = df.dropna()

# Augmenting the dataset with the country they have been found on based on Lat and Long -> Contextual dataset
b = pd.read_csv(DATA / "world_country_boundaries.csv")
borders = gpd.GeoDataFrame(b[['country', 'continent']],
    geometry=gpd.GeoSeries.from_wkt(b.boundary_wkt), crs='EPSG:4326')
borders['geometry'] = borders.geometry.make_valid()

df = df.dropna(subset=['reclat', 'reclong'])
df = df[((df.reclat != 0) | (df.reclong != 0)) & df.reclong.between(-180, 180)]
points = gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df.reclong, df.reclat), crs='EPSG:4326')

# keep a country only if the point is inside its border
matched = gpd.sjoin(points, borders, how='left', predicate='intersects')
matched = matched.drop_duplicates('id')
matched['country'] = matched['country'].fillna('Outside all borders')

df["Country"] = matched["country"]

## adding different weight scale options to the dataset so that users can have access to different options for display\
df["g"] = df["mass (g)"]
df["kg"] = df["mass (g)"] / 1000
df["lb"] = df["mass (g)"] / 453.59237

## sorting the detailed meteorite classes into 5 plain-language materials; used for the map colours and the 3 numbers under the map
MATERIALS = ["Chondrite", "Achondrite", "Iron", "Stony-iron", "Other"]
MATERIAL_COLORS = ["#4477aa", "#ee6677", "#228833", "#ccbb44", "#999999"]  # categorical, colour-blind friendly
material_scale = alt.Scale(domain=MATERIALS, range=MATERIAL_COLORS)

def material_family(code):
    code = str(code)
    if code.startswith(("Iron", "Relict iron", "Relict Iron")):
        return "Iron"
    if code.startswith(("Pallasite", "Mesosiderite")):
        return "Stony-iron"
    if code.startswith(("Acapulcoite", "Angrite", "Aubrite", "Brachinite", "Diogenite", "Eucrite", "Howardite",
                        "Lodranite", "Lunar", "Martian", "Ureilite", "Winonaite", "Enst")):
        return "Achondrite"
    if re.match(r"^(Relict (OC|H|L|LL)|Chondrite|OC|LL|L|H|CI|CM|CO|CV|CK|CR|CH|CB|C|EH|EL|E|R|K)(?![a-z])", code):
        return "Chondrite"
    return "Other"

df["material"] = df["recclass"].map(material_family)

## MAIN CHART CODE
# select country interaction <- MAKE THIS ACTUALLY WORK WHEN YOU CLICK ON THE MAIN MAP CHART
country_selection = alt.selection_point(
    fields = ['Country'],
    name = 'CountrySelection',
    empty = True,
    clear = 'dblclick'
)

## another addition here is that the tooltip informs what modern day country the meteorite has landed on
world = alt.topo_feature(
    "https://vega.github.io/vega-datasets/data/world-110m.json",
    "countries"
)

DASH_W = 1200  # width of every chart in the dashboard, so the map, numbers and charts line up

## YEAR SLIDER (adapted from our Part 2 dashboard): a drag-the-dot slider built from small layered charts
# one row for every year the dot can stop on, 1800 to 2013 (meteorites from before 1800 are always shown)
year_table = pd.DataFrame({"year": list(range(1800, 2014))})

# remembers which year the dot is on; nearest = snaps to the closest year; the dot starts at 2013 (all meteorites)
slider = alt.selection_point(name="slider", fields=["year"], nearest=True, clear=False,
    value=[{"year": 2013}], on="mousedown, [mousedown, mouseup] > mousemove")

# short formula that reads the chosen year; the map and the mass histogram use it in their filters
YEAR = "(isDefined(slider.year) ? slider.year[0] : 2013)"

track = alt.Chart(pd.DataFrame({"start": [1800], "end": [2013]})).mark_rule(
    strokeWidth=6, color="#d0d7de", strokeCap="round").encode(
    x=alt.X("start:Q", scale=alt.Scale(domain=[1790, 2023]), axis=None), x2="end:Q")

tick_years = pd.DataFrame({"year": list(range(1800, 2013, 20)) + [2013]})
ticks = alt.Chart(tick_years).mark_tick(thickness=2, size=20, color="#555").encode(x="year:Q")
tick_labels = alt.Chart(tick_years).mark_text(dy=22, fontSize=14).encode(
    x="year:Q", text=alt.Text("year:Q", format="d"))

dot = alt.Chart(year_table).transform_filter(slider).mark_circle(
    size=330, color="#1f5fbf", stroke="white", strokeWidth=2).encode(x="year:Q")
dot_label = alt.Chart(year_table).transform_filter(slider).transform_calculate(
    words="'Up to ' + datum.year").mark_text(
    dy=-24, fontSize=16, fontWeight="bold", color="#1f5fbf").encode(x="year:Q", text="words:N")

# almost invisible dots on top that catch the mouse (this is where the selection is attached)
catcher = alt.Chart(year_table).mark_circle(opacity=0.01, size=900, color="white").encode(
    x="year:Q").add_params(slider)

def make_slider(title):
    # every copy shares the same "slider" selection, so moving one moves them all
    catcher_copy = alt.Chart(year_table).mark_circle(opacity=0.01, size=900, color="white").encode(
        x="year:Q").add_params(slider)
    return (track + ticks + tick_labels + dot + dot_label + catcher_copy).properties(
        width=DASH_W, height=90, title=alt.Title(title, fontSize=18))

year_slider_chart = make_slider("Drag the dot to pick a year: everything below shows meteorites seen falling up to that year")
slider_countries = make_slider("Drag the dot to change the year for the countries")
slider_materials = make_slider("Drag the dot to change the year for the materials")

# adding dropdown that will allow users to select which weight scale they want to view the graph in -> default is the original grams
mass_unit = alt.param(
    name="mass_unit",
    value="g",
    bind=alt.binding_select(
        options=["g", "kg", "lb"],
        labels=["Grams", "Kilograms", "Pounds"],
        name="Mass Unit: "
    )
)

# world map base
base = alt.Chart(world).mark_geoshape(
    fill = "lightgray", 
    stroke = "white")

# this data points was updated to allow users to select the weight scale of their choice and the original grams may not be intutive to everyone
data_points = alt.Chart(df).mark_circle(size=50).transform_calculate(
    converted_mass="datum[mass_unit]"
).transform_calculate(
    # controlling the sig figs for the mass
    mass_label="format(datum.converted_mass, ',.4~g') + ' ' + mass_unit"
).encode(
    latitude="reclat:Q",
    longitude="reclong:Q",
    color=alt.Color(
        "converted_mass:Q",
        scale=alt.Scale(type="sqrt", scheme="reds"),
        title="Meteorite Mass",
        legend=alt.Legend(
         labelExpr="""
         if(isFinite(datum.value),
            datum.label + ' ' + mass_unit,
            'No recorded landings')
         """,
        # the orientation/direction was changed because the vertical bar would result in the message being cut off from the display
        orient="none",
        legendX=1220,
        legendY=120,
        titleAnchor="start",  
    )),
    tooltip=[
        alt.Tooltip("name:N", title="Meteorite Name"),
        alt.Tooltip("Country:N", title="Country Found"),
        alt.Tooltip("mass_label:N", title="Mass"),
        alt.Tooltip("year:Q", title="Year Landed")
    ]
).transform_filter(
    f"isValid(datum.year) && datum.year <= {YEAR}"
)

map_chart = (base + data_points).project(
    type = "equalEarth").properties(
    width = DASH_W,
    height = 620,
    title = alt.Title("Meteorite Landings Across the Globe", subtitle="Only meteorites that were seen falling", fontSize=20, subtitleFontSize=15)
).add_params(mass_unit, country_selection)

# THE NUMBER UNDER THE SLIDER: how many meteorites are shown (follows the year slider)
STAT_W = DASH_W
BIG = dict(fontSize=40, fontWeight="bold", align="center")
in_year = f"isValid(datum.year) && datum.year <= {YEAR}"

def stat_card(value_chart, caption):
    label = alt.Chart(pd.DataFrame({"t": [caption]})).mark_text(fontSize=17, color="#555", align="center").encode(
        text="t:N", x=alt.value(STAT_W / 2), y=alt.value(82))
    return (value_chart + label).properties(width=STAT_W, height=100)

count_card = stat_card(
    alt.Chart(df).transform_filter(in_year).transform_aggregate(n="count()").mark_text(color="#1f5fbf", **BIG).encode(
        text=alt.Text("n:Q", format=",d"), x=alt.value(STAT_W / 2), y=alt.value(38)),
    "meteorites shown")

stats_row = count_card

def section_title(text, lines):
    return alt.Title(text, subtitle=lines, anchor="start", fontSize=20, subtitleFontSize=15, subtitleColor="#444", offset=8)

# CONTEXT VISUALIZATION 4: HOW HEAVY IS THAT? three meteorites compared with everyday things
NICKEL_KG = 0.005   # a US five-cent coin weighs 5 grams (US Mint)
CAR_KG = 2000       # an average new US car is about 4,300 lb, rounded to 2,000 kg (EPA Automotive Trends Report)

def pick_row(name, unit, unit_kg):
    r = df[df["name"] == name].iloc[0]
    kg = r["kg"]
    count = kg / unit_kg
    mass_text = f"{kg * 1000:,.0f} grams" if kg < 1 else f"{kg:,.0f} kilograms"
    num = f"{count:,.1f}".rstrip("0").rstrip(".")
    word = {"nickel": "coin"}.get(unit, unit)
    plural = word if round(count, 1) == 1 else word + "s"
    return dict(who=name, unit=unit, count=count, mass_text=mass_text,
                headline=f"{name} weighs about {mass_text}",
                sub=f"That is about {num} {plural}. Seen falling in {r['Country']} in {int(r['year'])}.")

picks = [pick_row("Aachen", "nickel", NICKEL_KG), pick_row("Allende", "car", CAR_KG), pick_row("Sikhote-Alin", "car", CAR_KG)]
PER_ROW = 10
pic_rows = []
for p_ in picks:
    n = math.ceil(p_["count"] - 1e-9)
    for i in range(n):
        share = 1.0 if i < n - 1 else p_["count"] - (n - 1)
        pic_rows.append(dict(who=p_["who"], unit=p_["unit"], x=i % PER_ROW, y=i // PER_ROW, share=share,
                             part="whole" if share > 0.999 else f"{share:.0%} of one {'coin' if p_['unit'] == 'nickel' else p_['unit']}"))
pic_df = pd.DataFrame(pic_rows)
head_df = pd.DataFrame(picks)[["who", "headline", "sub"]]

pick_who = alt.param(name="pick_who", value=picks[1]["who"], bind=alt.binding_radio(
    options=[p_["who"] for p_ in picks],
    labels=[f"{p_['who']} ({p_['mass_text']})" for p_ in picks], name="Pick a meteorite: "))
only_pick = "datum.who === pick_who"

heads = alt.Chart(head_df).transform_filter(only_pick)
head_text = heads.mark_text(align="left", fontSize=24, fontWeight="bold", color="#222").encode(text="headline:N", x=alt.value(0), y=alt.value(20))
sub_text = heads.mark_text(align="left", fontSize=17, color="#444").encode(text="sub:N", x=alt.value(0), y=alt.value(52))
heading_layer = (head_text + sub_text).properties(width=DASH_W, height=64)

x_pos = alt.X("x:O", axis=None, scale=alt.Scale(domain=list(range(PER_ROW)), paddingOuter=0.3))
y_pos = alt.Y("y:O", axis=None, scale=alt.Scale(domain=[0, 1]))
tip = [alt.Tooltip("who:N", title="Meteorite"), alt.Tooltip("part:N", title="Amount")]
coins = alt.Chart(pic_df).transform_filter(only_pick).transform_filter("datum.unit === 'nickel'").mark_circle(
    color=MATERIAL_COLORS[0], opacity=0.9, stroke="white", strokeWidth=2).encode(
    x=x_pos, y=y_pos, size=alt.Size("share:Q", scale=alt.Scale(domain=[0, 1], range=[0, 4200]), legend=None), tooltip=tip
).add_params(pick_who)
cars = alt.Chart(pic_df).transform_filter(only_pick).transform_filter("datum.unit === 'car'").mark_text(baseline="middle").encode(
    x=x_pos, y=y_pos, text=alt.value("🚗"), size=alt.Size("share:Q", scale=alt.Scale(domain=[0, 1], range=[0, 64]), legend=None), tooltip=tip)
pictures = alt.layer(coins, cars).resolve_scale(size="independent").properties(width=DASH_W, height=190)

weight_compare = alt.vconcat(heading_layer, pictures, spacing=0).properties(title=section_title(
    "How heavy is that? Three meteorites, from a coin to a truck load", [
    "Numbers like 23,000 kilograms are hard to picture. Pick a meteorite below the charts to weigh it against something familiar.",
    "Each picture is one coin (a US nickel, 5 grams) or one average car (about 2,000 kilograms). A smaller picture at the end means part of one."]))

# CONTEXT VISUALIZATION 2: BROAD CLASS HISTOGRAM
# regex for all the categories
df['Stony-iron'] = df['recclass'].str.extract(r'(Pallasite|Mesosiderite)').notna()
df['Iron'] = df['recclass'].str.extract(r'(Iron|Relict\sIron)').notna()
df['Achondrite'] = df['recclass'].str.extract(r'(Acapulcoite|Angrite|Aubrite|Brachinite|Diogenite|Enst|Eucrite|Howardite|Lodranite|Lunar|Martian|Ureilite|Winonaite)').notna()
df['Chondrite'] = df['recclass'].str.extract(r'([CEHKLR]|OC|Relict\sH|Relict\sOC)').notna()

# need to correct Chondrite since the single character codes also end up matching on the other categories
df['Chondrite'] = (df['Chondrite']) & (df['Chondrite'] ^ df['Achondrite'])
df['Chondrite'] = (df['Chondrite']) & (df['Chondrite'] ^ df['Iron'])
df['Chondrite'] = (df['Chondrite']) & (df['Chondrite'] ^ df['Stony-iron'])

# create 'Other' category for all unmatched meteorites
df['Other'] = -(df['Stony-iron'] + df['Iron'] + df['Achondrite'] + df['Chondrite'])

melted = df[['Chondrite', 'Achondrite', 'Iron', 'Stony-iron', 'Other']].melt()
broad_counts = melted.groupby(['variable', 'value']).size().reset_index()
broad_class = broad_counts[broad_counts['value']].rename(columns = {0: 'count'})

# plain (linear) y axis with clean ticks; the count is written on top of every bar so the small bars can still be read
material_counts = alt.Chart(df).transform_filter(in_year).transform_aggregate(count="count()", groupby=["material"])
material_x = alt.X("material:N", sort=MATERIALS, title="Material", axis=alt.Axis(labelAngle=0, labelFontSize=14, titleFontSize=15))
material_y = alt.Y("count:Q", title="Number of meteorites", scale=alt.Scale(domain=[0, 1000]),
                   axis=alt.Axis(values=[0, 200, 400, 600, 800, 1000], format=",d", labelFontSize=14, titleFontSize=15))
material_bars = material_counts.mark_bar().encode(
    x=material_x, y=material_y,
    color=alt.Color("material:N", scale=material_scale, legend=None),
    tooltip=[
        alt.Tooltip("material:N", title="Material"),
        alt.Tooltip("count:Q", title="Number of meteorites", format=","),
    ])
material_labels = material_counts.mark_text(dy=-9, fontSize=15, fontWeight="bold").encode(
    x=material_x, y=material_y, text=alt.Text("count:Q", format=","))
class_histogram = alt.layer(material_bars, material_labels).properties(width=DASH_W, height=300, title=section_title("Meteorites by Material", [
    "What are meteorites made of? Most are chondrites, stony rock left over from when the planets formed.",
    "Achondrites are stony rock that melted once, iron meteorites are solid metal, and stony-iron is a mix of both. The bars follow the year slider."]))

# CONTEXT VISUALIZATION 1: Histogram of Meteorite Landings by Country (shown first)
top20 = (
    df[df["Country"] != "Outside all borders"]["Country"]
    .value_counts()
    .head(20)
    .index.tolist()
)

country_bar = alt.Chart(df).transform_filter(
    f"isValid(datum.year) && datum.year <= {YEAR}"
).transform_filter(
    alt.FieldOneOfPredicate(field="Country", oneOf=top20)
).mark_bar().encode(
    x=alt.X("Country:N", sort="-y", title=None, axis=alt.Axis(labelAngle=-45)),
    y=alt.Y("count():Q", title="Number of Meteorites"),
    color=alt.condition(country_selection, alt.value("steelblue"), alt.value("lightgray")),
    tooltip=[
        alt.Tooltip("Country:N", title="Country"),
        alt.Tooltip("count():Q", title="Number of Meteorites", format=","),
    ]
).add_params(
country_selection
).properties(
    width=DASH_W,
    height=300,
    title=section_title("Top 20 Countries with the most Meteorite Landings", [
        "Which countries have the most meteorites? Each bar is one country. Drag the year slider at the top to see how the ranking changes.",
        "Click a bar to highlight a country, and double-click to clear."])
)  

# PUTTING PLOTS TOGETHER AND ACTUALLY SHOWING THEM
chart = alt.vconcat(
    year_slider_chart,
    stats_row,
    map_chart
).resolve_legend(color="independent", size="independent")

chart2 = alt.vconcat(
    slider_countries,
    country_bar,
    slider_materials,
).resolve_legend(color="independent", size="independent")

chart3 = alt.vconcat(
    class_histogram,
    weight_compare
).resolve_legend(color="independent", size="independent")

st.title(" Pieces of the Sky")
st.write("Group: Ananya Kavatekar, Andy Hui, Daria Meshcheriakova, George Lu")

st.write("Those pieces of the sky are meteorites, rocks which have survived the fall from space to end up on Earth. As they fall, they form fireballs in the sky called meteors, "
         "but only the rock which lands on the ground is the actual meteorite. In some cases, these rocks even come from as nearby as the Moon and Mars. Over the years, The Meteoritical Society has documented 45,716 such meteorites, "
         "and the list has been made available from NASA’s open data portal. This article uses that list to ask a few simple questions: where on Earth do we find them? What are they made of? And how much do they weigh compared to the things we all know?"
         "Let's start our spatial exploration with a map with meteorite landings defined by country, quantity, and weight. Going forward, we will closely look at what the countries that have the most meteorite landings are, what the materials these meteorites are made of, and what their mass is.")

st.altair_chart(chart, use_container_width=False)

st.title("Map of Meteorite Landings: Country, Weight, Type, and Count")
st.write("Use the year slider to travel through time and the type buttons to pick a kind of meteorite. "
         "Each dot is one meteorite, and bigger dots are heavier ones. Notice that the dots are not spread evenly. "
         "Each dot is a rock someone found and wrote down, not a rock that fell there, so a map of dots is really a map "
         "of where people were looking.")

st.altair_chart(chart2, use_container_width=False)

#st.title("Top 20 Countries with the most Meteorite Landings")
#st.write("")

st.altair_chart(chart3, use_container_width=False)

st.title("Meteorites by Material")
st.write("Most meteorites are small. Half weigh under 33 grams (hold a few coins in your hand), "
         "two thirds weigh under 100 grams, and only about 3% weigh more than 10 kilograms. "
         "Over 9 in 10 are the stony kind we call chondrites. Iron meteorites are different: they are heavy lumps of metal, "
         "and the five biggest on record are all iron, led by Hoba in Namibia at about 60,000 kg.")

st.title("Citations:")
st.write("1. Natural Earth. (2026). Admin 0 – countries (1:50m scale) [Data set]."
         "Link: https://www.naturalearthdata.com/downloads/50m-cultural-vectors/50m-admin-0-countries/"

         "2. United States Environmental Protection Agency. (2026). The 2025 EPA automotive trends report. https://www.epa.gov/system/files/documents/2026-02/420r26001.pdf"

         "3. United States Mint. (2026, December 4). Coin specifications. https://www.usmint.gov/learn/coins-and-medals/circulating-coins/coin-specifications#accordion-3127aa5d11-item-479db47e12"

        "4. Weisberg, M. K., McCoy, T. J., & Krot, A. N. (2006). Systematics and evaluation of meteorite classification. In Lauretta, D. S. & McSween, H. Y. Jr. (Eds.), Meteorites and the Early Solar System II. (pp. 19–52). University of Arizona Press. Link: https://web.pdx.edu/~ruzickaa/meteorites/papers/WeisbergEtal2006-classification.pdf")
