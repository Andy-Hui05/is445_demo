# INSTRUCTIONS:
# 1. Open a "Terminal" by: View --> Terminal OR just the "Terminal" through the hamburger menu
# 2. run in terminal with: streamlit run streamlit_app.py
# 3. click the "Open in Browser" link that pops up OR click on "Ports" and copy the URL
# 4. Open a Simple Browswer with View --> Command Palette --> Simple Browser: Show
# 5. use the URL from prior steps as intput into this simple browser

import streamlit as st
import altair as alt
import streamlit.components.v1 as components

from map_viz import chart as meteorite_map

st.set_page_config(layout="wide")

st.title("Streamlit App for IS445: Final Project 3.1")

st.write("TESTING: Running updated final project file")

# METEORITE MAP
components.html(
    meteorite_map.to_html(),
    height=950,
    scrolling=True
)

st.write("TESTING: Finished rendering map")
#--------TITLES-------------
st.set_page_config(layout="wide")
st.title('Streamlit App for IS445: Final Project 3.1')
st.write("TEST: Running updated final project file")

st.text("The URL for this app is: https://ahui8-is445-final.streamlit.app/")
st.text("The URL for its GitHub repo is: https://github.com/Andy-Hui05/is445_demo")

source = "insert csv file path here"

#-----METEORITE MAP-----------
st.altair_chart(meteorite_map, width="content", theme=None)


#-------COLOR SCALE----------
scale = alt.Scale(
    domain = ["In Use", "Abandon", "In Progress"],
    range = ["#1f77b4", "#e7ba52", "#9467bd"],
)
color = alt.Color("Bldg Status:N", scale=scale)
#------INTERACTIVITY----------
# We create two selections:
# - a brush that is active on the top panel
brush = alt.selection_interval(encodings=["x"])
# - a multi-click that is active on the bottom panel
click = alt.selection_point(encodings=["y"])
leg = alt.selection_point(fields=["Bldg Status"], bind="legend")
#-----PLOT 1-----------
points = (
    alt.Chart(source)
    .mark_circle(opacity = 0.6)
    .encode(
        alt.X("Year Constructed:Q", title = "Year Constructed", scale = alt.Scale(zero=False), axis = alt.Axis(format="d")),
        alt.Y(
            "Square Footage:Q",
            title="Square Footage (sq ft)",
            scale=alt.Scale(type = "log", domain=[5, 1500000]),
            axis=alt.Axis(values = [10, 100, 1000, 10000, 100000, 1000000]),
        ),
        color = alt.condition(brush, color, alt.value("lightgray")),
        opacity = alt.condition(leg, alt.value(0.8), alt.value(0.05)),
        order = alt.Order("Bldg Status:N", sort = "descending")
    )
    .transform_filter("datum['Year Constructed'] > 1700 && datum['Square Footage'] > 0")
    .properties(title = "Name", width = 550, height = 300)
    .add_params(brush, leg)
)

st.altair_chart(points, width="stretch")

#describes what features you are highlighting with your viz,
#the design choices you made (choices of scales, marks, colors, etc) to 
#visualize your data appropriately, and what you would like to change if 
#you had more time

st.text("...")
#----PLOT 2------------
bars = (
    alt.Chart(source)
    .mark_bar()
    .encode(
        x = alt.X("count()", title="Number of Buildings"),
        y = alt.Y("Usage Description:N", sort = "-x"),
        opacity = alt.condition(click, alt.value(1), alt.value(0.3)),
    )
    .properties(title = "Name", width = 550)
    .add_params(click)
)

st.altair_chart(bars, width="stretch")

#describes what features you are highlighting with your viz,
#the design choices you made (choices of scales, marks, colors, etc) to 
#visualize your data appropriately, and what you would like to change if 
#you had more time
st.text("...")
