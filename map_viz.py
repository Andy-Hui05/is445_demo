import pandas as pd 
import geopandas as gpd
import os
import altair as alt
import streamlit as st
from pathlib import Path

st.set_page_config(layout="wide")
st.title('Streamlit App for IS445: Final Project 3.1')
st.write("TESTING: 2")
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
    )
    ),
    tooltip=[
        alt.Tooltip("name:N", title="Meteorite Name"),
        alt.Tooltip("mass_label:N", title="Mass"),
        alt.Tooltip("year:Q", title="Year Landed")
    ]
).transform_filter(
    (alt.datum.year >= year_slider - interval_dropdown - 1) &
    (alt.datum.year <= year_slider)
)


chart = (base + data_points).project(
    type = "equalEarth").properties(
    width = 1200, 
    height = 650,
    title = alt.Title("Meteorite Landings Across the Globe", fontSize=20), 
    padding={"left": 10, "right": 240, "top": 40, "bottom": 10},
    autosize="none").add_params(year_slider, interval_dropdown, mass_unit)

# Display the visualization in Streamlit
st.altair_chart(chart,width="content", theme=None)

st.altair_chart(base.project(type="equalEarth").properties(width=800, height=400))
simple = (
    base + alt.Chart(df).mark_circle(size=40).encode(
        latitude="reclat:Q", longitude="reclong:Q"
    )
).project(type="equalEarth").properties(width=800, height=400)


## Trying this 
import streamlit.components.v1 as components

components.html(
    chart.to_html(),
    height=900,
    scrolling=True
)






# ## Basic visualization of top 10 recclass
# recclass_count = df["recclass"].value_counts()

# import pandas as pd
# import altair as alt
# from vega_datasets import data

# countries = alt.topo_feature(data.world_110m.url, 'countries')

# alt.data_transformers.enable("vegafusion")

# df = pd.read_csv('Meteorite_Landings.csv')

# # correcting one typo in data observation
# df.loc[df["id"] == 57150, "year"] = 2010.0

# #Find the top10
# top10_recclass = recclass_count.head(10)
#     # top10_recclass - does it work?
# #Aggregate the other recclass into their own category
# other_recclass =  recclass_count.sum() - top10_recclass.sum()
#     # other_recclass  - does it work? It should be 45716 - 35868

# #Now put them Together
# combined = pd.concat([top10_recclass, pd.Series({"Other": other_recclass})])

# # Turn into a df, make sure tho note that other contains 456 classifications
# recclass_df = combined.reset_index()
# recclass_df.columns = ["newclass", "count"]
# recclass_df["Classifications"] = [1] * 10 + [len(recclass_count) - 10]

# df['newclass'] = df['recclass'].where(
#     df['recclass'].isin(recclass_df['newclass']),
#     'Other'
# )

# #interactivity to save selection for plotting lat/long
# selection = alt.selection_point(
#     fields = ['newclass'],
#     on = 'click',
#     empty = True
# )

# ##Yearly slider widget

# max_year = alt.param(name='max_year', value=2013,
#     bind=alt.binding_range(min=1800, max=2013, step=1, name='Show meteorites found up to year: '))

# #adding table one row so slider stops on each year
# year_table = pd.DataFrame({'year': list(range(1800, 2014))})

# #for altair: to remember what dot is on the slider
# slider = alt.selection_point(name='slider', fields=['year'], nearest=True, clear=False,
#     value=[{'year': 2013}], on='mousedown, [mousedown, mouseup] > mousemove')

# #to define years that can be selected
# YEAR = "(isDefined(slider.year) ? slider.year[0] : 2013)"

# #Slider line
# track = alt.Chart(pd.DataFrame({'start': [1800], 'end': [2013]})).mark_rule(strokeWidth=6).encode(x=alt.X('start:Q', scale=alt.Scale(domain=[1790, 2023]), axis=None), x2='end:Q')

# #marks and year labels, one for every 20 years

# tick_years = pd.DataFrame({'year': list(range(1800, 2013, 20)) + [2013]})
# ticks = alt.Chart(tick_years).mark_tick(thickness=2, size=20, color='#555').encode(x='year:Q')
# tick_labels = alt.Chart(tick_years).mark_text(dy=22, fontSize=14).encode(
#     x='year:Q', text=alt.Text('year:Q', format='d'))

# #dot for selection

# dot = alt.Chart(year_table).transform_filter(slider).mark_circle(
#     size=330, color='#1f5fbf', stroke='white', strokeWidth=2).encode(x='year:Q')

# #catching mouse to the year mark
# catcher = alt.Chart(year_table).mark_circle(opacity=0.01, size=900, color='white').encode(
#     x='year:Q').add_params(slider)

# #composing everything together for slider
# year_slider=(track+ticks+tick_labels+dot+catcher).properties(
#     width=1000, 
#     height=80, 
#     title='Drag the dot: the map shows meteorites found up to the year you choose'
# )


# #Build the Chart, note how "other" is made of 456 categories
# classHist = alt.Chart(recclass_df).mark_bar().encode( # Make the chart a bit bigger, currently kinda small
#     x = alt.X('newclass:N', sort=list(recclass_df["newclass"])),
#     y = alt.Y('count:Q', title="Number of meteorites"),
#     color = 'newclass:N', #Real Color Palette TBD
#     tooltip=[
#         alt.Tooltip("newclass:N", title="Class"),
#         alt.Tooltip("count:Q", title="Number of meteorites", format=","),
#         alt.Tooltip("Classifications:Q", title="Aggregated # of Classifications"),
#     ],
# ).properties(width = 400, height = 300, title = 'Number of meteorites by type').add_params(selection)

# # This will help fix the vegafusion error
# alt.data_transformers.enable("default", max_rows=None)

# background = alt.Chart(countries).mark_geoshape(
#     fill='lightgray',
#     stroke='white'
# ).project(
#     "equirectangular"
# ).properties(
#     width=800,
#     height=500,
#     title = 'Geographic distribution of meteorite landings'
# )

# meteorites = alt.Chart(df).transform_filter(selection).transform_filter(f"isValid(datum.year) && datum.year <= {YEAR}").mark_circle().encode(
#     longitude = 'reclong:Q',
#     latitude = 'reclat:Q',
#     size = alt.Size('mass (g):Q'),
#     color = 'recclass:N',
#     tooltip = ['name:N', 'id:Q', 'year:Q']
# )

# filter_df = df[df['mass (g)'] < 1000]

# masses = alt.Chart(filter_df).transform_filter(selection).mark_bar().encode(
#     x = alt.X('mass (g):Q', bin = True),
#     y = alt.Y('count()', title="Number of meteorites").scale(type = 'log')
# ).properties(width = 400, height = 300, title = 'Mass distribution of selected meteorite type')

# dashboard = alt.vconcat(alt.hconcat(classHist, masses), background+meteorites, year_slider)
# st.altair_chart(dashboard)
