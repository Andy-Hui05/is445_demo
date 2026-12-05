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

st.title("Fallen From the Sky: Where Do We Find Meteorites?")
st.markdown("**By Ananya Kavatekar, Andy Hui, Daria Meshcheriakova, George Lu**  \nIS 445 Data Visualization, Final Project Part 3")

st.markdown(
    """
When was the last time you looked up at the night sky and wondered what else is out there? Most of us never get
closer than that. But pieces of the sky do come down to us, and people have been collecting them for centuries.

These pieces of sky are called **meteorites**: rocks from space that survive the fall and land on Earth.
The bright streak you might see at night is called a meteor, but only the part that reaches the ground is a meteorite.
Scientists study the pieces that travel around in the solar system. Surprisingly, some of the rocks in our dataset  came from the
Moon and Mars. Over many years, a global group called The Meteoritical Society has recorded **45,716** of them,
and NASA shares that list with everyone. This article uses that list to ask a simple question:
**where on Earth do we find them? What they are made of? And how much do they weight compare to the things we all know?**

Let's start our spatial exploration of map with meteorites landing defined by country, quantity, and weight. And going Forward, we will closely look at what the countries that have the most meteorites landings are, what the materials these meteorites are made of, and what their mass is.
"""
)

st.header("Map with Meteorites Landings Featuring Country, weight, type of meteorites, and how many landed.")
st.markdown(
    "Use the year slider to travel through time. Only meteorites that were seen falling are shown. "
    "Each dot is one meteorite, and darker dots are heavier ones. "
    "Notice that the dots are not spread evenly. Each dot is a meteorite someone saw falling, "
    "so the map mostly shows where people live and could watch the sky."
)

# METEORITE MAP
components.html(
    meteorite_map.to_html(),
    height=2800,
    scrolling=True
)


st.header("Data sources and credits")
st.markdown(
    """
- **Meteorite Landings dataset.** The Meteoritical Society, published by NASA Open Data Portal.
  Dataset page: [data.nasa.gov/dataset/meteorite-landings](https://data.nasa.gov/dataset/meteorite-landings).
  Direct CSV: [Meteorite_Landings.csv](https://data.nasa.gov/docs/legacy/meteorite_landings/Meteorite_Landings.csv).
- **World map shapes.** Natural Earth, via the [vega-datasets](https://github.com/vega/vega-datasets) project (`world-110m.json`).
- **Country borders for matching** each meteorite to a country: `world_country_boundaries.csv` in our [GitHub repository](https://github.com/Andy-Hui05/is445_demo).
- **Everyday weights** in "How heavy is that?": a US nickel is 5 grams ([US Mint](https://www.usmint.gov/learn/coin-and-medal-programs/coin-specifications)),
  and an average new US car is about 4,300 pounds, rounded to 2,000 kg ([EPA Automotive Trends Report](https://www.epa.gov/automotive-trends)).
- **All charts** were made by our group from the dataset above. Code: [GitHub repository](https://github.com/Andy-Hui05/is445_demo).
"""
)
