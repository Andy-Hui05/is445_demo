import pandas as pd 
import geopandas as gpd
import os
import altair as alt
import streamlit as st
from pathlib import Path

st.set_page_config(layout="wide")
st.title('Streamlit App for IS445: Final Project 3.1')
st.write("TESTING: 3")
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

year_slider_chart = (track + ticks + tick_labels + dot + dot_label + catcher).properties(
    width=1000, height=90,
    title=alt.Title("Drag the dot to pick a year: the map and the mass chart show meteorites up to that year", fontSize=16))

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
    width = 1000, 
    height = 650,
    title = alt.Title("Meteorite Landings Across the Globe", fontSize=20)
).add_params(mass_unit, country_selection)

# CONTEXT VISUALIZATION 1: MASS HISTOGRAM
mass_histogram = alt.Chart(df).transform_calculate(
    converted_mass="datum[mass_unit]"
).transform_filter(
    f"datum.year <= {YEAR}"
).transform_filter(
    alt.datum.converted_mass <= 1000
).transform_filter(
    country_selection
).mark_bar(
    color="steelblue",
    opacity=0.8
).encode(
    x=alt.X(
        "converted_mass:Q",
        bin=alt.Bin(maxbins = 30),
        title="Meteorite Mass"
    ),
    y=alt.Y(
        "count():Q",
        title="Number of Meteorites"
    ),
    tooltip=[
        alt.Tooltip("count():Q", title="Number of Meteorites"),
        alt.Tooltip("converted_mass:Q", title="Mass")
    ]
).properties(
    width=800,
    height=300,
    title="Distribution of Meteorite Masses"
)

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

class_histogram = alt.Chart(broad_class).mark_bar().encode(
    x = alt.X('variable:N', sort = list(broad_class['variable'])),
    y = alt.Y('count:Q', title = 'Class count').scale(type = 'symlog'),
    color = 'variable:N',
    tooltip=[
           alt.Tooltip("variable:N", title="Class"),
           alt.Tooltip("count:Q", title="Number of meteorites", format=","),
    ],
).properties(width = 200, height = 400)

# CONTEXT VISUALIZATION 3: Histogram of Meteorite Landings by Country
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
    width=1000,
    height=300,
    title="Top 20 Countries with the most Meteorite Landings"
)  

# PUTTING PLOTS TOGETHER AND ACTUALLY SHOWING THEM
chart = alt.vconcat(
    map_chart,
    year_slider_chart,
    alt.hconcat(mass_histogram, class_histogram),
    country_bar
)
import streamlit.components.v1 as components

components.html(
    chart.to_html(),
    height=1800,
    scrolling=True
)
