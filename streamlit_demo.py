# INSTRUCTIONS:
# 1. Open a "Terminal" by: View --> Terminal OR just the "Terminal" through the hamburger menu
# 2. run in terminal with: streamlit run streamlit_app.py
# 3. click the "Open in Browser" link that pops up OR click on "Ports" and copy the URL
# 4. Open a Simple Browswer with View --> Command Palette --> Simple Browser: Show
# 5. use the URL from prior steps as intput into this simple browser

#------IMPORTS------------
import streamlit as st
import altair as alt

#--------TITLES-------------
st.set_page_config(layout="wide")
st.title('Streamlit App for IS445: HW_06')

st.text("The URL for this app is: https://ahui8-is445-demo.streamlit.app/")
st.text("The URL for its GitHub repo is: https://github.com/Andy-Hui05/is445_demo")

source = "https://raw.githubusercontent.com/UIUC-iSchool-DataViz/is445_data/main/building_inventory.csv"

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
    .properties(title = "Chart 1: Building Status based on Size and Construction Date", width = 550, height = 300)
    .add_params(brush, leg)
)

st.altair_chart(points, width="stretch")

#describes what features you are highlighting with your viz,
#the design choices you made (choices of scales, marks, colors, etc) to 
#visualize your data appropriately, and what you would like to change if 
#you had more time

st.text("Chart1: While creating this graph, I took a lot of inspiration from the previous setup charts " \
"as they provided a good guideline for how the webpage should look like. (I didn't feel like using other colors & the general guide looked good) " \
"Due to this I was inspired to use a scatterplot. " \
"The scatterplot focuses on displaying information on the status of the building and it's age and size. " \
"While making this scatter plot, I created it barebones and I realized it had a lot of issues. The size of the chart varies " \
"immensely and it started at 0 which made the graph far compressed at the end. It also formatted the year incorrectly. " \
"Which is why I added the 'scale' and 'axis' in alt.X, additionally everything was hugging the floor which is why I had to use the log scale. " \
"There where also a lot of mistakes within the data, as so many buildings where at the '0' year mark so I filtered those out in addition to the buildings "\
"with a square footage of '0'. " \
"Regardless there where so many points of buildings 'In Use' that it blocked out the others so I added an ordering so 'abandoned' buildings " \
"where at the top. I also wanted to add an interactivity so when clicking the legend, all the other non-selected variables become more " \
"opaque so the selected variable is more visible. I also wished to make the graphs larger, so I added in a line that would set them to 'wide'.")
#----PLOT 2------------
bars = (
    alt.Chart(source)
    .mark_bar()
    .encode(
        x = alt.X("count()", title="Number of Buildings"),
        y = alt.Y("Usage Description:N", sort = "-x"),
        opacity = alt.condition(click, alt.value(1), alt.value(0.3)),
    )
    .properties(title = "Chart 2: Number of Buildings based on Primary Usage", width = 550)
    .add_params(click)
)

st.altair_chart(bars, width="stretch")

#describes what features you are highlighting with your viz,
#the design choices you made (choices of scales, marks, colors, etc) to 
#visualize your data appropriately, and what you would like to change if 
#you had more time
st.text("Chart2: Whilst making this Chart I wanted to showcase what buildings are most used for. Due to that " \
"I decided to make a bar chart with the building count as X and the building type as Y. For this chart I wanted " \
"to keep it relatively simple so I didn't choose to add any color and kept the scaling normal. But I did want to " \
"have the buildings go from most to least, so I sorted it by '-x'. I also wanted to make it a bit interactive, so that" \
"users can click on a bar and it would be highlighted.")