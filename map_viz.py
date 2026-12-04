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
## another addition here is that the tooltip informs what modern day country the meteorite has landed on
world = alt.topo_feature(
    "https://vega.github.io/vega-datasets/data/world-110m.json",
    "countries"
)

base = alt.Chart(world).mark_geoshape(
    fill = "lightgray", 
    stroke = "white")

## DARIA THIS IS WHAT NEEDS TO BE CHANGED
year_slider = alt.param(value = 2000, 
    bind = alt.binding_range(
        min = 860, 
        max = 2013, 
        step = 1, 
        name = "Year: ")
)


## MAKE SURE THIS WORKS WITH THE NEW YEAR SLIDER OR REMOVE AND CHOOSE A REASONABLE INTERVAL 
interval_dropdown = alt.param(
    value = 5, 
    bind = alt.binding_select(options = [1, 5, 10], 
                              name = "Years Interval: ")
)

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

# select country interaction
country_selection = alt.selection_point(
    fields = ['Country'],
    name = 'CountrySelection',
    empty = True,
    clear = 'dblclick'
)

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
    ), opacity=alt.condition(
    country_selection,
    alt.value(1),
    alt.value(0.25))
    ),
    tooltip=[
        alt.Tooltip("name:N", title="Meteorite Name"),
        alt.Tooltip("Country:N", title="Country Found"),
        alt.Tooltip("mass_label:N", title="Mass"),
        alt.Tooltip("year:Q", title="Year Landed")
    ]
).transform_filter(
    (alt.datum.year >= year_slider - interval_dropdown - 1) &
    (alt.datum.year <= year_slider)
).add_params(country_selection)

# mass histogram
mass_histogram = alt.Chart(df).transform_calculate(
    converted_mass="datum[mass_unit]"
).transform_filter(
    (alt.datum.year >= year_slider - interval_dropdown - 1) &
    (alt.datum.year <= year_slider)
).transform_filter(
    country_selection
).mark_bar(
    color="steelblue",
    opacity=0.8
).encode(
    x=alt.X(
        "converted_mass:Q",
        bin=alt.Bin(maxbins=30),
        title="Meteorite Mass"
    ),
    y=alt.Y(
        "count():Q",
        title="Number of Meteorites"
    ),
    tooltip=[
        alt.Tooltip("count():Q", title="Number of Meteorites"),
        alt.Tooltip("converted_mass:Q", title="Mass Range")
    ]
).properties(
    width=1200,
    height=300,
    title="Distribution of Meteorite Masses"
)

map_chart = (base + data_points).project(
    type = "equalEarth").properties(
    width = 1200, 
    height = 650,
    title = alt.Title("Meteorite Landings Across the Globe", fontSize=20), 
    padding={"left": 10, "right": 240, "top": 40, "bottom": 10},
    autosize="none").add_params(year_slider, interval_dropdown, mass_unit)

# chart = alt.vconcat(
#     map_chart,
#     mass_histogram
# ).add_params(
#     year_slider,
#     interval_dropdown,
#     mass_unit,
#     country_selection
# ).resolve_scale(
#     color="independent"
# )

# Display the visualization in Streamlit
st.altair_chart(map_chart,width="content", theme=None)
st.altair_chart(mass_histogram,width="content", theme=None)

## Trying this 
# import streamlit.components.v1 as components

# components.html(
#     chart.to_html(),
#     height=900,
#     scrolling=True
# )
